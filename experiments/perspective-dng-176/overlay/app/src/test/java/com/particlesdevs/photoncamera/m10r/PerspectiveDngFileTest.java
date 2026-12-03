package com.particlesdevs.photoncamera.m10r;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.channels.Channels;
import java.nio.channels.FileChannel;
import java.nio.channels.WritableByteChannel;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import org.junit.Test;
import static org.junit.Assert.*;

public class PerspectiveDngFileTest {
    private static final byte[] XML="<x:xmpmeta></x:xmpmeta>".getBytes(java.nio.charset.StandardCharsets.US_ASCII);
    private static final byte[] JPEG={(byte)255,(byte)216,17,42,(byte)255,(byte)217};
    private static ByteBuffer original(ByteOrder o) {
        ByteBuffer b=ByteBuffer.allocate(133).order(o);
        b.putShort((short)(o==ByteOrder.LITTLE_ENDIAN?0x4949:0x4d4d)).putShort((short)42).putInt(8).putShort((short)4);
        for (int[] f:new int[][]{{256,4,1,4},{257,4,1,2},{262,4,1,32803},{50706,1,4,0x01030000}})
            b.putShort((short)f[0]).putShort((short)f[1]).putInt(f[2]).putInt(f[3]);
        b.putInt(0);
        for (int i=b.position();i<b.capacity();i++) b.put((byte)(i*7));
        b.flip();return b;
    }
    private static byte[] write(ByteBuffer raw,PerspectiveDngFile.Preview preview) throws Exception {
        var out=new ByteArrayOutputStream();
        assertTrue(PerspectiveDngFile.write(Channels.newChannel(out),raw,4,2,XML,preview));
        return out.toByteArray();
    }

    @Test public void clonesEntriesWithoutMovingPayloadAndGalleryReadsBothByteOrders() throws Exception {
        for (var o:new ByteOrder[]{ByteOrder.BIG_ENDIAN,ByteOrder.LITTLE_ENDIAN}) {
            ByteBuffer b=original(o); byte[] source=b.array().clone();
            byte[] written=write(b,new PerspectiveDngFile.Preview(JPEG,3,2));
            assertArrayEquals(source,b.array()); assertEquals(0,b.position());
            assertArrayEquals(Arrays.copyOfRange(source,8,source.length),Arrays.copyOfRange(written,8,source.length));
            var directory=ByteBuffer.wrap(written).order(o);
            int root=directory.getInt(4);
            assertEquals(0,root%2);assertEquals(6,directory.getShort(root));
            Path path=Files.createTempFile("m10r-review",".dng");
            try {
                Files.write(path,written);
                try(var file=FileChannel.open(path)){assertArrayEquals(JPEG,PerspectiveDngFile.readReview(file));}
                Files.write(path,write(b,null));
                try(var file=FileChannel.open(path)){assertNull(PerspectiveDngFile.readReview(file));}
            } finally {Files.delete(path);}
        }
    }

    @Test public void preservesExistingAssetsAndDeclinesWrongDimensionsBeforeWriting() throws Exception {
        var b=original(ByteOrder.LITTLE_ENDIAN);
        var out=new ByteArrayOutputStream();
        assertFalse(PerspectiveDngFile.write(Channels.newChannel(out),b,8,2,XML,null));
        b.putShort(10+2*12,(short)700);
        assertFalse(PerspectiveDngFile.write(Channels.newChannel(out),b,4,2,XML,null));
        b.putInt(4,Integer.MAX_VALUE);
        assertFalse(PerspectiveDngFile.write(Channels.newChannel(out),b,4,2,XML,null));
        assertEquals(0,out.size());
    }

    @Test public void aPartialWriteFailsInsteadOfMixingTwoDngHeaders() {
        var b=original(ByteOrder.LITTLE_ENDIAN);
        var blocked=new WritableByteChannel() {
            int calls;
            public int write(ByteBuffer src) { if(calls++>0) return 0; int n=src.remaining();src.position(src.limit());return n; }
            public boolean isOpen(){return true;}
            public void close(){}
        };
        assertThrows(IOException.class,()->PerspectiveDngFile.write(blocked,b,4,2,XML,null));
    }

    @Test public void malformedPreviewOffsetsAndOtherFormatsFallBackToTheNormalViewer() throws Exception {
        Path path=Files.createTempFile("m10r-review",".dng");
        try {
            for(byte[] input:new byte[][]{new byte[]{1,2,3},original(ByteOrder.LITTLE_ENDIAN).array(),
                    Arrays.copyOf(write(original(ByteOrder.BIG_ENDIAN),new PerspectiveDngFile.Preview(JPEG,3,2)),140)}) {
                Files.write(path,input);
                try(var f=FileChannel.open(path)){assertNull(PerspectiveDngFile.readReview(f));}
            }
        } finally {Files.delete(path);}
    }
}
