package com.particlesdevs.photoncamera.m10r;

import java.nio.file.Files;
import java.nio.file.Path;
import org.json.JSONArray;
import org.json.JSONObject;

/** Run with the 1.50 host replay classes and the same Target constants as CalibrationReplay. */
public final class PortraitInfluence {
    public static void main(String[] args) throws Exception {
        JSONObject source = new JSONObject(Files.readString(Path.of(args[0])));
        byte[] config = Files.readAllBytes(Path.of(args[1]));
        byte[] table = Files.readAllBytes(Path.of(args[2]));
        JSONObject logged = source.getJSONObject("m10rWbSelector3Y").getJSONObject("peerCalibrationTrial");
        JSONObject raw = source.getJSONObject("photographicRawResponse2S");
        JSONObject cal = source.getJSONObject("m10rWhiteBalanceProbe1D").getJSONObject("sourceCalibration");
        M10RWbShadow3Y.Profile[] profiles = new M10RWbShadow3Y.Profile[2];
        for (int i = 1; i <= profiles.length; i++) {
            profiles[i - 1] = new M10RWbShadow3Y.Profile(i, cal.getInt("referenceIlluminant" + i),
                    CalibrationReplay.matrix(cal.getJSONArray("calibration" + i)),
                    CalibrationReplay.matrix(cal.getJSONArray("color" + i)));
        }
        profiles = M10RWbPeerProfile.adapt(profiles,
                M10RWbShadow3Y.doubles(logged.getJSONArray("sourceScaleRGB"), 3));
        M10RWbExposureTrial exposure = M10RWbShadow3Y.exposureFromBinding(source.getJSONObject("rawBinding4A"),
                raw.getLong("imageTimestampNs"), raw.getLong("frameNumber"));
        M10RRenderedColor1A color = new M10RRenderedColor1A(Target.M10_CM_A, Target.M10_CM_D65, Target.LOCUS);
        int width = raw.getInt("gridColumns"), height = raw.getInt("gridRows");
        JSONArray results = new JSONArray();
        for (int sections : new int[] {0, 1, 2, 4}) {
            for (int region = 0; region < Math.max(1, sections * sections); region++) {
                JSONObject grid = new JSONObject(raw.toString());
                JSONArray sums = grid.getJSONArray("blackSubtractedSumsCellMajor");
                for (int y = 0; y < height; y++) {
                    for (int x = 0; x < width; x++) {
                        if (sections > 0 && (y * sections / height) * sections + x * sections / width == region) {
                            for (int k = 0; k < 4; k++) sums.put(4 * (y * width + x) + k, 0);
                        }
                    }
                }
                JSONObject result = M10RWbReferenceTrial.peerTrial(grid, profiles, exposure, Target.M10_CM_A,
                        Target.M10_CM_D65, color, config, table);
                JSONObject row = new JSONObject().put("grid_subdivisions", sections).put("excluded_region", region);
                for (String key : new String[] {"status", "reason", "profilePaths", "targetGainsRGB",
                        "targetKelvin", "measuredClassWeight", "p36Estimate"}) {
                    if (result.has(key)) row.put(key, result.get(key));
                }
                if (sections == 0 && !logged.getJSONArray("targetGainsRGB").toString().equals(
                        row.getJSONArray("targetGainsRGB").toString())) throw new AssertionError("Full-frame mismatch");
                if (sections == 1 && row.has("targetGainsRGB")) throw new AssertionError("Empty grid selected a white");
                results.put(row);
            }
        }
        System.out.println(results.toString(2));
    }
}
