package com.particlesdevs.photoncamera.m10r;

import com.particlesdevs.photoncamera.m10r.M10RPerspectiveGeometry.Point;
import com.particlesdevs.photoncamera.m10r.M10RPhonePerspective.Lens;
import java.nio.charset.StandardCharsets;
import java.util.Locale;

/** Inverse projective map from the corrected, sensor-oriented rectangle to the stored CFA. */
final class M10RDngProjection {
    final M10RPerspectiveJpeg.Mapping mapping;
    final int width, height;
    private final double[] q;
    private final double g, h;
    private final Lens lens;
    private final float[] distortion;

    M10RDngProjection(M10RPerspectiveJpeg.Mapping mapping, int width, int height) {
        this.mapping=mapping;
        this.width=width;
        this.height=height;
        double[] k=mapping.optical();
        lens=new Lens(k[0],k[1],k[2],k[3],k[4]);
        distortion=(k[5]==0 && k[6]==0 && k[7]==0 && k[8]==0 && k[9]==0) ? null :
                new float[]{(float)k[5],(float)k[6],(float)k[7],(float)k[8],(float)k[9]};
        q=mapping.corners();
        checkClockwise(q);
        double x1=q[2]-q[4], x2=q[6]-q[4], x3=q[0]-q[2]+q[4]-q[6];
        double y1=q[3]-q[5], y2=q[7]-q[5], y3=q[1]-q[3]+q[5]-q[7];
        double det=x1*y2-x2*y1;
        g=(x3*y2-x2*y3)/det;
        h=(x1*y3-x3*y1)/det;
        if (!(1+g>0 && 1+h>0 && 1+g+h>0)) throw new IllegalArgumentException("invalid_projection");
        // A distorted edge can leave the copied readout even if all four corners fit.
        for (int i=0; i<=64; i++) {
            double t=i/64.0;
            at(t,0); at(1,t); at(t,1); at(0,t);
        }
    }

    private static void checkClockwise(double[] corners) {
        for (int i=0; i<4; i++) {
            int a=2*i, b=(a+2)%8, c=(a+4)%8;
            double cross=(corners[b]-corners[a])*(corners[c+1]-corners[b+1])-
                    (corners[b+1]-corners[a+1])*(corners[c]-corners[b]);
            if (!(cross>0)) throw new IllegalArgumentException("invalid_crop_corners");
        }
    }

    Point at(double u,double v) {
        double a=(1+g)*u, b=(1+h)*v, z=1+g*u+h*v;
        Point p=lens.distortedPixel(new Point(((1-u-v)*q[0]+a*q[2]+b*q[6])/z,
                ((1-u-v)*q[1]+a*q[3]+b*q[7])/z),distortion);
        double[] t=mapping.sensorToBitmap();
        double x=t[0]*p.x()+t[1]*p.y()+t[2], y=t[3]*p.x()+t[4]*p.y()+t[5];
        int[] bounds=mapping.bounds();
        if (!(x>=bounds[0]-1e-6 && x<=bounds[2]+1e-6 && y>=bounds[1]-1e-6 && y<=bounds[3]+1e-6))
            throw new IllegalArgumentException("guide_outside_copied_raw");
        return new Point(Math.max(bounds[0],Math.min(bounds[2],x)),Math.max(bounds[1],Math.min(bounds[3],y)));
    }

    double[] normalizedCorners() {
        double[] points=new double[8];
        for (int i=0; i<4; i++) {
            Point p=at(i==1 || i==2 ? 1 : 0,i>=2 ? 1 : 0);
            points[2*i]=p.x()/width;
            points[2*i+1]=p.y()/height;
        }
        checkClockwise(points);
        return points;
    }

    byte[] xmp(double pitch, double roll, double focal, double heightScale) {
        if (!Double.isFinite(pitch) || !Double.isFinite(roll) || !(focal>0 && Double.isFinite(focal)) ||
                !(heightScale>0 && Double.isFinite(heightScale))) throw new IllegalArgumentException("invalid_crop_metadata");
        StringBuilder xml=new StringBuilder(1100);
        xml.append("<?xpacket begin=\"\uFEFF\" id=\"W5M0MpCehiHzreSzNTczkc9d\"?>")
                .append("<x:xmpmeta xmlns:x=\"adobe:ns:meta/\"><rdf:RDF xmlns:rdf=\"http://www.w3.org/1999/02/22-rdf-syntax-ns#\">")
                .append("<rdf:Description rdf:about=\"\" xmlns:xmpDSA=\"http://leica-camera.com/digital-shift-assistant/1.0/\"")
                .append(" xmpDSA:Version=\"1.0.0\" xmpDSA:CorrectionAlreadyApplied=\"False\"")
                .append(String.format(Locale.ROOT," xmpDSA:PitchAngle=\"%.10f\" xmpDSA:RollAngle=\"%.10f\" xmpDSA:FocalLength35mm=\"%.10f\"",pitch,roll,focal))
                .append(String.format(Locale.ROOT," xmpDSA:TargetAspectRatio=\"1.5000000000\" xmpDSA:ScalingFactorHeight=\"%.10f\"",heightScale))
                .append(" xmpDSA:ValidCropCorners=\"True\" xmpDSA:ApplyAutomatically=\"True\">")
                .append("<xmpDSA:NormalizedCropCorners><rdf:Seq>");
        for (double corner:normalizedCorners()) xml.append(String.format(Locale.ROOT,"<rdf:li>%.10f</rdf:li>",corner));
        return xml.append("</rdf:Seq></xmpDSA:NormalizedCropCorners></rdf:Description></rdf:RDF></x:xmpmeta><?xpacket end=\"w\"?>")
                .toString().getBytes(StandardCharsets.UTF_8);
    }
}
