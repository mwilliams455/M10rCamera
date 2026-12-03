package com.particlesdevs.photoncamera.m10r;

import org.junit.Test;
import static org.junit.Assert.*;
import static com.particlesdevs.photoncamera.m10r.M10RPhonePerspective.*;
import com.particlesdevs.photoncamera.m10r.M10RPerspectiveGeometry.Point;

public class M10RPhonePerspectiveTest {
    static final Box SOURCE = new Box(0,0,3600,2400);
    static Lens lens(double f) {return new Lens(f*100,f*100,1800,1200,0);}

    @Test public void matchesTheVerifiedFirmwareModelAtEveryCalibratedLensInAllOrientations() {
        for (int f:new int[]{16,18,21,24,28,35,50,75,90,135})
            for (int o:new int[]{0,90,180,270})
                for (int pitch:new int[]{-46,-45,-36,-8,0,14,37,45})
                    for (int roll:new int[]{-15,-4,0,7,15,16}) {
                        var leica=M10RPerspectiveGeometry.solve(pitch,roll,f,o==270?-90:o,3,2);
                        var phone=solve(lens(f),SOURCE,new Pose(pitch,roll,o)).crop();
                        assertEquals(leica.status(),phone.status());
                        assertEquals(leica.heightScale(),phone.heightScale(),1.2e-7);
                        for(int i=0;i<4;i++) assertPoint(leica.corners().get(i),phone.corners().get(i),1.2e-7);
                    }
    }

    @Test public void allPositiveFocalRangesGiveFiniteNondegenerateCropsAndContinuousZoom() {
        for (int k=0;k<=400;k++) {
            double f=0.5*Math.pow(10000.0,k/400.0);
            for (int o:new int[]{0,90,180,270}) {
                var g=solve(lens(f),SOURCE,new Pose(28,7,o));
                assertTrue(g.crop().valid());
                assertEquals(f,g.equivalentMm(),1e-8*f);
                assertTrue(g.crop().heightScale()>0 && g.crop().heightScale()<=1);
                double area=0;
                for(int i=0;i<4;i++) {
                    Point a=g.crop().corners().get(i), b=g.crop().corners().get((i+1)%4);
                    assertTrue(a.x()>=0 && a.x()<=1 && a.y()>=0 && a.y()<=1);
                    area+=a.x()*b.y()-b.x()*a.y();
                }
                assertTrue("f="+f+" orientation="+o,area>0.001 && area<1.999999);
                var nearby=solve(lens(f*1.000001),SOURCE,new Pose(28,7,o));
                for(int i=0;i<4;i++) assertPoint(g.crop().corners().get(i),nearby.crop().corners().get(i),0.00001);
            }
        }
        assertEquals(28.333333333,limit(23),1e-8);
        assertEquals(45,limit(247.6),0);
        assertTrue(limit(9.3)<24);
    }

    @Test public void replaysFourRecordedPhoneLensesAtTheirFractionalFocalLengths() {
        // Prior Xiaomi 15 Ultra sidecars supply physical focal length and full sensor width.
        // The replay assumes square pixels, full-width 4:3 input and a centered principal point.
        double[][] observed={{2.13,5.242879867553711},{8.72,13.107199668884277},
                {11.5,5.734399795532227},{25.1,9.139200210571289}};
        Box full=new Box(0,0,4000,3000);
        for(double[] pair:observed) {
            double px=pair[0]*4000/pair[1];
            Lens physical=new Lens(px,px,2000,1500,0);
            for(int o:new int[]{0,90,180,270}) {
                Guide g=solve(physical,full,new Pose(12,4,o));
                assertEquals(36*pair[0]/pair[1],g.equivalentMm(),1e-8);
                assertTrue(g.crop().valid()); assertTrue(g.crop().heightScale()<1);
            }
        }
    }

    @Test public void shiftedOpticalCentreAndSkewUseTheActualLensRays() {
        Lens asymmetric=new Lens(2400,2450,1590,1440,28);
        Box crop=new Box(140,150,3200,2330);
        var g=solve(asymmetric,crop,new Pose(12.5,-3,0));
        double baseline=0;
        for (Point uv:g.crop().corners()) {
            Point p=g.working().pixel(uv);
            assertPoint(p,asymmetric.pixel(asymmetric.ray(p)),1e-9);
            baseline+=p.x();
        }
        assertTrue(baseline>0);
        // Vertical world edges on the corrected plane must have equal rectified X.
        var q=g.crop().corners();
        for (int[] edge:new int[][]{{0,3},{1,2}}) {
            double a=correctedX(asymmetric.ray(g.working().pixel(q.get(edge[0]))),12.5,-3);
            double b=correctedX(asymmetric.ray(g.working().pixel(q.get(edge[1]))),12.5,-3);
            assertEquals(a,b,2e-8);
        }
        float[] d={0.1f,0,0,0,0};
        assertTrue(asymmetric.distortedPixel(new Point(3000,1300),d).x()>3000);
        assertPoint(new Point(1590,1440),asymmetric.distortedPixel(new Point(1590,1440),d),1e-9);
    }
    private double correctedX(Point ray,double pitch,double roll) {
        double p=Math.toRadians(pitch),r=Math.toRadians(roll);
        double x=Math.cos(r)*ray.x()+Math.sin(r)*ray.y(),y=-Math.sin(r)*ray.x()+Math.cos(r)*ray.y();
        return x/(Math.cos(p)-Math.sin(p)*y);
    }

    @Test public void cropAndPoseFollowThePhysicalLensAndFrontCameraAxes() {
        assertEquals(new Box(0,166.66666666666674,4000,2666.6666666666665),
                new Box(0,0,4000,3000).centerCrop(1.5));
        for(int mount:new int[]{0,90,180,270}) {
            for(boolean front:new boolean[]{false,true}) {
                var level=pose(0,1,0,mount,front);
                assertEquals(mount,level.rotation());
                assertEquals(0,level.roll(),1e-10);
                assertEquals(front?-30:30,pose(0,Math.sqrt(3)/2,-0.5,mount,front).pitch(),1e-8);
            }
        }
        Point raw=new Point(0.2,0.7);
        assertPoint(new Point(.3,.2),previewPoint(raw,new Box(0,0,1,1),90,false),1e-12);
        assertPoint(new Point(.7,.2),previewPoint(raw,new Box(0,0,1,1),90,true),1e-12);
        assertPoint(new Point(.8,.3),previewPoint(raw,new Box(0,0,1,1),0,false),1e-12);
    }

    @Test public void shutterPoseIsBoundToTimeAndCannotReadFutureBurstFrames() {
        M10RPoseHistory h=new M10RPoseHistory();
        assertNull(h.at(100));
        h.add(100_000_000,0,1,0); h.add(120_000_000,1,0,0);
        var first=h.at(110_000_000);
        assertEquals(0.5,first.x(),1e-12); assertEquals(0.5,first.y(),1e-12);
        h.add(150_000_000,0,0,1);
        assertEquals(0,first.z(),0);
        assertNull(h.at(300_000_000)); h.clear(); assertNull(h.at(150_000_000));
    }
    static void assertPoint(Point a,Point b,double tolerance) {
        assertEquals(a.x(),b.x(),tolerance); assertEquals(a.y(),b.y(),tolerance);
    }
}
