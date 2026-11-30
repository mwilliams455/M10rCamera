package com.particlesdevs.photoncamera.m10r;

import java.io.BufferedInputStream;
import java.io.DataInputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;

/** Calls the unchanged 1.58 JNI reference and the three 1.59 production JNI entries. */
public class VerifyTiles {
    private static final int PIXELS = 64 * 64;
    private static int[] ints(DataInputStream in, int count) throws Exception {
        int[] result = new int[count];
        for (int i = 0; i < count; i++) result[i] = in.readInt();
        return result;
    }
    private static double[] matrix(DataInputStream in) throws Exception {
        double[] m = new double[9];
        for (int i = 0; i < m.length; i++) m[i] = in.readDouble();
        return m;
    }
    private static void match(int[] expected, int[] actual, String label) {
        if (!Arrays.equals(expected, actual)) throw new AssertionError(label);
    }
    public static void main(String[] args) throws Exception {
        double[] id = {1,0,0,0,1,0,0,0,1};
        System.loadLibrary("dngCreator");
        try (DataInputStream in = new DataInputStream(new BufferedInputStream(Files.newInputStream(Path.of(args[0]))))) {
            int scenes = in.readInt();
            int[] tone = ints(in,10240), dg = ints(in,32768);
            for (int scene = 0; scene < scenes; scene++) {
                String name = in.readUTF();
                int[] gains = ints(in,3);
                double[] working = matrix(in), dest = matrix(in);
                short[] sample = new short[3*PIXELS];
                for (int i=0; i<sample.length; i++) sample[i] = in.readShort();
                for (int word : new int[]{6964,8192,9830}) {
                    int[] expected = ints(in,PIXELS);
                    int[] reference = new int[PIXELS], cached = new int[PIXELS], encoded = new int[PIXELS];
                    long[] rc = new long[24], cc = new long[24], ec = new long[24];
                    if (word == 8192) {
                        int[] legacy = new int[PIXELS];
                        M10RNativeRenderer.nativeProcessTile(sample,PIXELS,1,id,gains,working,dest,tone,dg,
                                legacy,new long[24],true);
                        match(expected,legacy,name+" released Standard");
                    }
                    M10RSaturationNative.reference(sample,PIXELS,1,id,gains,working,dest,tone,dg,reference,rc,true,word);
                    if (!M10RSaturationNative.cached(sample,PIXELS,1,id,gains,working,dest,tone,dg,cached,cc,
                            true,true,new long[12],word)) throw new AssertionError("cached tile rejected");
                    if (!M10RSaturationNative.encoded(sample,PIXELS,1,id,gains,working,dest,tone,dg,encoded,ec,
                            true,true,new long[12],word)) throw new AssertionError("encoded tile rejected");
                    match(expected,reference,name+" reference "+word);
                    match(expected,cached,name+" cached "+word);
                    match(expected,encoded,name+" encoded "+word);
                    if (rc[8] != PIXELS || !Arrays.equals(rc,cc) || !Arrays.equals(rc,ec))
                        throw new AssertionError(name+" counters");
                }
                System.out.println(name+" "+PIXELS+" samples, three settings matched");
            }
            if (in.read()!=-1) throw new AssertionError("Unexpected trailing input");
        }
    }
}

/** Minimal JNI declaration to call the previous binary without the Android application runtime. */
class M10RNativeRenderer {
    static native void nativeProcessTile(short[] rgb,int pixels,double inverseScale,double[] source,int[] gains,
            double[] working,double[] output,int[] tone,int[] dg,int[] argb,long[] counts,boolean cc1BeforeDg);
}
