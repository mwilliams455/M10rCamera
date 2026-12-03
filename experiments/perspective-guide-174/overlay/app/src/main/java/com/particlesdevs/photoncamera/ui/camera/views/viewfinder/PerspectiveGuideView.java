package com.particlesdevs.photoncamera.ui.camera.views.viewfinder;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.os.SystemClock;
import android.util.AttributeSet;
import android.view.View;
import com.particlesdevs.photoncamera.R;
import com.particlesdevs.photoncamera.capture.CaptureController;
import com.particlesdevs.photoncamera.m10r.M10RPerspectiveFrame;

/** Passive overlay in the same sharp preview rectangle as the AF indicators. */
public final class PerspectiveGuideView extends View {
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path path = new Path();
    private final float dp;
    private M10RPerspectiveFrame frame;
    private CaptureController owner;
    private final Runnable expire = this::invalidate;

    public PerspectiveGuideView(Context context, AttributeSet attrs) {
        super(context, attrs);
        dp = getResources().getDisplayMetrics().density;
        paint.setStrokeJoin(Paint.Join.ROUND);
    }
    public void setFrame(M10RPerspectiveFrame next, CaptureController controller) {
        if (frame == next && owner == controller) return;
        frame=next; owner=controller;
        removeCallbacks(expire);
        if (next != null) postDelayed(expire, Math.max(1, 501-(SystemClock.elapsedRealtimeNanos()-next.observed)/1_000_000));
        invalidate();
    }
    @Override protected void onDetachedFromWindow() {
        removeCallbacks(expire); frame=null; owner=null;
        super.onDetachedFromWindow();
    }
    @Override protected void onDraw(Canvas canvas) {
        if (frame==null || owner==null || SystemClock.elapsedRealtimeNanos()-frame.observed>=500_000_000) return;
        owner.presentedPerspectiveGuide(frame);
        if (frame.guide==null || !frame.guide.crop().valid()) {
            int text=switch(frame.status) {case "pitch_limit"->R.string.m10r_perspective_pitch;
                case "roll_limit"->R.string.m10r_perspective_roll; case "pose_unavailable"->R.string.m10r_perspective_pose;
                default->R.string.m10r_perspective_lens;};
            paint.setStyle(Paint.Style.FILL); paint.setTextSize(12*dp); paint.setColor(Color.WHITE);
            paint.setShadowLayer(2*dp,0,dp,Color.BLACK);
            canvas.drawText(getResources().getString(text),12*dp,26*dp,paint); paint.clearShadowLayer();
            return;
        }
        path.reset();
        for (int i=0; i<4; i++) {
            var uv=frame.screen(i);
            float x=(float)(uv.x()*getWidth()), y=(float)(uv.y()*getHeight());
            if (i==0) path.moveTo(x,y); else path.lineTo(x,y);
        }
        path.close(); paint.setStyle(Paint.Style.STROKE);
        paint.setColor(0xb0000000); paint.setStrokeWidth(3*dp); canvas.drawPath(path,paint);
        paint.setColor(Color.WHITE); paint.setStrokeWidth(1.3f*dp); canvas.drawPath(path,paint);
    }
}
