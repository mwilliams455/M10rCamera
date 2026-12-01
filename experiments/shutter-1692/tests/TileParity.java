package com.particlesdevs.photoncamera.m10r;

import java.io.*;
import java.nio.*;
import java.nio.file.*;
import java.util.Arrays;

// Host entry points from the same AMaZE JNI source as the APK.
class M10RAmaze1A {
    static { System.loadLibrary("m10ramaze"); }
    static native long nativeOpen(short[] raw, int w, int h, int cfa, double scale, double nr, double nb, int workers);
    static native void nativeReadBand(long handle, int y, int rows, short[] buffer);
    static native void nativeClose(long handle);
}

public class TileParity {
    static short[] read(InputStream file, int count) throws IOException {
        byte[] data = file.readNBytes(2 * count);
        if (data.length != 2 * count) throw new EOFException();
        short[] out = new short[count];
        ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN).asShortBuffer().get(out);
        return out;
    }

    static void write(OutputStream file, short[] samples, int count) throws IOException {
        ByteBuffer data = ByteBuffer.allocate(2 * count).order(ByteOrder.LITTLE_ENDIAN);
        data.asShortBuffer().put(samples, 0, count);
        file.write(data.array());
    }

    public static void main(String[] args) throws Exception {
        Path dir = Path.of(args[1]);
        int w = Integer.parseInt(args[2]), h = Integer.parseInt(args[3]), cfa = Integer.parseInt(args[4]);
        var edges = new M10RAmazeBorders(w, 256, 4);
        short[] raw;
        try (var input = Files.newInputStream(dir.resolve("raw"))) { raw = read(input, w*h); }
        if ("pack".equals(args[0])) {
            try (var out = Files.newOutputStream(dir.resolve("strips"))) {
                for (int y = 0; y < h; y += 256) {
                    int rows = Math.min(256, h-y), top = Math.max(0, y-4), bottom = Math.min(h, y+rows+4);
                    if (edges.interiorBand(y, rows, h)) write(out, edges.packRaw(raw, top, bottom-top), edges.packedWidth*(bottom-top));
                }
            }
            return;
        }
        long old = M10RAmaze1A.nativeOpen(raw,w,h,cfa,1,.66,.81,4);
        long current = M10RAmaze1A.nativeOpen(raw,w,h,cfa,1,.66,.81,4);
        try (var full = Files.newInputStream(dir.resolve("full"));
             var packed = Files.newInputStream(dir.resolve("edges"))) {
            for (int y = 0; y < h; y += 256) {
                int rows = Math.min(256, h-y);
                short[] before = read(full, w*rows*3);
                short[] after;
                if (edges.interiorBand(y, rows, h)) {
                    var rgb = read(packed, edges.packedWidth*rows*3);
                    System.arraycopy(rgb, 0, edges.rgb, 0, rgb.length);
                    after = new short[before.length];
                    Arrays.fill(after, (short)0xa55a);
                    edges.copyRgbBorders(after, rows);
                } else {
                    after = before.clone();
                }
                M10RAmaze1A.nativeReadBand(old,y,rows,before);
                M10RAmaze1A.nativeReadBand(current,y,rows,after);
                int mismatch = Arrays.mismatch(before,after);
                if (mismatch >= 0) throw new AssertionError("band="+y+" RGB index="+mismatch);
            }
            if (full.read()!=-1 || packed.read()!=-1) throw new AssertionError("unread samples");
        } finally {
            M10RAmaze1A.nativeClose(old); M10RAmaze1A.nativeClose(current);
        }
        System.out.printf("%dx%d cfa=%d identicalPixels=%d borderOnlyBands=%d%n", w,h,cfa,w*h,edges.bands);
    }
}
