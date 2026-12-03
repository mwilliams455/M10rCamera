package com.particlesdevs.photoncamera.m10r;

import com.particlesdevs.photoncamera.m10r.M10RPerspectiveJpeg.Mapping;
import com.particlesdevs.photoncamera.m10r.M10RPerspectiveJpeg.RawCopy;
import com.particlesdevs.photoncamera.m10r.M10RPhonePerspective.*;
import com.particlesdevs.photoncamera.processing.ImageFrame;
import java.io.ByteArrayInputStream;
import java.util.Locale;
import java.util.Map;
import javax.xml.parsers.DocumentBuilderFactory;
import org.junit.AfterClass;
import org.junit.BeforeClass;
import org.junit.Test;
import static com.particlesdevs.photoncamera.m10r.M10RPerspectiveFrameTest.*;
import static org.junit.Assert.*;
import static org.mockito.Mockito.*;

public class M10RPerspectiveDngTest {
    private static final String NS="http://leica-camera.com/digital-shift-assistant/1.0/";
    @BeforeClass public static void keys() throws Exception { M10RCaptureMeterReference1ITest.keys(); }
    @AfterClass public static void restore() throws Exception { M10RCaptureMeterReference1ITest.restoreKeys(); }

    @Test public void embeddedCornersReferToCopiedCfaIncludingRowPaddingAndBinning() {
        Box pre=new Box(20,12,600,450);
        Lens lens=new Lens(435,438,319,233,1.7);
        Guide guide=M10RPhonePerspective.solve(lens,new Box(80,92,240,160),new Pose(0,0,0));
        RawCopy copied=new RawCopy(600,450,60,80,60,80,300,240,2);
        var m=M10RPerspectiveJpeg.mapping(guide,lens,null,pre,new Box(0,0,640,480),null,0,0,copied,128,80,0);
        assertArrayEquals(new double[]{0,0,.9375,0,.9375,1,0,1},new M10RDngProjection(m,128,80).normalizedCorners(),1e-9);
    }

    @Test public void portraitPoseUsesStoredUnrotatedCornersAndLocaleIndependentXmp() throws Exception {
        Box a=new Box(0,0,4000,3000);
        Lens lens=new Lens(2134.2,2113,2025,1509,0);
        Guide guide=M10RPhonePerspective.solve(lens,a,new Pose(23.25,-3.75,90));
        float[] k={-.015f,.008f,0,.0001f,-.0004f};
        var m=M10RPerspectiveJpeg.mapping(guide,lens,k,a,a,null,0,0,new RawCopy(4000,3000,0,0,0,0,4000,3000,1),4000,3000,0);
        var p=new M10RDngProjection(m,4000,3000);
        Locale old=Locale.getDefault(); byte[] xmp;
        try { Locale.setDefault(Locale.FRANCE); xmp=p.xmp(23.25,-3.75,guide.equivalentMm(),guide.crop().heightScale()); }
        finally { Locale.setDefault(old); }
        var factory=DocumentBuilderFactory.newInstance(); factory.setNamespaceAware(true);
        var xml=factory.newDocumentBuilder().parse(new ByteArrayInputStream(xmp));
        var desc=(org.w3c.dom.Element)xml.getElementsByTagNameNS("*","Description").item(0);
        assertEquals("False",desc.getAttributeNS(NS,"CorrectionAlreadyApplied"));
        assertEquals("True",desc.getAttributeNS(NS,"ApplyAutomatically"));
        assertEquals("23.2500000000",desc.getAttributeNS(NS,"PitchAngle"));
        assertEquals(guide.equivalentMm(),Double.parseDouble(desc.getAttributeNS(NS,"FocalLength35mm")),1e-9);
        var items=xml.getElementsByTagNameNS("*","li"); assertEquals(8,items.getLength());
        for (int i=0;i<4;i++) {
            var expected=lens.distortedPixel(guide.working().pixel(guide.crop().corners().get(i)),k);
            assertEquals(expected.x()/4000,Double.parseDouble(items.item(2*i).getTextContent()),1e-9);
            assertEquals(expected.y()/3000,Double.parseDouble(items.item(2*i+1).getTextContent()),1e-9);
        }
    }

    @Test public void curvedEdgesOutsideTheReadoutAreRejected() {
        // Under barrel distortion the diagonals move inward further than the middle of an edge.
        var m=new Mapping(300,200,new double[]{0,0,300,0,300,200,0,200},
                new double[]{150,150,150,100,0,-.15,0,0,0,0},new double[]{1,0,0,0,1,0},
                new int[]{28,10,272,190},"test");
        assertThrows(IllegalArgumentException.class,()->new M10RDngProjection(m,300,200));
    }

    @Test public void staleExposureAndMissingGeometryPreserveOrdinaryRaw() throws Exception {
        var r=result(); var camera=camera(4.7f);
        var exposure=M10RPerspectiveFrame.fromAtApi(r,"0","0",Map.of("0",camera),90,size(1440,1080),
                history(),1_000_000_000L,null,true,false,26);
        var frame=mock(ImageFrame.class);frame.timestamp=2_000_000_000L;frame.width=4000;frame.height=3000;
        var state=new M10RPerspectiveDng(frame,exposure,90);
        state.preparePreview();
        assertEquals("exposure_timestamp_mismatch",state.diagnostic(true).getString("status"));
        assertFalse(state.write(null,null));
        assertFalse(new M10RPerspectiveDng(frame,null,0).diagnostic(true).getBoolean("editEmbedded"));
    }

    @Test public void reviewSamplesTheCorrectPhasesForAllFourBayerPatterns() {
        int[] intensity={900,400,600,200};
        int[][] patterns={{0,1,2,3},{1,0,3,2},{1,3,0,2},{3,1,2,0}};
        var m=new Mapping(6,4,new double[]{0,0,6,0,6,4,0,4},new double[]{6,6,3,2,0,0,0,0,0,0},
                new double[]{1,0,0,0,1,0},new int[]{0,0,6,4},"test");
        var projection=new M10RDngProjection(m,8,4);
        for (int[] pattern:patterns) {
            var raw=java.nio.ShortBuffer.allocate(32);
            double[] black={14,16,18,20};
            for (int y=0;y<4;y++) for (int x=0;x<8;x++) {
                int phase=(y%2)*2+x%2;
                int value=(int)Math.round(black[phase]+(1023-black[phase])*intensity[pattern[phase]]/1000.0);
                raw.put(y*8+x,(short)(x>=6 ? 65535 : value));
            }
            var sample=new M10RDngPreviewSampler(projection,raw,pattern,black,1023,2,
                    (x,y,c)->c==3?2:1);
            short[] band=new short[18];
            sample.band(6,4,3,1,band);
            for (int i=0;i<18;i+=3) {
                assertEquals(.45,(band[i]&65535)/65535.0,.001);
                assertEquals(.25,(band[i+1]&65535)/65535.0,.001);
                assertEquals(.20,(band[i+2]&65535)/65535.0,.001);
            }
        }
    }

    @Test public void cropOrderAndSamplesStayInBoundsAcrossPhysicalFieldsAndOrientations() {
        Box pixels=new Box(0,0,4000,3000);
        for (double focal:new double[]{7.25,13.5,24,35.75,72.1,120.2,240.5}) {
            double f=focal*4000/36;
            Lens lens=new Lens(f,f,2000,1500,0);
            for (int turn:new int[]{0,90,180,270}) {
                var guide=M10RPhonePerspective.solve(lens,pixels,new Pose(-23,4.5,turn));
                var m=M10RPerspectiveJpeg.mapping(guide,lens,null,pixels,pixels,null,0,0,
                        new RawCopy(4000,3000,0,0,0,0,4000,3000,1),4000,3000,0);
                var p=new M10RDngProjection(m,4000,3000);
                for (double c:p.normalizedCorners()) assertTrue(c>=0 && c<=1);
                for (int i=0;i<4;i++) {
                    var sample=p.at(i==1 || i==2?1:0,i>=2?1:0);
                    assertEquals(m.corners()[2*i],sample.x(),1e-8);
                    assertEquals(m.corners()[2*i+1],sample.y(),1e-8);
                }
            }
        }
    }
}
