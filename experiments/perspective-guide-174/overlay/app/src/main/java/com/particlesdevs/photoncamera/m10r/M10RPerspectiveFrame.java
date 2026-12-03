package com.particlesdevs.photoncamera.m10r;

import android.graphics.Rect;
import android.hardware.camera2.CameraCharacteristics;
import android.hardware.camera2.CaptureResult;
import android.hardware.camera2.TotalCaptureResult;
import android.os.Build;
import android.util.Size;
import android.util.SizeF;
import java.util.Map;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;
import static com.particlesdevs.photoncamera.m10r.M10RPhonePerspective.*;
import com.particlesdevs.photoncamera.m10r.M10RPerspectiveGeometry.Point;

/** Binds one Camera2 frame to its lens, reported crop and time-matched attitude. */
public final class M10RPerspectiveFrame {
    public final String cameraId, status;
    public final long imageTime, observed;
    private final Pose pose;
    private final M10RPoseHistory.Sample sample;
    private final String clock, calibration, source;
    private final Optics optics;
    private final Box stream;
    private final float focalMm;
    private final int previewMount, rotateCrop;
    private final boolean front, rawPreview;
    public final Guide guide;
    private final float[] distortion;

    private M10RPerspectiveFrame(String camera, String status, long time, long now, String clock,
            M10RPoseHistory.Sample sample, Pose pose, Optics optics, String source, float focalMm,
            Box stream, Guide guide, int previewMount, int rotateCrop, boolean front, boolean rawPreview, float[] distortion) {
        this.cameraId=camera; this.status=status; this.imageTime=time; this.observed=now; this.clock=clock;
        this.sample=sample; this.pose=pose; this.optics=optics; this.calibration=optics==null?null:optics.method;
        this.source=source; this.focalMm=focalMm; this.stream=stream; this.guide=guide;
        this.previewMount=previewMount; this.rotateCrop=rotateCrop; this.front=front; this.rawPreview=rawPreview;
        this.distortion=distortion==null?null:distortion.clone();
    }

    public static M10RPerspectiveFrame unavailable(String id, String why, long time, long now) {
        return new M10RPerspectiveFrame(id,why,time,now,null,null,null,null,null,0,null,null,0,0,false,false,null);
    }
    private record Optics(Lens lens, String method, Box active, Box pre) {}

    private static Box area(Rect r) {
        if (r==null || r.isEmpty()) throw new IllegalArgumentException("missing_active_array");
        return new Box(r.left,r.top,r.width(),r.height());
    }

    private static float focal(CaptureResult r, CameraCharacteristics c) {
        Float measured = r==null ? null : r.get(CaptureResult.LENS_FOCAL_LENGTH);
        if (measured!=null && Float.isFinite(measured) && measured>0) return measured;
        float[] fixed=c.get(CameraCharacteristics.LENS_INFO_AVAILABLE_FOCAL_LENGTHS);
        return fixed!=null && fixed.length==1 && Float.isFinite(fixed[0]) && fixed[0]>0 ? fixed[0] : 0;
    }

    private static boolean usable(float[] k) {
        if (k==null || k.length!=5 || !(k[0]>0 && k[1]>0)) return false;
        for (float v:k) if (!Float.isFinite(v)) return false;
        return true;
    }

    private static Optics optics(CameraCharacteristics c, CaptureResult r, boolean maximum, float focal) {
        Rect active=c.get(maximum ? CameraCharacteristics.SENSOR_INFO_ACTIVE_ARRAY_SIZE_MAXIMUM_RESOLUTION :
                CameraCharacteristics.SENSOR_INFO_ACTIVE_ARRAY_SIZE);
        Rect pre=c.get(maximum ? CameraCharacteristics.SENSOR_INFO_PRE_CORRECTION_ACTIVE_ARRAY_SIZE_MAXIMUM_RESOLUTION :
                CameraCharacteristics.SENSOR_INFO_PRE_CORRECTION_ACTIVE_ARRAY_SIZE);
        Box a=area(active!=null?active:pre), p=pre==null?a:area(pre);
        float[] k=r==null?null:r.get(CaptureResult.LENS_INTRINSIC_CALIBRATION);
        String method="frame_intrinsics";
        float[] fixed=c.get(CameraCharacteristics.LENS_INFO_AVAILABLE_FOCAL_LENGTHS);
        if (!usable(k)) {
            // A zoom lens's static calibration may describe a different focal setting.
            k=(fixed==null || fixed.length<=1)?c.get(maximum?CameraCharacteristics.LENS_INTRINSIC_CALIBRATION_MAXIMUM_RESOLUTION:
                    CameraCharacteristics.LENS_INTRINSIC_CALIBRATION):null;
            method="physical_intrinsics";
            if (usable(k) && fixed!=null && fixed.length==1 && fixed[0]>0 && focal>0 && fixed[0]!=focal) {
                double scale=focal/(double)fixed[0];
                return new Optics(new Lens(k[0]*scale,k[1]*scale,p.x()+k[2],p.y()+k[3],k[4]*scale),
                        "physical_intrinsics_scaled_by_frame_focal",a,p);
            }
        }
        if (usable(k)) return new Optics(new Lens(k[0],k[1],p.x()+k[2],p.y()+k[3],k[4]),method,a,p);
        Size pixels=c.get(maximum?CameraCharacteristics.SENSOR_INFO_PIXEL_ARRAY_SIZE_MAXIMUM_RESOLUTION:
                CameraCharacteristics.SENSOR_INFO_PIXEL_ARRAY_SIZE);
        SizeF mm=c.get(CameraCharacteristics.SENSOR_INFO_PHYSICAL_SIZE);
        if (pixels==null || mm==null || focal<=0 || !(mm.getWidth()>0 && mm.getHeight()>0))
            throw new IllegalArgumentException("missing_physical_field_of_view");
        return new Optics(new Lens(focal*pixels.getWidth()/mm.getWidth(),focal*pixels.getHeight()/mm.getHeight(),
                pixels.getWidth()/2.0,pixels.getHeight()/2.0,0),"focal_and_sensor_dimensions",a,p);
    }

    /** Crop regions are relative to the active array origin. With zoomRatio they use post-zoom coordinates. */
    static Box crop(Box active, Rect region, double zoom) {
        if (!(zoom>0 && Double.isFinite(zoom))) throw new IllegalArgumentException("invalid_zoom_ratio");
        double x=region==null?0:region.left, y=region==null?0:region.top;
        double w=region==null?active.w():region.width(), h=region==null?active.h():region.height();
        double cx=active.x()+active.w()/2, cy=active.y()+active.h()/2;
        return new Box(cx+(x-active.w()/2)/zoom,cy+(y-active.h()/2)/zoom,w/zoom,h/zoom);
    }

    private static Box intersect(Box a, Box b) {
        double x=Math.max(a.x(),b.x()), y=Math.max(a.y(),b.y());
        return new Box(x,y,Math.min(a.x()+a.w(),b.x()+b.w())-x,Math.min(a.y()+a.h(),b.y()+b.h())-y);
    }

    public static M10RPerspectiveFrame from(TotalCaptureResult total, String selected, String device,
            Map<String,CameraCharacteristics> cameras, int previewMount, Size previewSize,
            M10RPoseHistory history, long callbackTime, M10RPoseHistory.Sample started, boolean capture, boolean outputPinned) {
        return fromAtApi(total,selected,device,cameras,previewMount,previewSize,history,callbackTime,started,capture,outputPinned,Build.VERSION.SDK_INT);
    }

    static M10RPerspectiveFrame fromAtApi(TotalCaptureResult total, String selected, String device,
            Map<String,CameraCharacteristics> cameras, int previewMount, Size previewSize,
            M10RPoseHistory history, long callbackTime, M10RPoseHistory.Sample started, boolean capture, boolean outputPinned, int api) {
        String id=selected;
        long timestamp=0;
        try {
            if (total==null || selected==null || device==null || cameras==null)
                throw new IllegalArgumentException("camera_identity_unavailable");
            String active=api>=29?total.get(CaptureResult.LOGICAL_MULTI_CAMERA_ACTIVE_PHYSICAL_ID):null;
            if (selected.equals(device) && active!=null) id=active;
            CaptureResult r=api>=31?total.getPhysicalCameraTotalResults().get(id):null;
            if (r==null && api>=28) r=total.getPhysicalCameraResults().get(id);
            boolean hasPhysical=r!=null;
            if (r==null) {
                if (!id.equals(device) && !id.equals(active) && !(outputPinned && active==null))
                    throw new IllegalArgumentException("physical_result_unavailable");
                r=total;
            }
            String source=hasPhysical?"physical_result":"device_result";
            CameraCharacteristics c=cameras.get(id);
            if (c==null) throw new IllegalArgumentException("missing_physical_characteristics");
            Long ts=r.get(CaptureResult.SENSOR_TIMESTAMP);
            timestamp=ts==null?0:ts;
            CameraCharacteristics deviceChars=cameras.get(device);
            boolean realtime=deviceChars!=null && Integer.valueOf(CameraCharacteristics.SENSOR_INFO_TIMESTAMP_SOURCE_REALTIME)
                    .equals(deviceChars.get(CameraCharacteristics.SENSOR_INFO_TIMESTAMP_SOURCE));
            M10RPoseHistory.Sample sample=realtime && timestamp>0?history.at(timestamp):null;
            if (sample==null && capture && started!=null && (!realtime || timestamp<=0 ||
                    Math.abs(started.time()-timestamp)<=120_000_000)) sample=started;
            if (sample==null && !capture && !realtime) sample=history.at(callbackTime);
            if (sample==null || Math.hypot(Math.hypot(sample.x(),sample.y()),sample.z())<0.2)
                throw new IllegalArgumentException("pose_unavailable");
            String clock=!realtime?"callback_estimate":timestamp>0?"sensor_timestamp":"capture_start_sensor_timestamp";
            Integer mount=c.get(CameraCharacteristics.SENSOR_ORIENTATION), facing=c.get(CameraCharacteristics.LENS_FACING);
            if (mount==null || facing==null) throw new IllegalArgumentException("camera_mount_unavailable");
            boolean front=facing==CameraCharacteristics.LENS_FACING_FRONT;
            Pose pose=pose(sample.x(),sample.y(),sample.z(),mount,front);
            boolean max=api>=31 && Integer.valueOf(CaptureResult.SENSOR_PIXEL_MODE_MAXIMUM_RESOLUTION)
                    .equals(r.get(CaptureResult.SENSOR_PIXEL_MODE));
            boolean logicalOnly=!hasPhysical && !id.equals(device);
            float f=focal(logicalOnly?null:r,c);
            Optics optics=optics(c,logicalOnly?null:r,max,f);
            Integer mode=api>=28?r.get(CaptureResult.DISTORTION_CORRECTION_MODE):null;
            boolean uncorrected=Integer.valueOf(0).equals(mode);
            Box domain=uncorrected?optics.pre:optics.active;
            Float zoom=api>=30?r.get(CaptureResult.CONTROL_ZOOM_RATIO):null;
            Rect region=r.get(CaptureResult.SCALER_CROP_REGION);
            double ratio=zoom==null?1:zoom;
            Box field;
            Rect physicalField=api>=35 && id.equals(active)
                    ?total.get(CaptureResult.LOGICAL_MULTI_CAMERA_ACTIVE_PHYSICAL_SENSOR_CROP_REGION):null;
            if (physicalField!=null && !physicalField.isEmpty()) {
                field=intersect(domain,crop(domain,physicalField,1));
                source="reported_physical_sensor_crop";
            } else if (logicalOnly && selected.equals(device)) {
                // Logical zoom is relative to the logical camera's 1x field. Convert that field
                // to physical rays before applying the member lens intrinsics.
                if (deviceChars==null) throw new IllegalArgumentException("missing_logical_field_of_view");
                Optics base=optics(deviceChars,null,max,focal(null,deviceChars));
                Box logical=crop(uncorrected?base.pre:base.active,region,ratio);
                Point lo=optics.lens.pixel(base.lens.ray(new Point(logical.x(),logical.y())));
                Point hi=optics.lens.pixel(base.lens.ray(new Point(logical.x()+logical.w(),logical.y()+logical.h())));
                field=intersect(domain,new Box(lo.x(),lo.y(),hi.x()-lo.x(),hi.y()-lo.y()));
                source="logical_zoom_mapped_to_active_physical";
            } else if (logicalOnly) {
                // The RAW/preview outputs were pinned to this physical member. Express its
                // request crop as fractions of the reported logical array, never as member pixels.
                Rect logical=deviceChars==null?null:deviceChars.get(CameraCharacteristics.SENSOR_INFO_ACTIVE_ARRAY_SIZE);
                if (logical==null) throw new IllegalArgumentException("missing_logical_crop_domain");
                Box fraction=crop(new Box(0,0,logical.width(),logical.height()),region,ratio);
                field=intersect(domain,new Box(domain.x()+fraction.x()*domain.w()/logical.width(),
                        domain.y()+fraction.y()*domain.h()/logical.height(),fraction.w()*domain.w()/logical.width(),
                        fraction.h()*domain.h()/logical.height()));
                source=outputPinned?"pinned_physical_normalized_crop":"active_physical_normalized_crop";
            } else field=intersect(domain,crop(domain,region,ratio));
            if (capture && api>=34 && !logicalOnly) {
                Rect rawRegion=r.get(CaptureResult.SCALER_RAW_CROP_REGION);
                if (rawRegion!=null && !rawRegion.isEmpty())
                    field=intersect(field,crop(optics.pre,rawRegion,1));
            }
            float[] coeff=null;
            if (api>=28) {
                coeff=logicalOnly?null:r.get(CaptureResult.LENS_DISTORTION);
                if (coeff==null) coeff=c.get(max?CameraCharacteristics.LENS_DISTORTION_MAXIMUM_RESOLUTION:CameraCharacteristics.LENS_DISTORTION);
                if (coeff!=null) {
                    if (coeff.length!=5) coeff=null;
                    else for (float v:coeff) if (!Float.isFinite(v)) { coeff=null; break; }
                }
            }
            int rotate=0;
            if (api>=31) {
                Integer v=r.get(CaptureResult.SCALER_ROTATE_AND_CROP);
                if (v!=null && v>=1 && v<=3) rotate=v*90;
            }
            double streamAspect=previewSize==null ? field.w()/field.h() : previewSize.getWidth()/(double)previewSize.getHeight();
            Box stream=field.centerCrop(rotate%180==90?1/streamAspect:streamAspect);
            Guide guide=solve(optics.lens,stream,pose);
            String status=switch(guide.crop().status()) {case 3->"pitch_limit"; case 4->"roll_limit"; default->"ready";};
            return new M10RPerspectiveFrame(id,status,timestamp,callbackTime,clock,sample,pose,optics,source,f,
                    stream,guide,previewMount,rotate,front,uncorrected,coeff);
        } catch (RuntimeException e) {
            return unavailable(id,e.getMessage()==null?"metadata_unavailable":e.getMessage(),timestamp,callbackTime);
        }
    }

    private Point pixel(int i, boolean distorted) {
        Point p=guide.working().pixel(guide.crop().corners().get(i));
        return distorted?optics.lens.distortedPixel(p,distortion):p;
    }

    public Point screen(int i) {
        Point uv=stream.normalized(pixel(i,rawPreview));
        Point turned=turn(new Point(uv.x()-0.5,0.5-uv.y()),rotateCrop);
        return previewPoint(new Point(turned.x()+0.5,0.5-turned.y()),UNIT,previewMount,front);
    }
    private static final Box UNIT=new Box(0,0,1,1);
    private static JSONArray box(Box b) throws JSONException { return new JSONArray().put(b.x()).put(b.y()).put(b.w()).put(b.h()); }
    public JSONObject json() throws JSONException {
        JSONObject j=new JSONObject().put("status",status).put("physicalId",cameraId).put("sensorTimestampNs",imageTime);
        if (guide==null) return j;
        JSONArray ideal=new JSONArray(), raw=new JSONArray(), view=new JSONArray();
        for (int i=0;i<4;i++) {
            Point a=pixel(i,false), b=pixel(i,true), v=screen(i);
            ideal.put(new JSONArray().put(a.x()).put(a.y()));
            raw.put(new JSONArray().put(b.x()).put(b.y()));
            view.put(new JSONArray().put(v.x()).put(v.y()));
        }
        return j.put("poseClock",clock).put("poseTimestampNs",sample.time()).put("nearestPoseAgeMs",sample.nearestAgeNs()/1e6)
                .put("metadataSource",source).put("calibration",calibration).put("lensFocalMm",focalMm>0?(Object)focalMm:JSONObject.NULL)
                .put("workingEquivalent35mm",guide.equivalentMm()).put("pitchCapDegrees",guide.pitchCap())
                .put("pitchDegrees",pose.pitch()).put("rollDegrees",pose.roll()).put("sensorToUprightDegrees",pose.rotation())
                .put("workingRectXYWH",box(guide.working())).put("previewSourceXYWH",box(stream))
                .put("preCorrectionActiveXYWH",box(optics.pre)).put("activeXYWH",box(optics.active))
                .put("intrinsicsFxFyCxCySkew",new JSONArray().put(optics.lens.fx()).put(optics.lens.fy())
                        .put(optics.lens.cx()).put(optics.lens.cy()).put(optics.lens.skew()))
                .put("previewMountDegrees",previewMount).put("halRotateAndCropDegrees",rotateCrop).put("front",front)
                .put("calibratedDistortion",distortion!=null).put("previewUsesDistortedPixels",rawPreview)
                .put("scale",guide.crop().heightScale()).put("idealSensorCorners",ideal)
                .put("rawSensorCorners",raw).put("normalizedViewfinderCorners",view);
    }
}
