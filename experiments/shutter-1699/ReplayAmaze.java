package com.particlesdevs.photoncamera.m10r;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.HexFormat;
import java.util.Random;

class M10RAmaze1A {
    static { System.loadLibrary("m10ramaze"); }
    static native long nativeOpen(short[] raw, int w, int h, int cfa, double scale, double r, double b, int workers);
    static native void nativeReadBand(long handle, int y, int rows, short[] band);
    static native void nativeReadSampledBand(long handle, int top, int rows, int gridW, int gridH, short[] grid);
    static native void nativeClose(long handle);
}

public class ReplayAmaze {
    private static final int BORDER = 16, GW = 176, GH = 128;

    private static byte[] bytes(short[] values, int length) {
        var packed = ByteBuffer.allocate(2 * length).order(ByteOrder.LITTLE_ENDIAN);
        packed.asShortBuffer().put(values, 0, length);
        return packed.array();
    }

    public static void main(String[] args) throws Exception {
        var file = Path.of(args[0]);
        int w = Integer.parseInt(args[1]), h = Integer.parseInt(args[2]);
        int cfa = Integer.parseInt(args[3]), workers = Integer.parseInt(args[4]);
        boolean sparse = args[5].equals("meter"), verify = args[6].equals("verify");
        int repeats = Integer.parseInt(args[7]);
        short[] raw = new short[w*h];
        if (w == 4096 && h == 3072) {
            var data = ByteBuffer.wrap(Files.readAllBytes(file)).order(ByteOrder.LITTLE_ENDIAN).asShortBuffer();
            if (data.remaining() != raw.length) throw new AssertionError("fixture shape");
            data.get(raw);
        } else {
            var random = new Random(w * 7919L + h);
            for (int i = 0; i < raw.length; i++) raw[i] = (short)random.nextInt(65536);
        }
        // Include source headroom, asymmetric neutrals and every physical Bayer phase.
        double nr = new double[]{.527, 1., .0625, 1.7}[cfa];
        double nb = new double[]{.863, .32, 16., 1.}[cfa];
        short[] band = sparse ? null : new short[w * Math.min(h, 256) * 3];
        short[] samples = new short[GW * GH * 3];
        for (int run = 0; run < repeats; run++) {
            var fullHash = MessageDigest.getInstance("SHA-256");
            if (band != null) Arrays.fill(band, (short)0xa55a);
            Arrays.fill(samples, (short)0x5aa5);
            int gy = 0;
            long start = System.nanoTime();
            long handle = M10RAmaze1A.nativeOpen(raw, w, h, cfa, .81, nr, nb, workers);
            try {
                for (int top = 0; top < h; top += 256) {
                    int rows = Math.min(256, h-top);
                    if (sparse) {
                        M10RAmaze1A.nativeReadSampledBand(handle, top, rows, GW, GH, samples);
                    } else {
                        M10RAmaze1A.nativeReadBand(handle, top, rows, band);
                        if (verify) fullHash.update(bytes(band, w*rows*3));
                        if (verify || args[5].equals("legacyMeter")) {
                            while (gy < GH) {
                                int y = BORDER + (int)((gy + .5) * (h - 2*BORDER) / GH);
                                if (y >= top + rows) break;
                                for (int gx = 0; gx < GW; gx++) {
                                    int x = BORDER + (int)((gx + .5) * (w - 2*BORDER) / GW);
                                    System.arraycopy(band, ((y-top)*w+x)*3, samples, (gy*GW+gx)*3, 3);
                                }
                                gy++;
                            }
                        }
                    }
                }
            } finally {
                M10RAmaze1A.nativeClose(handle);
            }
            long elapsed = (System.nanoTime()-start)/1_000_000;
            if (verify && !sparse && gy != GH) throw new AssertionError("incomplete grid");
            var hex = HexFormat.of();
            System.out.println(elapsed + " " + hex.formatHex(fullHash.digest()) + " " +
                    hex.formatHex(MessageDigest.getInstance("SHA-256").digest(bytes(samples, samples.length))));
        }
    }
}
