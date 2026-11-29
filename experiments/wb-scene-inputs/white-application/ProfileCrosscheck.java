package com.particlesdevs.photoncamera.m10r;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.Files;
import java.nio.file.Path;
import org.json.JSONArray;
import org.json.JSONObject;

/** Numerical replay using the 1.50 capture code, with source profiles supplied on stdin. */
public final class ProfileCrosscheck {
    private static JSONObject classWeights(JSONObject raw, M10RWbShadow3Y.Profile[] profiles,
            JSONObject trial, byte[] config, byte[] table) throws Exception {
        int index = trial.getInt("profileIndex128");
        double f = M10RWbReferenceTrial.temperatureFraction(index);
        double[] source = M10RWbSourceProfiles.from(profiles).at(f);
        double[] target = M10RWbSourceProfiles.blend(Target.M10_CM_D65, Target.M10_CM_A, Math.max(0,f));
        double[] transform = M10RWbShadow3Y.multiply(target, M10RWbShadow3Y.inverse3(source));
        byte[] packet = M10RWbShadow3Y.experimentPacket();
        ByteBuffer header = ByteBuffer.wrap(packet).order(ByteOrder.LITTLE_ENDIAN);
        header.putShort(0x36, (short)trial.getInt("p36Estimate"));
        int[] anchors = {8687,10331,10242,3437,4826,9848,9812,4962};
        for (int i=0; i<anchors.length; i++) header.putShort(0x4c+2*i, (short)anchors[i]);
        long[][] values = M10RWbShadow3Y.recordsFor(M10RWbReferenceTrial.normalizedMeans(raw), transform, 1, true);
        M10RWbSelector3Y.Result selection = M10RWbSelector3Y.evaluate(values,packet,config,table);
        if (!new JSONArray(selection.selectedGainsRgb).toString().equals(trial.getJSONArray("targetGainsRGB").toString())
                || selection.measuredClassWeight != trial.getInt("measuredClassWeight")
                || selection.totalFinalWeight != trial.getInt("totalFinalWeight"))
            throw new IllegalStateException("Class trace does not reproduce the solved capture");
        JSONObject weights = new JSONObject();
        for (int i=0; i<selection.finalClassWeights16.length; i++) {
            if (selection.finalClassWeights16[i] > 0)
                weights.put(String.valueOf(i+1), new JSONObject().put("cells",selection.classCounts16[i])
                        .put("weight",selection.finalClassWeights16[i]));
        }
        return weights;
    }

    public static void main(String[] args) throws Exception {
        byte[] config = Files.readAllBytes(Path.of(args[0]));
        byte[] table = Files.readAllBytes(Path.of(args[1]));
        M10RRenderedColor1A color = new M10RRenderedColor1A(Target.M10_CM_A, Target.M10_CM_D65, Target.LOCUS);
        BufferedReader in = new BufferedReader(new InputStreamReader(System.in));
        for (String line; (line = in.readLine()) != null; ) {
            JSONObject j = new JSONObject(line);
            JSONObject raw = j.getJSONObject("raw");
            M10RWbExposureTrial exposure = M10RWbShadow3Y.exposureFromBinding(j.getJSONObject("binding"),
                    raw.getLong("imageTimestampNs"), raw.getLong("frameNumber"));
            M10RWbShadow3Y.Profile[] profiles = new M10RWbShadow3Y.Profile[2];
            for (int i = 0; i < profiles.length; i++) {
                JSONObject profile = j.getJSONArray("profiles").getJSONObject(i);
                profiles[i] = new M10RWbShadow3Y.Profile(i+1, profile.getInt("illuminant"),
                        M10RWbShadow3Y.doubles(profile.getJSONArray("calibration"), 9),
                        M10RWbShadow3Y.doubles(profile.getJSONArray("color"), 9));
            }
            JSONObject trial = M10RWbReferenceTrial.peerTrial(raw, profiles, exposure, Target.M10_CM_A,
                    Target.M10_CM_D65, color, config, table);
            JSONObject row = new JSONObject().put("capture", j.getString("capture")).put("profile", j.getString("profile"))
                    .put("sampling", j.getString("sampling"));
            for (String key : new String[] {"status","reason","p36Estimate","targetGainsRGB","targetKelvin",
                    "phoneUnitGreenNeutral","profilePaths","measuredClassWeight","totalFinalWeight"}) {
                if (trial.has(key)) row.put(key, trial.get(key));
            }
            if ("170542".equals(j.getString("capture")) && "headroom".equals(j.getString("sampling"))
                    && trial.has("targetGainsRGB")) {
                row.put("weighted_classes_at_solution", classWeights(raw, profiles, trial, config, table));
            }
            System.out.println(row);
        }
    }
}
