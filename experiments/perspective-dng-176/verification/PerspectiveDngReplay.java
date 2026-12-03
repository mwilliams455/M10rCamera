package com.particlesdevs.photoncamera.m10r;

import com.particlesdevs.photoncamera.m10r.M10RPhonePerspective.*;
import java.awt.image.BufferedImage;
import java.io.ByteArrayOutputStream;
import java.nio.*;
import java.nio.channels.FileChannel;
import java.nio.file.*;
import javax.imageio.ImageIO;

/** Desktop replay: use the shipping sampler and container, with an explicit gamma curve for pixel comparisons. */
public final class PerspectiveDngReplay {
    public static void main(String[] args) throws Exception {
        Path source=Path.of(args[0]), cfa=Path.of(args[1]), out=Path.of(args[2]);
        int w=Integer.parseInt(args[3]), h=Integer.parseInt(args[4]), turn=Integer.parseInt(args[5]);
        int white=Integer.parseInt(args[6]);
        double[] black=new double[4];
        int[] phase=new int[4];
        for(int i=0;i<4;i++){black[i]=Double.parseDouble(args[7+i]);phase[i]=Integer.parseInt(args[11+i]);}
        // The historical exposure has no pose recording. These known inputs exercise the new feature.
        double pitch=18.25, roll=-3.5;
        Lens lens=new Lens(w*0.87,w*0.87,w*0.5,h*0.5,0);
        Box field=new Box(0,0,w,h);
        Guide guide=M10RPhonePerspective.solve(lens,field,new Pose(pitch,roll,turn));
        var mapping=M10RPerspectiveJpeg.mapping(guide,lens,null,field,field,null,0,0,
                new M10RPerspectiveJpeg.RawCopy(w,h,0,0,0,0,w,h,1),w,h,0);
        M10RDngProjection project=new M10RDngProjection(mapping,w,h);
        try (var raw=FileChannel.open(cfa); var original=FileChannel.open(source);
             var dest=FileChannel.open(out,StandardOpenOption.WRITE,StandardOpenOption.CREATE,StandardOpenOption.TRUNCATE_EXISTING)) {
            ShortBuffer data=raw.map(FileChannel.MapMode.READ_ONLY,0,raw.size()).order(ByteOrder.LITTLE_ENDIAN).asShortBuffer();
            var sampler=new M10RDngPreviewSampler(project,data,phase,black,white,1,null);
            int width=mapping.width()>=mapping.height()?960:640, height=1600-width;
            BufferedImage img=new BufferedImage(turn%180==0?width:height,turn%180==0?height:width,BufferedImage.TYPE_INT_RGB);
            short[] rgb=new short[width*3];
            for(int y=0;y<height;y++) {
                sampler.band(width,height,y,1,rgb);
                for(int x=0;x<width;x++) {
                    int v=0;
                    for (int i=0;i<3;i++) v=v*256+(int)Math.round(255*Math.pow((rgb[x*3+i]&65535)/65535.0,1/2.2));
                    switch(turn) {
                        case 0 -> img.setRGB(x,y,v);
                        case 90 -> img.setRGB(height-y-1,x,v);
                        case 180 -> img.setRGB(width-x-1,height-y-1,v);
                        case 270 -> img.setRGB(y,width-x-1,v);
                        default -> throw new IllegalArgumentException("turn");
                    }
                }
            }
            var jpg=new ByteArrayOutputStream();
            if (!ImageIO.write(img,"JPEG",jpg)) throw new IllegalStateException("JPEG");
            var thumb=new PerspectiveDngFile.Preview(jpg.toByteArray(),img.getWidth(),img.getHeight());
            var bytes=original.map(FileChannel.MapMode.READ_ONLY,0,original.size());
            if (!PerspectiveDngFile.write(dest,bytes,w,h,project.xmp(pitch,roll,guide.equivalentMm(),guide.crop().heightScale()),thumb))
                throw new IllegalArgumentException("Not the app's original single-IFD DNG");
            try(var reread=FileChannel.open(out)) {
                if (!java.util.Arrays.equals(thumb.jpeg(),PerspectiveDngFile.readReview(reread))) throw new AssertionError("Gallery bytes");
            }
        }
    }
}
