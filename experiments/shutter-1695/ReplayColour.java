package com.particlesdevs.photoncamera.m10r;

import java.io.BufferedInputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.HexFormat;
import java.util.Locale;
import java.util.Scanner;

final class M10RColour3I {
    static native boolean nativeProcessTile(short[] rgb, int count, double scale,
            double[] source, int[] gains, double[] working, double[] output, int[] tone,
            int[] dg, int[] argb, long[] counters, boolean cc1First, boolean cache, long[] timing);
}

final class M10RSaturationNative {
    static native boolean encoded(short[] rgb, int count, double scale,
            double[] source, int[] gains, double[] working, double[] output, int[] tone,
            int[] dg, int[] argb, long[] counters, boolean cc1First, boolean cache, long[] timing, int word);
}

/** Calls the same JNI functions and uses the same band height and four-worker cap as the handset. */
public final class ReplayColour {
    private static double[] matrix(Scanner scanner) {
        double[] values = new double[9];
        for (int i = 0; i < values.length; i++) values[i] = scanner.nextDouble();
        return values;
    }

    private static ByteBuffer little(byte[] bytes) {
        return ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN);
    }

    public static void main(String[] args) throws Exception {
        Path records = Path.of(args[0]);
        int saturation = Integer.parseInt(args[1]);
        boolean cc1First = Boolean.parseBoolean(args[2]);
        System.loadLibrary(saturation == 8192 ? "m10rcolour3i" : "m10rsaturation159");
        try (Scanner config = new Scanner(records.resolve("parameters.txt")).useLocale(Locale.ROOT);
             var input = new BufferedInputStream(Files.newInputStream(records.resolve("rgb.u16")))) {
            int width = config.nextInt(), height = config.nextInt();
            double scale = config.nextDouble();
            double[] source = matrix(config);
            int[] gains = {config.nextInt(), config.nextInt(), config.nextInt()};
            double[] working = matrix(config), output = matrix(config);
            int[] tone = new int[10240], dg = new int[32768];
            little(Files.readAllBytes(records.resolve("TONE.bin"))).asIntBuffer().get(tone);
            var dgWords = little(Files.readAllBytes(records.resolve("DG.bin"))).asShortBuffer();
            for (int i = 0; i < dg.length; i++) dg[i] = Short.toUnsignedInt(dgWords.get());

            int bandPixels = width * 256;
            byte[] rawBytes = new byte[bandPixels * 6], argbBytes = new byte[bandPixels * 4];
            short[] rgb = new short[bandPixels * 3];
            int[] argb = new int[bandPixels];
            long[] counters = new long[24], perf = new long[12];
            MessageDigest frame = MessageDigest.getInstance("SHA-256");
            MessageDigest band = MessageDigest.getInstance("SHA-256");
            long elapsedNs = 0, hits = 0, misses = 0;
            for (int y = 0; y < height; y += 256) {
                int count = width * Math.min(256, height - y);
                if (input.readNBytes(rawBytes, 0, count * 6) != count * 6)
                    throw new IllegalArgumentException("incomplete RGB band");
                little(rawBytes).asShortBuffer().get(rgb, 0, count * 3);
                boolean applied;
                if (saturation == 8192) {
                    applied = M10RColour3I.nativeProcessTile(rgb, count, scale, source, gains, working,
                            output, tone, dg, argb, counters, cc1First, true, perf);
                } else {
                    applied = M10RSaturationNative.encoded(rgb, count, scale, source, gains, working,
                            output, tone, dg, argb, counters, cc1First, true, perf, saturation);
                }
                if (!applied || perf[4] + perf[5] != count || perf[10] != 1)
                    throw new AssertionError("native render or telemetry failed");
                little(argbBytes).asIntBuffer().put(argb, 0, count);
                frame.update(argbBytes, 0, count * 4);
                band.update(argbBytes, 0, count * 4);
                System.out.println("band " + y + " " + HexFormat.of().formatHex(band.digest()));
                elapsedNs += perf[0];
                hits += perf[4];
                misses += perf[5];
            }
            if (input.read() != -1) throw new IllegalArgumentException("unexpected trailing RGB data");
            System.out.println("frame " + HexFormat.of().formatHex(frame.digest()));
            System.out.println("counters " + Arrays.toString(counters));
            System.out.printf(Locale.ROOT, "timing %.3f %d %d%n", elapsedNs / 1e6, hits, misses);
        }
    }
}
