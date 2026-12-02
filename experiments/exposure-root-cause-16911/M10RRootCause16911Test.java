package com.particlesdevs.photoncamera.m10r;

import org.json.JSONObject;
import org.junit.Test;
import static org.junit.Assert.*;

/** Reproduction on the 1.69.11 source: a launch RAW is latched as calibrated, then the next settled RAW moves the shot. */
public class M10RRootCause16911Test {
    private static final long MS=1_000_000L, NOW=1_100*MS, SENSOR=9_000*MS;
    private static final long TICK=M10RLiveMeterTiming162.PERIOD_NS, SHUTTER=10*MS;
    private static final String KEY="2:4096x3072:0";
    private final M10RLiveMeterTiming162 meter=new M10RLiveMeterTiming162();
    private final M10RPreviewPlan1ATest fixture=new M10RPreviewPlan1ATest();

    private static double ev(double v) { return M10RLiveMeterTiming162.log2(v); }
    private static double planEv(M10RPreviewPlan1A p) { return ev((double)p.selection.exposureNs*p.selection.iso); }
    /** A RAW plan anchored to the phone's AE at reading i, completed 50 ms later. */
    private M10RPreviewPlan1A raw(long id,int reading,int iso,double compensation) {
        var p=fixture.plan(compensation,false);
        long done=NOW+reading*TICK+50*MS;
        return new M10RPreviewPlan1A(id,p.owner,p.cameraKey,p.controls,done-60*MS,done,
                SHUTTER,iso,p.selection,null,SENSOR+reading*TICK);
    }
    private double draw(M10RPreviewPlan1A p,int iso,long now) {
        double delivered=(double)SHUTTER*iso;
        double desired=meter.followPlan(p,false,delivered,1,now);
        return ev(delivered*meter.displayScale(delivered,desired,meter.followSource(),now));
    }
    /** The frozen view the shutter judges, built from the meter's own diagnostics. */
    private JSONObject view(int reading,long now) throws Exception {
        long sensor=SENSOR+reading*TICK;
        var frame=new JSONObject().put("physicalKey",KEY).put("textureTimestampNs",sensor)
                .put("metadataTimestampNs",sensor).put("previewShutterNs",SHUTTER).put("previewIso",1600)
                .put("modeDrawn","exposure_simulation").put("settled",true).put("exactTimestamp",true)
                .put("meterTiming162",meter.diagnostics(now));
        return new JSONObject().put("status","measured").put("meterTiming162Enabled",true)
                .put("ageMs",10.0).put("frame",frame);
    }

    @Test public void aLaunchRawIsLatchedAndTheNextSettledRawMovesTheShot() throws Exception {
        // Launch in a dim room. The scene is steady; the phone's AE climbs from ISO 700 to
        // 1600 over the first second. RAW plans follow the phone's AE, as M10-R plans do: the
        // plan for the settled phone is compensation 0, the launch plan log2(700/1600) below it.
        int[] iso={700,900,1150,1400,1600,1600,1600,1600,1600,1600,1600,1600,1600};
        var launch=raw(7,0,iso[0],ev(700/1600.0));
        double shown=0, atShot1=Double.NaN;
        for (int i=0;i<=8;i++) {
            assertTrue(meter.observe(SENSOR+i*TICK,NOW+i*TICK,SHUTTER,iso[i],.05*iso[i]/700.0,0,2,0));
            draw(launch,iso[i],NOW+i*TICK+60*MS);
            atShot1=draw(launch,iso[i],NOW+i*TICK+60*MS+TICK/2);
        }
        long press1=NOW+8*TICK+70*MS;
        JSONObject d1=meter.diagnostics(press1);
        // The level still comes from the launch RAW, and nothing about it looks uncalibrated.
        assertEquals("first_RAW",d1.getString("lastAlignment"));
        assertEquals(0,d1.getDouble("rawMinusLevelEv"),1e-12);
        assertFalse(d1.getBoolean("adjusting"));
        shown=M10RLiveView161.steadyShutterProduct(view(8,press1),KEY,launch.id,0);
        assertTrue("1.69.11 latches the launch level",shown>0);
        assertEquals(planEv(launch),ev(shown),.02);

        // The first background RAW with the phone settled: compensation 0.
        var settled=raw(20,9,1600,0);
        double atShot2=Double.NaN;
        for (int i=9;i<=12;i++) {
            assertTrue(meter.observe(SENSOR+i*TICK,NOW+i*TICK,SHUTTER,iso[i],.05*iso[i]/700.0,0,2,0));
            draw(settled,iso[i],NOW+i*TICK+60*MS);
            atShot2=draw(settled,iso[i],NOW+i*TICK+60*MS+TICK/2);
        }
        long press2=NOW+12*TICK+70*MS;
        JSONObject d2=meter.diagnostics(press2);
        assertEquals("settled_RAW_first",d2.getString("lastAlignment"));
        double shown2=M10RLiveView161.steadyShutterProduct(view(12,press2),KEY,settled.id,0);
        assertTrue(shown2>0);
        // Same scene, live reading unchanged: the second press is 1.19 stops brighter.
        System.out.printf("ROOTCAUSE shot1 %.3f shot2 %.3f diff %.3f reading1 %.3f reading2 %.3f offset1 %.3f offset2 %.3f%n",
                ev(shown),ev(shown2),ev(shown2/shown),d1.getDouble("liveReadingEv"),d2.getDouble("liveReadingEv"),
                d1.getDouble("levelOffsetEv"),d2.getDouble("levelOffsetEv"));
        assertEquals(0,d2.getDouble("liveReadingEv")-d1.getDouble("liveReadingEv"),1e-9);
        assertEquals(ev(1600/700.0),ev(shown2/shown),.03);
    }
}
