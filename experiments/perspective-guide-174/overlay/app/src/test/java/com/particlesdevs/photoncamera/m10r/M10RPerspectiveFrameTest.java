package com.particlesdevs.photoncamera.m10r;

import android.graphics.Rect;
import android.hardware.camera2.*;
import android.util.Size;
import android.util.SizeF;
import java.util.Map;
import org.junit.AfterClass;
import org.junit.BeforeClass;
import org.junit.Test;
import static org.junit.Assert.*;
import static org.mockito.Mockito.*;

public class M10RPerspectiveFrameTest {
    @BeforeClass public static void keys() throws Exception { M10RCaptureMeterReference1ITest.keys(); }
    @AfterClass public static void restore() throws Exception { M10RCaptureMeterReference1ITest.restoreKeys(); }

    static Rect rect(int x,int y,int w,int h) {
        Rect r=mock(Rect.class); r.left=x;r.top=y;r.right=x+w;r.bottom=y+h;
        when(r.width()).thenReturn(w); when(r.height()).thenReturn(h); return r;
    }
    static Size size(int w,int h) {return M10RRawCapabilities4ATest.size(w,h);}
    static CameraCharacteristics camera(float mm) {
        CameraCharacteristics c=mock(CameraCharacteristics.class);
        Rect a=rect(20,10,4000,3000);
        Size full=size(4040,3020); SizeF sensor=mock(SizeF.class);
        when(sensor.getWidth()).thenReturn(8.08f);when(sensor.getHeight()).thenReturn(6.04f);
        when(c.get(CameraCharacteristics.SENSOR_INFO_PHYSICAL_SIZE)).thenReturn(sensor);
        when(c.get(CameraCharacteristics.SENSOR_INFO_PIXEL_ARRAY_SIZE)).thenReturn(full);
        when(c.get(CameraCharacteristics.SENSOR_INFO_ACTIVE_ARRAY_SIZE)).thenReturn(a);
        when(c.get(CameraCharacteristics.SENSOR_INFO_PRE_CORRECTION_ACTIVE_ARRAY_SIZE)).thenReturn(a);
        when(c.get(CameraCharacteristics.SENSOR_ORIENTATION)).thenReturn(90);
        when(c.get(CameraCharacteristics.LENS_FACING)).thenReturn(CameraCharacteristics.LENS_FACING_BACK);
        when(c.get(CameraCharacteristics.LENS_INFO_AVAILABLE_FOCAL_LENGTHS)).thenReturn(new float[]{mm});
        when(c.get(CameraCharacteristics.SENSOR_INFO_TIMESTAMP_SOURCE)).thenReturn(1);
        return c;
    }
    static M10RPoseHistory history() {
        M10RPoseHistory h=new M10RPoseHistory();
        h.add(1_000_000_000L,0,0.98,-0.2);h.add(1_060_000_000L,0.04,0.92,-0.32);
        return h;
    }
    static TotalCaptureResult result() {
        TotalCaptureResult t=mock(TotalCaptureResult.class);
        when(t.get(CaptureResult.SENSOR_TIMESTAMP)).thenReturn(1_000_000_000L);
        return t;
    }

    @Test public void substitutesPhysicalDimensionsOnLegacyDevicesAndUsesTheReturnedCrop() throws Exception {
        var t=result();var c=camera(4.7f);var h=history();
        Rect crop=rect(1000,750,2000,1500);
        when(t.get(CaptureResult.SCALER_CROP_REGION)).thenReturn(crop);
        var frame=M10RPerspectiveFrame.fromAtApi(t,"0","0",Map.of("0",c),90,size(1440,1080),h,2_000_000_000L,null,true,false,26);
        assertEquals("ready",frame.status);
        var j=frame.json();
        assertEquals("focal_and_sensor_dimensions",j.getString("calibration"));
        assertEquals(42.3,j.getDouble("workingEquivalent35mm"),1e-4);
        assertEquals(1020,j.getJSONArray("workingRectXYWH").getDouble(0),1e-8);
        assertEquals(1_000_000_000L,j.getLong("poseTimestampNs"));
    }
    @Test public void prefersTheActiveMembersReadoutAndAppliesZoomOnlyOnce() throws Exception {
        var total=result();var tele=result();var h=history();
        when(total.get(CaptureResult.LOGICAL_MULTI_CAMERA_ACTIVE_PHYSICAL_ID)).thenReturn("tele");
        when(total.getPhysicalCameraTotalResults()).thenReturn(Map.of("tele",tele));
        Rect activeCrop=rect(1000,750,2000,1500);
        when(total.get(CaptureResult.LOGICAL_MULTI_CAMERA_ACTIVE_PHYSICAL_SENSOR_CROP_REGION)).thenReturn(activeCrop);
        when(tele.get(CaptureResult.CONTROL_ZOOM_RATIO)).thenReturn(3.7f);
        when(tele.get(CaptureResult.LENS_INTRINSIC_CALIBRATION)).thenReturn(new float[]{4000,4000,2000,1500,0});
        var f=M10RPerspectiveFrame.fromAtApi(total,"logical","logical",
                Map.of("logical",camera(4.7f),"tele",camera(8)),90,size(1920,1080),h,1_040_000_000L,null,true,false,35);
        assertEquals("ready",f.status); assertEquals("tele",f.cameraId);
        assertEquals("reported_physical_sensor_crop",f.json().getString("metadataSource"));
        assertEquals("frame_intrinsics",f.json().getString("calibration"));
        // 16:9 preview leaves 1687.5 x 1125 sensor pixels for the centered 3:2 guide.
        assertEquals(1687.5,f.guide.working().w(),1e-8);
        assertEquals(36*4000/1687.5,f.guide.equivalentMm(),1e-6);
    }
    @Test public void unknownClockUsesOnlyThePoseFrozenAtTheShutterCallback() throws Exception {
        var t=result();var c=camera(2.1f);var h=history();
        when(c.get(CameraCharacteristics.SENSOR_INFO_TIMESTAMP_SOURCE)).thenReturn(0);
        var start=h.at(1_000_000_000L);
        var f=M10RPerspectiveFrame.fromAtApi(t,"0","0",Map.of("0",c),90,size(1440,1080),h,4_000_000_000L,start,true,false,26);
        assertEquals("ready",f.status); assertEquals("callback_estimate",f.json().getString("poseClock"));
        assertEquals(start.time(),f.json().getLong("poseTimestampNs"));
        assertEquals("pose_unavailable",M10RPerspectiveFrame.fromAtApi(t,"0","0",Map.of("0",c),90,size(1440,1080),h,
                1_060_000_000L,null,true,false,26).status);
    }
    @Test public void androidNineCanUseAnExplicitlyPinnedMemberWithoutAnActiveIdKey() throws Exception {
        var t=result();var logical=camera(4);var tele=camera(14.85f);var h=history();
        var f=M10RPerspectiveFrame.fromAtApi(t,"tele","logical",Map.of("logical",logical,"tele",tele),
                90,size(1440,1080),h,1_000_000_000L,null,true,true,28);
        assertEquals("ready",f.status);
        assertEquals("pinned_physical_normalized_crop",f.json().getString("metadataSource"));
        assertEquals(66.825,f.guide.equivalentMm(),0.001);
        var unbound=M10RPerspectiveFrame.fromAtApi(t,"tele","logical",Map.of("logical",logical,"tele",tele),
                90,size(1440,1080),h,1_000_000_000L,null,true,false,28);
        assertEquals("physical_result_unavailable",unbound.status);
    }

    @Test public void reportedFractionalOpticalZoomScalesTheSameMembersStaticCalibration() throws Exception {
        var t=result();var c=camera(4);var h=history();
        when(c.get(CameraCharacteristics.LENS_INTRINSIC_CALIBRATION)).thenReturn(new float[]{2000,2000,2000,1500,0});
        when(t.get(CaptureResult.LENS_FOCAL_LENGTH)).thenReturn(5.5f);
        var f=M10RPerspectiveFrame.fromAtApi(t,"0","0",Map.of("0",c),90,size(1440,1080),h,
                1_000_000_000L,null,true,false,26);
        assertEquals("ready",f.status);
        assertEquals(24.75,f.guide.equivalentMm(),1e-6);
    }

    @Test public void missingCalibrationAndUnrelatedPhysicalResultsDoNotSubstituteAnotherLens() {
        var t=result();var c=camera(0);var h=history();
        assertEquals("missing_physical_field_of_view",M10RPerspectiveFrame.fromAtApi(t,"0","0",
                Map.of("0",c),90,size(1920,1440),h,1_000_000_000L,null,true,false,26).status);
        when(t.get(CaptureResult.LOGICAL_MULTI_CAMERA_ACTIVE_PHYSICAL_ID)).thenReturn("other");
        assertEquals("physical_result_unavailable",M10RPerspectiveFrame.fromAtApi(t,"tele","logical",
                Map.of("tele",c,"logical",c),90,size(1440,1080),h,1_000_000_000L,null,true,false,35).status);
    }
}
