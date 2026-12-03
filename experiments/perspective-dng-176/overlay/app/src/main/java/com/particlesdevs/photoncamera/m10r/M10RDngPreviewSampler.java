package com.particlesdevs.photoncamera.m10r;

import java.nio.ShortBuffer;

/** Samples one complete Bayer cell per review pixel without unpacking another full frame. */
final class M10RDngPreviewSampler {
    interface Shading { double gain(int x,int y,int channel); }
    private final M10RDngProjection projection;
    private final ShortBuffer raw;
    private final int[] channels;
    private final double[] black, phaseScale=new double[4];
    private final Shading shading;
    private final int left,top,right,bottom;

    M10RDngPreviewSampler(M10RDngProjection projection, ShortBuffer raw, int[] channels,
                          double[] black, int white, double maxGain, Shading shading) {
        this.projection=projection;
        this.raw=raw;
        this.channels=channels;
        this.black=black;
        this.shading=shading;
        int[] bounds=projection.mapping.bounds();
        left=(bounds[0]+1)&~1; top=(bounds[1]+1)&~1;
        right=(bounds[2]-2)&~1; bottom=(bounds[3]-2)&~1;
        if (right<left || bottom<top) throw new IllegalArgumentException("no_complete_bayer_cell");
        for (int i=0;i<4;i++) phaseScale[i]=65535.0/(Math.max(1,white-black[i])*maxGain);
    }

    void band(int w,int h,int y0,int rows,short[] rgb) {
        double[] cell=new double[4];
        for (int dy=0;dy<rows;dy++) for (int x=0;x<w;x++) {
            var p=projection.at((x+0.5)/w,(y0+dy+0.5)/h);
            int bx=Math.max(left,Math.min(right,((int)p.x())&~1));
            int by=Math.max(top,Math.min(bottom,((int)p.y())&~1));
            for (int i=0;i<4;i++) {
                int sx=bx+(i&1), sy=by+(i>>1), channel=channels[i];
                double gain=shading==null?1:shading.gain(sx,sy,channel);
                if (!(Double.isFinite(gain) && gain>=1)) gain=1;
                int value=raw.get(sy*projection.width+sx)&65535;
                cell[channel]=Math.max(0,Math.min(65535,(value-black[i])*phaseScale[i]*gain));
            }
            int j=3*(dy*w+x);
            rgb[j]=(short)Math.round(cell[0]);
            rgb[j+1]=(short)Math.round(0.5*(cell[1]+cell[2]));
            rgb[j+2]=(short)Math.round(cell[3]);
        }
    }
}
