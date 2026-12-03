package com.particlesdevs.photoncamera.m10r;

import android.graphics.Bitmap;
import android.hardware.camera2.CameraCharacteristics;
import android.hardware.camera2.CaptureRequest;
import android.hardware.camera2.CaptureResult;
import android.hardware.camera2.TotalCaptureResult;
import com.particlesdevs.photoncamera.processing.ImageFrame;
import java.util.Map;
import org.json.JSONObject;
import org.junit.AfterClass;
import org.junit.BeforeClass;
import org.junit.Test;
import static com.particlesdevs.photoncamera.m10r.M10RPhonePerspective.*;
import static com.particlesdevs.photoncamera.m10r.M10RPerspectiveFrameTest.*;
import static com.particlesdevs.photoncamera.m10r.M10RPerspectiveJpeg.*;
import static org.junit.Assert.*;
import static org.mockito.Mockito.*;

public class M10RPerspectiveJpegTest {
    @BeforeClass public static void keys() throws Exception { M10RCaptureMeterReference1ITest.keys(); }
    @AfterClass public static void restore() throws Exception { M10RCaptureMeterReference1ITest.restoreKeys(); }
    private final Box pre=new Box(20,12,600,450);
    private final Box pixels=new Box(0,0,640,480);
    private final Lens lens=new Lens(435.25,438,319.3,232.7,1.75);

    private Guide level(Box field) { return solve(lens,field,new Pose(0,0,0)); }
    private RawCopy full(int w,int h) { return new RawCopy(w,h,0,0,0,0,w,h,1); }

    @Test public void planeOffsetsAndRotationMatchTheAlreadyUprightBitmap() {
        Box window=new Box(80,90,360,240);
        double[][] expected={{80,90,440,90},{150,80,390,80},{200,150,560,150},{90,200,330,200}};
        for (int turn=0;turn<4;turn++) {
            Mapping map=mapping(level(window),lens,null,pre,pixels,null,0,0,full(640,480),640,480,90*turn);
            assertEquals(turn%2==0?360:240,map.width());
            assertEquals(turn%2==0?240:360,map.height());
            assertEquals("pixel_array",map.rawDomain());
            double[] a=map.sensorToBitmap(), q=map.corners();
            for (int i=0;i<2;i++) {
                assertEquals(expected[turn][2*i],a[0]*q[2*i]+a[1]*q[2*i+1]+a[2],1e-8);
                assertEquals(expected[turn][2*i+1],a[3]*q[2*i]+a[4]*q[2*i+1]+a[5],1e-8);
            }
        }
    }

    @Test public void cropAndBinningAreAppliedOnceAndRowPaddingIsExcluded() {
        Guide guide=level(new Box(80,92,240,160));
        RawCopy copy=new RawCopy(600,450,60,80,60,80,300,240,2);
        Mapping map=mapping(guide,lens,null,pre,pixels,null,0,0,copy,128,80,0);
        assertEquals("pre_correction_active",map.rawDomain());
        assertArrayEquals(new int[]{0,0,120,80},map.bounds());
        assertArrayEquals(new double[]{.5,0,-40,0,.5,-46},map.sensorToBitmap(),1e-7);
        assertEquals(120,map.width()); assertEquals(80,map.height());
        assertArrayEquals(new int[]{0,0,80,120},
                mapping(guide,lens,null,pre,pixels,null,0,0,copy,128,80,90).bounds());
    }

    @Test public void physicalRawCropAndDeclaredBinnedReadoutUseTheirOwnScales() {
        Box region=new Box(180,124,300,200);
        Guide guide=level(region);
        Mapping reported=mapping(guide,lens,null,pre,pixels,region,0,0,full(600,400),600,400,0);
        assertEquals("reported_raw_crop",reported.rawDomain());
        assertArrayEquals(new double[]{2,0,-360,0,2,-248},reported.sensorToBitmap(),1e-7);
        assertEquals(600,reported.width());
        Mapping binned=mapping(guide,lens,null,pre,pixels,null,2,2,full(320,240),320,240,0);
        assertEquals("binned_pixel_array",binned.rawDomain());
        assertEquals(150,binned.width());
        assertThrows(IllegalArgumentException.class,()->mapping(guide,lens,null,pre,pixels,null,
                0,0,full(320,240),320,240,0));
    }

    @Test public void fractionalLensSweepPreservesSensorCornersAndTargetAspect() {
        Box field=new Box(0,0,600,400);
        for (int i=0;i<=400;i++) {
            double mm=.5*Math.pow(10000,i/400.0);
            double fx=mm*600/36;
            Lens l=new Lens(fx,fx,300,200,0);
            for (int r=0;r<360;r+=90) {
                Guide g=solve(l,field,new Pose(12,-3,r));
                Mapping m=mapping(g,l,null,field,field,null,0,0,full(600,400),600,400,r);
                assertEquals(r%180==0?600:400,m.width());
                for (int j=0;j<4;j++) {
                    var p=field.pixel(g.crop().corners().get(Math.floorMod(j-r/90,4)));
                    assertEquals(p.x(),m.corners()[2*j],1e-9);
                    assertEquals(p.y(),m.corners()[2*j+1],1e-9);
                }
            }
        }
    }

    @Test public void bindsToOneExposureAndAcceptsLogicalOrCorrespondingPhysicalTimestamp() {
        var total=result(); var physical=result(); var camera=camera(4.7f);
        when(physical.get(CaptureResult.SENSOR_TIMESTAMP)).thenReturn(1_010_000_000L);
        when(total.get(CaptureResult.LOGICAL_MULTI_CAMERA_ACTIVE_PHYSICAL_ID)).thenReturn("member");
        when(total.getPhysicalCameraTotalResults()).thenReturn(Map.of("member",physical));
        var f=M10RPerspectiveFrame.fromAtApi(total,"logical","logical",Map.of("logical",camera,"member",camera),
                90,size(1440,1080),history(),1_010_000_000L,null,true,false,35);
        for (long time:new long[]{1_000_000_000L,1_010_000_000L}) {
            assertEquals("pixel_array",f.jpegMapping(full(4040,3020),4040,3020,90,time).rawDomain());
        }
        assertThrows(IllegalArgumentException.class,()->f.jpegMapping(full(4040,3020),4040,3020,90,1_040_000_000L));
    }

    @Test public void croppedRawFrameIntrinsicsMapBackToTheSamePhysicalGuideAsPreview() {
        CameraCharacteristics c=camera(4.7f);
        TotalCaptureResult preview=result(), shot=result();
        var crop=rect(1000,750,2000,1500);
        for (var r:new TotalCaptureResult[]{preview,shot}) when(r.get(CaptureResult.SCALER_CROP_REGION)).thenReturn(crop);
        when(preview.get(CaptureResult.LENS_INTRINSIC_CALIBRATION)).thenReturn(new float[]{2400,2400,2000,1500,3});
        when(shot.get(CaptureResult.SCALER_RAW_CROP_REGION)).thenReturn(crop);
        when(shot.get(CaptureResult.LENS_INTRINSIC_CALIBRATION)).thenReturn(new float[]{4800,4800,2000,1500,6});
        var a=M10RPerspectiveFrame.fromAtApi(preview,"0","0",Map.of("0",c),90,size(1440,1080),
                history(),1_000_000_000L,null,false,false,35);
        var b=M10RPerspectiveFrame.fromAtApi(shot,"0","0",Map.of("0",c),90,size(1440,1080),
                history(),1_000_000_000L,null,true,false,35);
        assertEquals(a.guide.equivalentMm(),b.guide.equivalentMm(),1e-8);
        assertEquals(a.guide.crop().corners(),b.guide.crop().corners());
        assertEquals("reported_raw_crop",b.jpegMapping(full(4000,3000),4000,3000,0,1_000_000_000L).rawDomain());
    }

    @Test public void uncorrectedPreviewFollowsTheLensAlongTheEdgeAndPreservesEndpoints() {
        var t=result(); var c=camera(4.7f);
        when(t.get(CaptureResult.LENS_DISTORTION)).thenReturn(new float[]{-.22f,.018f,0,.004f,-.006f});
        for (int mode=0;mode<=1;mode++) {
            when(t.get(CaptureResult.DISTORTION_CORRECTION_MODE)).thenReturn(mode);
            var f=M10RPerspectiveFrame.fromAtApi(t,"0","0",Map.of("0",c),90,size(1440,1080),
                    history(),1_000_000_000L,null,false,false,35);
            assertEquals(mode==0,f.hasDistortedPreview());
            var a=f.screen(0); var b=f.screen(1); var mid=f.screenEdge(0,.5);
            assertEquals(a.x(),f.screenEdge(0,0).x(),1e-10);
            assertEquals(b.y(),f.screenEdge(0,1).y(),1e-10);
            double deviation=Math.hypot(mid.x()-(a.x()+b.x())/2,mid.y()-(a.y()+b.y())/2);
            if (mode==0) assertTrue(deviation>.001);
            else assertEquals(0,deviation,1e-10);
        }
    }

    @Test public void staleOrMissingGuideReturnsOriginalBitmapAndDimensions() throws Exception {
        Bitmap source=mock(Bitmap.class);
        when(source.getWidth()).thenReturn(4000);
        when(source.getHeight()).thenReturn(3000);
        var raw=mock(ImageFrame.class);
        JSONObject d=new JSONObject();
        assertSame(source,apply(source,raw,null,0,d));
        assertFalse(d.getJSONObject("perspectiveJpeg").getBoolean("applied"));
        assertEquals(4000,d.getInt("outputWidth"));
        verify(source,never()).recycle();
    }

    @Test public void settingsSurviveAQueuedRequestOrSaturationChange() throws Exception {
        var modes=M10RJpegSettings.Perspective.class;
        for (String value:new String[]{"off","guide","jpeg","unknown"}) {
            var mode=M10RJpegSettings.Perspective.fromPreference(value);
            var settings=new M10RJpegSettings(M10RJpegSettings.Sharpness.LOW,false,
                    M10RSaturation.STANDARD,M10RFileFormat.DNG_JPG,mode);
            var report=new M10RExposureReport1C(new JSONObject()).withJpegSettings(settings);
            CaptureRequest request=mock(CaptureRequest.class);
            when(request.getTag()).thenReturn(report.withSaturation(M10RSaturation.HIGH));
            assertSame(value.equals("unknown")?M10RJpegSettings.Perspective.OFF:
                    Enum.valueOf(modes,value.toUpperCase(java.util.Locale.ROOT)),M10RJpegSettings.fromRequest(request).perspective);
        }
    }
}
