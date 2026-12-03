package com.particlesdevs.photoncamera.m10r;

import android.graphics.Bitmap;
import android.graphics.Rect;
import com.particlesdevs.photoncamera.m10r.M10RPerspectiveGeometry.Point;
import com.particlesdevs.photoncamera.m10r.M10RPhonePerspective.Box;
import com.particlesdevs.photoncamera.m10r.M10RPhonePerspective.Guide;
import com.particlesdevs.photoncamera.m10r.M10RPhonePerspective.Lens;
import com.particlesdevs.photoncamera.processing.ImageFrame;
import org.json.JSONException;
import org.json.JSONObject;

/** Straightens one finished, already oriented M10-R bitmap before its first JPEG encode. */
public final class M10RPerspectiveJpeg {
    private M10RPerspectiveJpeg() {}

    /** Edges refer to the original delivered Image, before app crop, row padding or binning. */
    public record RawCopy(int width, int height, int originX, int originY,
                          int left, int top, int right, int bottom, int step) {
        public static RawCopy from(int width, int height, Rect copied, Rect valid, boolean binned) {
            int l=Math.max(0,copied.left), t=Math.max(0,copied.top);
            int r=Math.min(width,copied.right), b=Math.min(height,copied.bottom);
            if (valid!=null) {
                l=Math.max(l,valid.left); t=Math.max(t,valid.top);
                r=Math.min(r,valid.right); b=Math.min(b,valid.bottom);
            }
            return new RawCopy(width,height,copied.left,copied.top,l,t,r,b,binned?2:1);
        }
    }

    record Mapping(int width, int height, double[] corners, double[] optical,
                   double[] sensorToBitmap, int[] bounds, String rawDomain) {}

    private static boolean matches(Box area, int width, int height, int binX, int binY) {
        return area!=null && area.w()==(long)width*binX && area.h()==(long)height*binY;
    }

    static Mapping mapping(Guide guide, Lens lens, float[] distortion, Box pre, Box pixels, Box reported,
                           int binX, int binY, RawCopy copy, int frameWidth, int frameHeight, int rotation) {
        int turn=Math.floorMod(rotation,360);
        if (turn%90!=0 || copy.width<=0 || copy.height<=0 || copy.step<=0 ||
                copy.right<=copy.left || copy.bottom<=copy.top)
            throw new IllegalArgumentException("invalid_raw_copy");
        Box domain;
        String method;
        if (reported!=null) { domain=reported; method="reported_raw_crop"; }
        else if (matches(pixels,copy.width,copy.height,1,1)) { domain=pixels; method="pixel_array"; }
        else if (matches(pre,copy.width,copy.height,1,1)) { domain=pre; method="pre_correction_active"; }
        else if (binX>0 && binY>0 && matches(pixels,copy.width,copy.height,binX,binY)) {
            domain=pixels; method="binned_pixel_array";
        } else if (binX>0 && binY>0 && matches(pre,copy.width,copy.height,binX,binY)) {
            domain=pre; method="binned_pre_correction_active";
        } else throw new IllegalArgumentException("raw_field_of_view_unavailable");

        // Sensor edges -> copied RAW edges -> stored (already rotated) bitmap edges.
        double sx=copy.width/domain.w()/copy.step, sy=copy.height/domain.h()/copy.step;
        double tx=-domain.x()*sx-copy.originX/(double)copy.step;
        double ty=-domain.y()*sy-copy.originY/(double)copy.step;
        int left=(int)Math.ceil(Math.max((copy.left-copy.originX)/(double)copy.step,pre.x()*sx+tx)-1e-7);
        int top=(int)Math.ceil(Math.max((copy.top-copy.originY)/(double)copy.step,pre.y()*sy+ty)-1e-7);
        int right=(int)Math.floor(Math.min((copy.right-copy.originX)/(double)copy.step,(pre.x()+pre.w())*sx+tx)+1e-7);
        int bottom=(int)Math.floor(Math.min((copy.bottom-copy.originY)/(double)copy.step,(pre.y()+pre.h())*sy+ty)+1e-7);
        left=Math.max(0,left); top=Math.max(0,top);
        right=Math.min(right,frameWidth); bottom=Math.min(bottom,frameHeight);
        if (right<=left || bottom<=top) throw new IllegalArgumentException("empty_raw_copy");

        double[] transform;
        int[] bounds;
        switch (turn) {
            case 90:
                transform=new double[]{0,-sy,frameHeight-ty,sx,0,tx};
                bounds=new int[]{frameHeight-bottom,left,frameHeight-top,right}; break;
            case 180:
                transform=new double[]{-sx,0,frameWidth-tx,0,-sy,frameHeight-ty};
                bounds=new int[]{frameWidth-right,frameHeight-bottom,frameWidth-left,frameHeight-top}; break;
            case 270:
                transform=new double[]{0,sy,ty,-sx,0,frameWidth-tx};
                bounds=new int[]{top,frameWidth-right,bottom,frameWidth-left}; break;
            default:
                transform=new double[]{sx,0,tx,0,sy,ty};
                bounds=new int[]{left,top,right,bottom};
        }
        double[] corners=new double[8];
        for (int i=0;i<4;i++) {
            // Destination TL, TR, BR, BL in JPEG orientation. Never use preview mirroring here.
            Point p=guide.working().pixel(guide.crop().corners().get(Math.floorMod(i-turn/90,4)));
            corners[2*i]=p.x(); corners[2*i+1]=p.y();
        }
        double[] optical={lens.fx(),lens.fy(),lens.cx(),lens.cy(),lens.skew(),0,0,0,0,0};
        if (distortion!=null) for (int i=0;i<5;i++) optical[5+i]=distortion[i];

        // Keep the 3:2 working-window resolution as the phone tilts. Digital zoom therefore
        // uses only the pixels available for that field of view.
        boolean wide=guide.working().w()>=guide.working().h();
        int units=(int)Math.floor(Math.min(guide.working().w()*sx/(wide?3:2),
                guide.working().h()*sy/(wide?2:3))+1e-7);
        if (units<1) throw new IllegalArgumentException("working_window_too_small");
        if (turn%180!=0) wide=!wide;
        return new Mapping(units*(wide?3:2),units*(wide?2:3),corners,optical,transform,bounds,method);
    }

    private static class Native {
        static { System.loadLibrary("m10rperspective175"); }
        static native int warp(Bitmap source, Bitmap output, double[] corners, double[] optical,
                               double[] sensorToBitmap, int[] bounds);
    }

    public static Bitmap apply(Bitmap source, ImageFrame raw, M10RPerspectiveFrame exposure,
                               int rotation, JSONObject diagnostics) {
        long start=System.nanoTime();
        Bitmap output=null;
        Mapping map=null;
        String status="applied";
        try {
            if (exposure==null) throw new IllegalArgumentException("exposure_guide_unavailable");
            map=exposure.jpegMapping(raw.perspectiveRawCopy,raw.width,raw.height,rotation,raw.timestamp);
            boolean quarter=Math.floorMod(rotation,180)==90;
            if (source.getWidth()!=(quarter?raw.height:raw.width) || source.getHeight()!=(quarter?raw.width:raw.height))
                throw new IllegalArgumentException("rendered_dimensions_mismatch");
            output=Bitmap.createBitmap(map.width,map.height,Bitmap.Config.ARGB_8888);
            output.setHasAlpha(false);
            int result=Native.warp(source,output,map.corners,map.optical,map.sensorToBitmap,map.bounds);
            if (result!=0) status=switch(result) {
                case 1 -> "invalid_geometry"; case 2 -> "guide_outside_copied_raw"; default -> "bitmap_access_failed";
            };
        } catch (IllegalArgumentException ex) {
            status=ex.getMessage()==null?"invalid_geometry":ex.getMessage();
        } catch (OutOfMemoryError ex) {
            status="insufficient_bitmap_memory";
        } catch (LinkageError | RuntimeException ex) {
            status="warp_unavailable";
        }
        boolean applied="applied".equals(status);
        Bitmap selected=applied?output:source;
        if (applied) source.recycle();
        else if (output!=null) output.recycle();
        try {
            JSONObject report=new JSONObject().put("status",status).put("applied",applied)
                    .put("rawDomain",map==null?JSONObject.NULL:map.rawDomain).put("rawTimestampNs",raw.timestamp)
                    .put("width",selected.getWidth()).put("height",selected.getHeight())
                    .put("elapsedMs",(System.nanoTime()-start)/1e6);
            diagnostics.put("perspectiveJpeg",report).put("outputWidth",selected.getWidth())
                    .put("outputHeight",selected.getHeight());
        } catch (JSONException ignored) { /* The photograph is independent of the sidecar. */ }
        return selected;
    }
}
