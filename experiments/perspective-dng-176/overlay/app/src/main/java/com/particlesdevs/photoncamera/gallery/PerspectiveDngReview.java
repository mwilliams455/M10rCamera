package com.particlesdevs.photoncamera.gallery;

import android.content.Context;
import android.graphics.Bitmap;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import com.bumptech.glide.Glide;
import com.bumptech.glide.Priority;
import com.bumptech.glide.Registry;
import com.bumptech.glide.RequestBuilder;
import com.bumptech.glide.RequestManager;
import com.bumptech.glide.annotation.GlideModule;
import com.bumptech.glide.load.DataSource;
import com.bumptech.glide.load.Options;
import com.bumptech.glide.load.data.DataFetcher;
import com.bumptech.glide.load.engine.GlideException;
import com.bumptech.glide.load.model.ModelLoader;
import com.bumptech.glide.load.model.ModelLoaderFactory;
import com.bumptech.glide.load.model.MultiModelLoaderFactory;
import com.bumptech.glide.module.AppGlideModule;
import com.bumptech.glide.request.RequestListener;
import com.bumptech.glide.request.RequestOptions;
import com.bumptech.glide.request.target.Target;
import com.bumptech.glide.signature.ObjectKey;
import com.particlesdevs.photoncamera.m10r.PerspectiveDngFile;
import java.io.ByteArrayInputStream;
import java.io.FileNotFoundException;
import java.io.IOException;
import java.io.InputStream;
import java.util.Locale;

/** Prefer M10RCam's corrected review for DNGs. Legacy RAWs use their original Glide request. */
@GlideModule
public final class PerspectiveDngReview extends AppGlideModule {
    private record Review(Uri uri) {}

    @Override public void registerComponents(@NonNull Context context, @NonNull Glide glide, @NonNull Registry registry) {
        registry.prepend(Review.class, InputStream.class, new ModelLoaderFactory<Review,InputStream>() {
            @NonNull @Override public ModelLoader<Review,InputStream> build(@NonNull MultiModelLoaderFactory factory) {
                return new ModelLoader<Review,InputStream>() {
                    @Override public boolean handles(@NonNull Review model) { return true; }
                    @Override public LoadData<InputStream> buildLoadData(@NonNull Review model,int w,int h,@NonNull Options opts) {
                        return new LoadData<>(new ObjectKey("m10r-upright-dng-review-1/"+model.uri),
                                new Fetch(context.getApplicationContext(),model.uri));
                    }
                };
            }
            @Override public void teardown() {}
        });
    }

    /** State belongs to this request, including memory-cache hits. It is set before the gallery target is called. */
    public static final class Result implements RequestListener<Bitmap> {
        public boolean upright;
        @Override public boolean onResourceReady(Bitmap b,Object model,Target<Bitmap> target,DataSource source,boolean first) {
            upright=model instanceof Review;
            return false;
        }
        @Override public boolean onLoadFailed(@Nullable GlideException e,Object model,Target<Bitmap> t,boolean first) {
            upright=false;
            return false;
        }
    }

    public static RequestBuilder<Bitmap> load(RequestManager manager, Uri uri, String name, RequestOptions options, Result result) {
        RequestBuilder<Bitmap> normal=manager.asBitmap().load(uri).apply(options);
        if (name==null) name=uri.getLastPathSegment();
        if (name!=null && name.contains(".") && !name.toLowerCase(Locale.ROOT).endsWith(".dng")) return normal;
        RequestBuilder<Bitmap> corrected=manager.asBitmap().load(new Review(uri)).apply(options);
        if (result!=null) corrected.addListener(result);
        return corrected.error(normal);
    }

    private static final class Fetch implements DataFetcher<InputStream> {
        private final Context context;
        private final Uri uri;
        Fetch(Context context, Uri uri) { this.context=context; this.uri=uri; }
        @Override public void loadData(@NonNull Priority priority,@NonNull DataCallback<? super InputStream> callback) {
            try {
                ParcelFileDescriptor fd=context.getContentResolver().openFileDescriptor(uri,"r");
                if (fd==null) throw new FileNotFoundException();
                try (var stream=new ParcelFileDescriptor.AutoCloseInputStream(fd)) {
                    byte[] bytes=PerspectiveDngFile.readReview(stream.getChannel());
                    if (bytes==null) throw new FileNotFoundException("No M10RCam perspective preview");
                    callback.onDataReady(new ByteArrayInputStream(bytes));
                }
            } catch (IOException | SecurityException | IllegalArgumentException e) { callback.onLoadFailed(e); }
        }
        @Override public void cleanup() {}
        @Override public void cancel() {}
        @NonNull @Override public Class<InputStream> getDataClass() { return InputStream.class; }
        @NonNull @Override public DataSource getDataSource() { return DataSource.LOCAL; }
    }
}
