package com.particlesdevs.photoncamera.m10r;

import android.graphics.Bitmap;
import android.graphics.Matrix;
import android.hardware.camera2.CameraCharacteristics;
import android.hardware.camera2.CaptureRequest;
import android.hardware.camera2.CaptureResult;
import android.hardware.camera2.params.LensShadingMap;
import com.particlesdevs.photoncamera.BuildConfig;
import com.particlesdevs.photoncamera.processing.ImageFrame;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.channels.WritableByteChannel;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Capture-owned edit; the DNG worker renders its small review image before any native RAW packing. */
public final class M10RPerspectiveDng {
    private M10RDngProjection projection;
    private byte[] xml;
    private final int rotation;
    private String status="pending", previewStatus="no_colour_profile";
    private boolean written;
    private PerspectiveDngFile.Preview preview;
    private java.util.function.Supplier<PerspectiveDngFile.Preview> previewSource;

    public M10RPerspectiveDng(ImageFrame frame, M10RPerspectiveFrame exposure, int rotation) {
        this.rotation=rotation;
        try {
            if (exposure==null) throw new IllegalArgumentException("exposure_guide_unavailable");
            if (Math.floorMod(rotation,90)!=0) throw new IllegalArgumentException("invalid_camera_rotation");
            var map=exposure.jpegMapping(frame.perspectiveRawCopy,frame.width,frame.height,0,frame.timestamp);
            projection=new M10RDngProjection(map,frame.width,frame.height);
            var pose=exposure.capturePose();
            xml=projection.xmp(pose.pitch(),pose.roll(),exposure.guide.equivalentMm(),exposure.guide.crop().heightScale());
        } catch (RuntimeException | OutOfMemoryError e) {
            status=e.getMessage()==null ? e.getClass().getSimpleName() : e.getMessage();
            previewStatus="no_valid_crop";
        }
    }

    void bindColour(ImageFrame raw, CameraCharacteristics c, CaptureResult r, CaptureRequest request,
                    M10RNativeRenderer.PreparedColour colour) {
        if (xml!=null) previewSource=() -> render(raw,c,r,request,colour);
    }

    public void preparePreview() {
        if (previewSource==null) return;
        try {
            preview=previewSource.get();
            previewStatus="prepared";
        } catch (IllegalArgumentException e) {
            previewStatus=e.getMessage();
            if ("guide_outside_copied_raw".equals(previewStatus)) { xml=null; status=previewStatus; }
        } catch (RuntimeException | LinkageError | OutOfMemoryError e) {
            previewStatus="preview_unavailable_"+e.getClass().getSimpleName();
        } finally { previewSource=null; }
    }

    public boolean write(WritableByteChannel out, ByteBuffer encoded) throws IOException {
        if (xml==null) return false;
        written=PerspectiveDngFile.write(out,encoded,projection.width,projection.height,xml,preview);
        status=written?"edit_embedded":"unsupported_raw_directory";
        return written;
    }

    public JSONObject diagnostic(boolean saved) throws JSONException {
        JSONObject j=new JSONObject().put("status",saved?status:"dng_save_failed")
                .put("editEmbedded",saved && written).put("rawPixelsTransformed",false)
                .put("previewEmbedded",saved && written && preview!=null)
                .put("previewStatus",saved && written && preview!=null ? "embedded" : previewStatus);
        if (saved && written) j.put("normalizedRawCorners",new JSONArray(projection.normalizedCorners()))
                .put("sourceRawDomain",projection.mapping.rawDomain()).put("applyAutomatically",true);
        if (saved && written && preview!=null) j.put("previewWidth",preview.width()).put("previewHeight",preview.height());
        return j;
    }

    private PerspectiveDngFile.Preview render(ImageFrame raw, CameraCharacteristics c, CaptureResult r,
            CaptureRequest request, M10RNativeRenderer.PreparedColour colour) {
        raw.requireM10rRaw16();
        int cfa=c.get(CameraCharacteristics.SENSOR_INFO_COLOR_FILTER_ARRANGEMENT);
        int[] channels=M10RNativeRenderer.gainChannelsForCfa(cfa);
        double[] black=M10RNativeRenderer.exposureBlack1B(c,r);
        int white=M10RNativeRenderer.exposureWhite1B(c,r);
        LensShadingMap lsc=r.get(CaptureResult.STATISTICS_LENS_SHADING_CORRECTION_MAP);
        float[] gains=null;
        double maxGain=1;
        if (lsc!=null && lsc.getRowCount()>=2 && lsc.getColumnCount()>=2) {
            gains=new float[lsc.getGainFactorCount()];
            lsc.copyGainFactors(gains,0);
            for (float value:gains) if (Float.isFinite(value)) maxGain=Math.max(maxGain,value);
        }
        int[] ca9=colour.copyCa9();
        double[] source=colour.copyDisplaySourceToTargetCamera();
        var display=M10RNativeRenderer.perspectiveColour(colour);
        int[] tone=M10RContrast4B.nativeToneTable(M10RContrast4B.fromRequest(request)), dg=M10RToneDg1A.nativeDgTable();
        M10RJpegSettings jpeg=M10RJpegSettings.fromRequest(request);
        var mapping=projection.mapping;
        // Width/height are exact multiples of the 3:2 unit, also on portrait-native sensors.
        int unit=Math.min(320,Math.max(mapping.width(),mapping.height())/3);
        boolean wide=mapping.width()>=mapping.height();
        int w=unit*(wide?3:2), h=unit*(wide?2:3);
        ByteBuffer bytes=raw.buffer.duplicate().order(ByteOrder.LITTLE_ENDIAN);
        bytes.position(0);
        final float[] factors=gains;
        var sampler=new M10RDngPreviewSampler(projection,bytes.asShortBuffer(),channels,black,white,maxGain,
                factors==null ? null : (sx,sy,ch)->M10RNativeRenderer.bilinearGain(factors,
                        lsc.getColumnCount(),lsc.getRowCount(),ch,sx/(double)Math.max(1,raw.width-1),
                        sy/(double)Math.max(1,raw.height-1)));
        final int band=16;
        short[] rgb=new short[w*band*3];
        int[] argb=new int[w*band];
        long[] counts=new long[32];
        Bitmap image=Bitmap.createBitmap(w,h,Bitmap.Config.ARGB_8888);
        Bitmap upright=image;
        try {
            for (int y0=0;y0<h;y0+=band) {
                int rows=Math.min(band,h-y0);
                sampler.band(w,h,y0,rows,rgb);
                int pixels=w*rows;
                M10RNativeRenderer.renderReferenceTile(rgb,pixels,maxGain,source,ca9,display.targetToWorking,
                        display.workingToOutput,tone,dg,argb,counts,BuildConfig.M10R_COLOR_ORDER1A && display.applied,
                        jpeg.effectiveSaturation());
                image.setPixels(argb,0,w,0,y0,w,rows);
            }
            if (jpeg.monochrome) M10RJpegNative.monochrome(image);
            if (Math.floorMod(rotation,360)!=0) {
                Matrix turn=new Matrix();
                turn.postRotate(rotation);
                upright=Bitmap.createBitmap(image,0,0,w,h,turn,false);
            }
            ByteArrayOutputStream out=new ByteArrayOutputStream();
            if (!upright.compress(Bitmap.CompressFormat.JPEG,88,out)) throw new IllegalStateException("preview_encode_failed");
            return new PerspectiveDngFile.Preview(out.toByteArray(),upright.getWidth(),upright.getHeight());
        } finally {
            if (upright!=image) upright.recycle();
            image.recycle();
        }
    }
}
