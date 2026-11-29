package com.particlesdevs.photoncamera.m10r;

import java.io.BufferedInputStream;
import java.io.DataInputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/** Compare suffix reuse to full reclassification for each reachable recovered control effect. */
public final class CheckIrRange {
    private static int controlForDelta(int d, int bv) {
        if (bv < 0) return 0;
        if (d <= -512) return -80;
        if (d < 0) return -80 + ((-512 - d) * -80) / 512;
        if (d <= 256) return 0;
        if (d >= 1024) return 25;
        return ((d - 256) * 25) / 768;
    }

    private static void require(boolean value, String message) {
        if (!value) throw new AssertionError(message);
    }

    private static double distance(int[] a, int[] b) {
        double ratio = 1;
        for (int i = 0; i < a.length; i++)
            ratio = Math.max(ratio, Math.max((double) a[i] / b[i], (double) b[i] / a[i]));
        return ratio;
    }

    public static void main(String[] args) throws Exception {
        byte[] config = Files.readAllBytes(Path.of(args[0]));
        byte[] table = Files.readAllBytes(Path.of(args[1]));
        try (DataInputStream in = new DataInputStream(new BufferedInputStream(System.in))) {
            int count = in.readInt();
            for (int frame = 0; frame < count; frame++) {
                byte[] packet = in.readNBytes(92);
                ByteBuffer header = ByteBuffer.wrap(packet).order(ByteOrder.LITTLE_ENDIAN);
                int bv = header.getShort(0x36), priorIr = header.getShort(0x34);
                long[][] grid = new long[352][4];
                for (long[] row : grid) for (int k = 0; k < 4; k++) row[k] = Integer.toUnsignedLong(in.readInt());
                var baseline = M10RWbSelector3Y.evaluate(grid, packet, config, table);
                int[] effects = M10RWbSelector3Y.irEffects(bv, config);
                int number = bv < 0 ? 1 : 106;
                require(effects.length == number, "control state count");
                var range = M10RWbSelector3Y.selectAcrossIr(baseline, packet, config, effects);
                List<int[]> observed = new ArrayList<>();
                for (int i = 0; i < number; i++) {
                    int effect = bv < 0 ? 0 : i - 80;
                    require(effects[i] == effect, "effects out of order");
                    int delta = -512;
                    while (delta <= 1024 && controlForDelta(delta, bv) != effect) delta++;
                    require(delta <= 1024, "unreachable effect");
                    header.putShort(0x34, (short) (bv - delta));
                    var full = M10RWbSelector3Y.evaluate(grid, packet, config, table);
                    require(ByteBuffer.wrap(full.workStages.get("after_93a8")).order(ByteOrder.LITTLE_ENDIAN)
                            .getShort(8) == effect, "full selector control");
                    var cached = M10RWbSelector3Y.selectAcrossIr(baseline, packet, config, new int[]{effect});
                    boolean usable = full.selectionRoute.equals("unsigned_weighted_mix") && full.measuredClassWeight > 0
                            && full.selectedTargetNeutral != null;
                    require(usable == (cached.gains != null), "support");
                    if (usable) {
                        require(Arrays.equals(full.selectedGainsRgb, cached.gains)
                                && cached.measuredWeight == full.measuredClassWeight
                                && cached.totalWeight == full.totalFinalWeight, "cached gains or weights");
                        observed.add(full.selectedGainsRgb);
                    }
                }
                header.putShort(0x34, (short) priorIr);
                require(range.supported == observed.size(), "supported controls");
                String candidate = "null";
                if (observed.size() == number) {
                    double optimum = Double.POSITIVE_INFINITY, span = 1;
                    int chosen = -1, baseEffect = controlForDelta((short) (bv - priorIr), bv);
                    for (int i = 0; i < number; i++) {
                        double risk = 1;
                        for (int[] other : observed) risk = Math.max(risk, distance(observed.get(i), other));
                        span = Math.max(span, risk);
                        if (risk < optimum || (risk == optimum && effects[i] == baseEffect)) {
                            optimum = risk;
                            chosen = i;
                        }
                    }
                    require(range.effect == effects[chosen] && Arrays.equals(range.gains, observed.get(chosen)), "minimax");
                    require(Math.abs(range.spanStops - Math.log(span) / Math.log(2)) < 1e-12, "span");
                    candidate = Arrays.toString(range.gains);
                } else require(range.gains == null, "partial support returned a white");
                System.out.println("{\"fixed\":" + Arrays.toString(baseline.selectedGainsRgb) + ",\"candidate\":"
                        + candidate + ",\"states\":" + number + ",\"supported\":" + range.supported
                        + ",\"span\":" + range.spanStops + "}");
            }
            require(in.read() == -1, "trailing data");
        }
    }
}
