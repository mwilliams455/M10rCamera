#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>

namespace m10r_perspective {

// Coordinates of image edges, ordered clockwise. The target unit square maps back
// into the sensor, so every output pixel is sampled once and no holes are left.
struct Transform {
    double a, b, c, d, e, f, g, h;
};

inline bool squareToQuad(const double* points, Transform& t) {
    for (int i=0; i<4; ++i) {
        const double* p=points+2*i;
        const double* q=points+2*((i+1)%4);
        const double* r=points+2*((i+2)%4);
        if (!((q[0]-p[0])*(r[1]-q[1])-(q[1]-p[1])*(r[0]-q[0])>1e-10)) return false;
    }
    double dx1=points[2]-points[4], dx2=points[6]-points[4];
    double dy1=points[3]-points[5], dy2=points[7]-points[5];
    double dx3=points[0]-points[2]+points[4]-points[6];
    double dy3=points[1]-points[3]+points[5]-points[7];
    double determinant=dx1*dy2-dx2*dy1;
    double g=(dx3*dy2-dx2*dy3)/determinant, h=(dx1*dy3-dx3*dy1)/determinant;
    if (!(1+g>1e-10 && 1+h>1e-10 && 1+g+h>1e-10)) return false;
    t={points[2]*(1+g)-points[0],points[6]*(1+h)-points[0],points[0],
       points[3]*(1+g)-points[1],points[7]*(1+h)-points[1],points[1],g,h};
    return true;
}

struct Image {
    uint8_t* pixels;
    int width, height, stride;
};

template<bool distorted>
int resample(const Image& source, const Image& output, Transform t, const double* k,
             const double* affine, const int* bounds) {
    // Without lens distortion the two transforms can be composed once per photograph.
    if constexpr (!distorted) {
        Transform s=t;
        t.a=affine[0]*s.a+affine[1]*s.d+affine[2]*s.g;
        t.b=affine[0]*s.b+affine[1]*s.e+affine[2]*s.h;
        t.c=affine[0]*s.c+affine[1]*s.f+affine[2];
        t.d=affine[3]*s.a+affine[4]*s.d+affine[5]*s.g;
        t.e=affine[3]*s.b+affine[4]*s.e+affine[5]*s.h;
        t.f=affine[3]*s.c+affine[4]*s.f+affine[5];
    }
    const double ax=t.a/output.width, ay=t.d/output.width, az=t.g/output.width;
    const int left=bounds[0], top=bounds[1], right=bounds[2], bottom=bounds[3];
    for (int y=0; y<output.height; ++y) {
        double v=(y+0.5)/output.height;
        double nx=0.5*ax+t.b*v+t.c, ny=0.5*ay+t.e*v+t.f, nz=0.5*az+t.h*v+1;
        uint8_t* target=output.pixels+size_t(y)*output.stride;
        for (int x=0; x<output.width; ++x, nx+=ax, ny+=ay, nz+=az, target+=4) {
            double reciprocal=1/nz;
            double px=nx*reciprocal, py=ny*reciprocal;
            if constexpr (distorted) {
                double ry=(py-k[3])/k[1], rx=(px-k[2]-k[4]*ry)/k[0];
                double xx=rx*rx, yy=ry*ry, xy2=2*rx*ry, rr=xx+yy;
                double radial=1+rr*(k[5]+rr*(k[6]+rr*k[7]));
                double dx=rx*radial+k[8]*xy2+k[9]*(rr+2*xx);
                double dy=ry*radial+k[9]*xy2+k[8]*(rr+2*yy);
                double sensorX=k[0]*dx+k[4]*dy+k[2], sensorY=k[1]*dy+k[3];
                px=affine[0]*sensorX+affine[1]*sensorY+affine[2];
                py=affine[3]*sensorX+affine[4]*sensorY+affine[5];
            }
            if (!(px>=left-1e-6 && px<=right+1e-6 && py>=top-1e-6 && py<=bottom+1e-6))
                return 2;
            px=std::clamp(px-0.5,double(left),double(right-1));
            py=std::clamp(py-0.5,double(top),double(bottom-1));
            int x0=int(px), y0=int(py), x1=std::min(right-1,x0+1), y1=std::min(bottom-1,y0+1);
            int wx=int((px-x0)*256+0.5), wy=int((py-y0)*256+0.5);
            const uint8_t* row0=source.pixels+size_t(y0)*source.stride;
            const uint8_t* row1=source.pixels+size_t(y1)*source.stride;
            for (int c=0; c<3; ++c) {
                int above=row0[4*x0+c]*(256-wx)+row0[4*x1+c]*wx;
                int below=row1[4*x0+c]*(256-wx)+row1[4*x1+c]*wx;
                target[c]=uint8_t((above*(256-wy)+below*wy+32768)>>16);
            }
            target[3]=255;
        }
    }
    return 0;
}

inline int warp(const Image& source, const Image& output, const double* corners,
                const double* optical, const double* affine, const int* bounds) {
    if (!source.pixels || !output.pixels || output.width<=0 || output.height<=0 ||
        source.stride<int64_t(source.width)*4 || output.stride<int64_t(output.width)*4 ||
        bounds[0]<0 || bounds[1]<0 || bounds[2]>source.width || bounds[3]>source.height ||
        bounds[2]<=bounds[0] || bounds[3]<=bounds[1]) return 1;
    Transform transform;
    if (!squareToQuad(corners,transform)) return 1;
    bool distorted=std::any_of(optical+5,optical+10,[](double v){return v!=0;});
    if (distorted && !(optical[0]>0 && optical[1]>0)) return 1;
    return distorted?resample<true>(source,output,transform,optical,affine,bounds)
            :resample<false>(source,output,transform,optical,affine,bounds);
}
}
