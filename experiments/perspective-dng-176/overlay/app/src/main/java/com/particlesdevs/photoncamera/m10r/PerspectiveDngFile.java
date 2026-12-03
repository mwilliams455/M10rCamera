package com.particlesdevs.photoncamera.m10r;

import java.io.EOFException;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.channels.FileChannel;
import java.nio.channels.WritableByteChannel;
import java.nio.charset.StandardCharsets;

/** Adds an optional edit and a reduced image to the app's classic-TIFF CFA DNG. */
public final class PerspectiveDngFile {
    private static final int SUB_IFDS = 330, XMP = 700, PREVIEW_APP = 50966;
    private static final byte[] APP = "M10RCam Perspective\0".getBytes(StandardCharsets.US_ASCII);
    private static final int MAX_PREVIEW = 4 * 1024 * 1024;
    private static final int PREVIEW_TAGS = 14;

    private PerspectiveDngFile() {}

    // The thumbnail has already been rotated into display orientation. The RAW keeps its own tag.
    public record Preview(byte[] jpeg, int width, int height) {
        public Preview {
            if (width <= 0 || height <= 0 || width > 1440 || height > 1440 || jpeg == null ||
                    jpeg.length < 4 || jpeg.length > MAX_PREVIEW || jpeg[0] != (byte)255 || jpeg[1] != (byte)216 ||
                    jpeg[jpeg.length - 2] != (byte)255 || jpeg[jpeg.length - 1] != (byte)217)
                throw new IllegalArgumentException("invalid_perspective_preview");
        }
    }

    private static ByteOrder order(ByteBuffer b) {
        if (b.remaining() < 8) throw new IllegalArgumentException("short_tiff_header");
        int v = (b.get(0) & 255) * 256 + (b.get(1) & 255);
        if (v == 0x4949) return ByteOrder.LITTLE_ENDIAN;
        if (v == 0x4d4d) return ByteOrder.BIG_ENDIAN;
        throw new IllegalArgumentException("not_tiff");
    }

    private static int u16(ByteBuffer b, int p) { return Short.toUnsignedInt(b.getShort(p)); }

    private static int directorySize(int count) {
        if (count < 1 || count > 1024) throw new IllegalArgumentException("invalid_tiff_directory");
        return 6 + 12 * count;
    }

    private static int align(long p) {
        if (p < 0 || p >= Integer.MAX_VALUE - 1) throw new IllegalArgumentException("dng_too_large");
        return ((int)p + 1) & ~1;
    }

    private static int entry(ByteBuffer dir, int tag) {
        int n = u16(dir, 0);
        for (int i = 0; i < n; i++) if (u16(dir, 2 + i*12) == tag) return 2 + i*12;
        return -1;
    }

    private static int scalar(ByteBuffer dir, int tag) {
        int e = entry(dir, tag);
        if (e < 0 || dir.getInt(e + 4) != 1) return -1;
        return switch (u16(dir, e + 2)) {
            case 3 -> u16(dir, e + 8);
            case 4, 13 -> dir.getInt(e + 8);
            default -> -1;
        };
    }

    private static void put(ByteBuffer out, int tag, int type, int count, int value) {
        out.putShort((short)tag).putShort((short)type).putInt(count);
        if (type == 3 && count == 1) out.putShort((short)value).putShort((short)0);
        else out.putInt(value);
    }

    private static ByteBuffer section(ByteBuffer b, int start, int length) {
        if (start < 0 || length < 0 || start > b.limit() - length) throw new IllegalArgumentException("invalid_tiff_offset");
        ByteBuffer s = b.duplicate();
        s.position(start).limit(start + length);
        return s.slice().order(b.order());
    }

    private record Parts(ByteBuffer header, ByteBuffer originalBody, ByteBuffer tail) {}

    private static Parts prepare(ByteBuffer encoded, int width, int height, byte[] xml, Preview preview) {
        ByteBuffer b = encoded.slice();
        b.order(order(b));
        if (u16(b, 2) != 42 || xml == null || xml.length <= 4 || xml.length > 32768)
            throw new IllegalArgumentException("unsupported_dng");
        int first = b.getInt(4);
        if (first < 8 || first > b.limit() - 2) throw new IllegalArgumentException("invalid_raw_directory");
        int n = u16(b, first);
        ByteBuffer dir = section(b, first, directorySize(n));
        if (scalar(dir,256) != width || scalar(dir,257) != height || scalar(dir,262) != 32803 ||
                entry(dir,50706) < 0 || entry(dir,XMP) >= 0 || entry(dir,SUB_IFDS) >= 0 ||
                entry(dir,50719) >= 0 || entry(dir,50720) >= 0)
            throw new IllegalArgumentException("unexpected_raw_directory");
        // The native writer sets its copied RAW frame as the DNG ActiveArea. Check that contract.
        int e = entry(dir,50829);
        if (e >= 0) {
            if (u16(dir,e+2) != 4 || dir.getInt(e+4) != 4) throw new IllegalArgumentException("unknown_active_area");
            ByteBuffer a = section(b,dir.getInt(e+8),16);
            if (a.getInt()!=0 || a.getInt()!=0 || a.getInt()!=height || a.getInt()!=width)
                throw new IllegalArgumentException("different_active_area");
        }

        int root = align(b.remaining()), extra = preview == null ? 1 : 2;
        int sub = align((long)root + directorySize(n + extra));
        int xmlAt = preview == null ? sub : align((long)sub + directorySize(PREVIEW_TAGS));
        int bitsAt = align((long)xmlAt + xml.length);
        int appAt = bitsAt + 6;
        int jpegAt = align((long)appAt + APP.length);
        int end = preview == null ? bitsAt : align((long)jpegAt + preview.jpeg.length);
        int bodyEnd = b.remaining();
        ByteBuffer tail = ByteBuffer.allocate(end - bodyEnd).order(b.order());
        tail.position(root-bodyEnd);
        tail.putShort((short)(n+extra));
        boolean needSub = preview != null, needXmp = true;
        int last = -1;
        for (int i=0; i<=n; i++) {
            int pos = 2 + 12*i, tag = i == n ? 65536 : u16(dir,pos);
            if (tag <= last) throw new IllegalArgumentException("unsorted_raw_directory");
            if (needSub && tag > SUB_IFDS) { put(tail,SUB_IFDS,4,1,sub); needSub=false; }
            if (needXmp && tag > XMP) { put(tail,XMP,1,xml.length,xmlAt); needXmp=false; }
            if (i < n) tail.put(section(dir,pos,12));
            last = tag;
        }
        tail.putInt(dir.getInt(2+12*n));
        if (preview != null) {
            tail.position(sub-bodyEnd);
            tail.putShort((short)PREVIEW_TAGS);
            put(tail,254,4,1,1);                         // reduced image
            put(tail,256,4,1,preview.width);
            put(tail,257,4,1,preview.height);
            put(tail,258,3,3,bitsAt);
            put(tail,259,3,1,7);                         // baseline JPEG in one strip
            put(tail,262,3,1,6);                         // YCbCr
            put(tail,273,4,1,jpegAt);
            put(tail,274,3,1,1);                         // upright preview
            put(tail,277,3,1,3);
            put(tail,278,4,1,preview.height);
            put(tail,279,4,1,preview.jpeg.length);
            put(tail,284,3,1,1);
            put(tail,PREVIEW_APP,2,APP.length,appAt);
            put(tail,50970,4,1,2);                       // sRGB
            tail.putInt(0);
            tail.position(bitsAt-bodyEnd);
            tail.putShort((short)8).putShort((short)8).putShort((short)8).put(APP);
            tail.position(jpegAt-bodyEnd);
            tail.put(preview.jpeg);
        }
        tail.position(xmlAt-bodyEnd);
        tail.put(xml).rewind();
        ByteBuffer header = ByteBuffer.allocate(8).order(b.order());
        header.put(section(b,0,4)).putInt(root).flip();
        return new Parts(header,section(b,8,bodyEnd-8),tail);
    }

    /** An unsupported layout returns false before any output. A partial write always throws. */
    public static boolean write(WritableByteChannel out, ByteBuffer encoded, int width, int height,
                                byte[] xml, Preview preview) throws IOException {
        Parts p;
        try { p = prepare(encoded,width,height,xml,preview); }
        catch (IllegalArgumentException | OutOfMemoryError invalid) { return false; }
        for (ByteBuffer block : new ByteBuffer[]{p.header,p.originalBody,p.tail})
            while (block.hasRemaining()) if (out.write(block) <= 0) throw new IOException("DNG write made no progress");
        return true;
    }

    private static ByteBuffer read(FileChannel file, long start, int size, ByteOrder order) throws IOException {
        if (start < 0 || size < 0 || start > file.size()-size) throw new EOFException();
        ByteBuffer b = ByteBuffer.allocate(size).order(order);
        while (b.hasRemaining()) if (file.read(b,start+b.position())<=0) throw new EOFException();
        b.flip();
        return b;
    }

    private static ByteBuffer readDirectory(FileChannel f, long at, ByteOrder order) throws IOException {
        int n = u16(read(f,at,2,order),0);
        return read(f,at,directorySize(n),order);
    }

    /** Read only our upright, corrected JPEG. Ordinary DNGs retain the gallery's standard decoder. */
    public static byte[] readReview(FileChannel file) throws IOException {
        try {
            ByteBuffer h = read(file,0,8,ByteOrder.LITTLE_ENDIAN);
            ByteOrder o = order(h);
            h.order(o);
            if (u16(h,2)!=42) return null;
            ByteBuffer root = readDirectory(file,h.getInt(4),o);
            int sub = scalar(root,SUB_IFDS);
            if (sub < 8 || entry(root,XMP)<0) return null;
            ByteBuffer small = readDirectory(file,sub,o);
            if (scalar(small,254)!=1 || scalar(small,259)!=7 || scalar(small,274)!=1) return null;
            int name = entry(small,PREVIEW_APP);
            if (name<0 || u16(small,name+2)!=2 || small.getInt(name+4)!=APP.length) return null;
            if (!java.util.Arrays.equals(APP,read(file,small.getInt(name+8),APP.length,o).array())) return null;
            int length = scalar(small,279);
            if (length<4 || length>MAX_PREVIEW || scalar(small,273)<8) return null;
            return read(file,scalar(small,273),length,o).array();
        } catch (IllegalArgumentException | EOFException e) { return null; }
    }
}
