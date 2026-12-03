package com.particlesdevs.photoncamera.m10r;

import java.util.ArrayList;
import java.util.List;
import static com.particlesdevs.photoncamera.m10r.M10RPerspectiveGeometry.*;

/** Rectilinear phone camera. All pixel coordinates use the same physical sensor array. */
public final class M10RPhonePerspective {
    private M10RPhonePerspective() {}
    private static final int[] FOCALS = {16, 18, 21, 24, 28, 35, 50, 75};
    private static final int[] CAPS = {24, 24, 27, 29, 32, 36, 42, 45};
    private static final double DEG = 3.14159265 / 180;

    public record Box(double x, double y, double w, double h) {
        public Box {
            if (!(w > 0 && h > 0 && Double.isFinite(x + y + w + h)))
                throw new IllegalArgumentException("Invalid physical camera crop");
        }
        public Box centerCrop(double aspect) {
            double width = Math.min(w, h * aspect), height = Math.min(h, w / aspect);
            return new Box(x + (w - width) / 2, y + (h - height) / 2, width, height);
        }
        public Point pixel(Point uv) { return new Point(x + uv.x() * w, y + uv.y() * h); }
        public Point normalized(Point p) { return new Point((p.x() - x) / w, (p.y() - y) / h); }
    }

    public record Lens(double fx, double fy, double cx, double cy, double skew) {
        public Lens {
            if (!(fx > 0 && fy > 0 && Double.isFinite(fx + fy + cx + cy + skew)))
                throw new IllegalArgumentException("Invalid lens calibration");
        }
        /** Camera ray with X right, Y up and Z one. Camera2 skew is defined with Y down. */
        public Point ray(Point p) {
            double down = (p.y() - cy) / fy;
            return new Point((p.x() - cx - skew * down) / fx, -down);
        }
        public Point pixel(Point ray) {
            return new Point(cx + fx * ray.x() - skew * ray.y(), cy - fy * ray.y());
        }
        public Point distortedPixel(Point p, float[] k) {
            if (k == null) return p;
            Point ray = ray(p);
            double x = ray.x(), y = -ray.y(), r2 = x*x + y*y;
            double radial = 1 + r2 * (k[0] + r2 * (k[1] + r2 * k[2]));
            double dx = x*radial + 2*k[3]*x*y + k[4]*(r2 + 2*x*x);
            double dy = y*radial + 2*k[4]*x*y + k[3]*(r2 + 2*y*y);
            return pixel(new Point(dx, -dy));
        }
    }

    public record Guide(Box working, double equivalentMm, double pitchCap, Crop crop) {}
    public record Pose(double pitch, double roll, int rotation) {}

    /** Rotate a vector clockwise from stored sensor axes into the upright image axes (Y up). */
    static Point turn(Point p, int degrees) {
        return switch (Math.floorMod(degrees, 360)) {
            case 0 -> p;
            case 90 -> new Point(p.y(), -p.x());
            case 180 -> new Point(-p.x(), -p.y());
            case 270 -> new Point(-p.y(), p.x());
            default -> throw new IllegalArgumentException("Sensor quarter-turn required");
        };
    }

    public static Pose pose(double gx, double gy, double gz, int mountDegrees, boolean front) {
        Point up = turn(new Point(front ? -gx : gx, gy), -mountDegrees);
        int rotation = Math.abs(up.x()) > Math.abs(up.y()) ? (up.x() < 0 ? 90 : 270)
                : (up.y() < 0 ? 180 : 0);
        Point upright = turn(up, rotation);
        return new Pose(Math.toDegrees(Math.atan2(front ? gz : -gz, Math.hypot(gx, gy))),
                Math.toDegrees(Math.atan2(-upright.x(), upright.y())), rotation);
    }

    /** Continuous extension of the measured Leica caps. The actual ray angles always use the lens calibration. */
    static double limit(double mm) {
        if (mm < FOCALS[0]) return Math.atan((mm / FOCALS[0]) * Math.tan(CAPS[0] * DEG)) / DEG;
        for (int i = 1; i < FOCALS.length; i++) {
            if (mm <= FOCALS[i]) {
                double t = (mm - FOCALS[i-1]) / (FOCALS[i] - FOCALS[i-1]);
                return CAPS[i-1] + t * (CAPS[i] - CAPS[i-1]);
            }
        }
        return 45;
    }

    private static Point leveled(Point ray, double cr, double sr, double cp, double sp) {
        double y = -sr * ray.x() + cr * ray.y();
        double z = cp - sp * y;
        // Relative to the levelled optical axis. This avoids subtracting two large projected
        // coordinates on tele lenses and is algebraically identical to the Leica projection.
        return new Point((cr * ray.x() + sr * ray.y()) / z, y / (cp * z));
    }

    public static Guide solve(Lens lens, Box source, Pose pose) {
        Box work = source.centerCrop(source.w >= source.h ? 1.5 : 1 / 1.5);
        double rayWidth = work.w / lens.fx, rayHeight = work.h / lens.fy;
        double mm = Math.hypot(36, 24) / Math.hypot(rayWidth, rayHeight);
        double cap = limit(mm);
        if (!(Double.isFinite(pose.pitch) && Double.isFinite(pose.roll)))
            throw new IllegalArgumentException("A finite pose is required");
        int status = Math.abs(pose.roll) > 15 ? 4 : Math.abs(pose.pitch) > 45 ? 3 : 1;
        if (status != 1 || Math.max(Math.abs(pose.pitch), Math.abs(pose.roll)) < 0.001)
            return new Guide(work, mm, cap, new Crop(status, 1, FULL_FRAME));

        boolean portrait = Math.floorMod(pose.rotation, 180) == 90;
        double h = portrait ? rayWidth : rayHeight;
        double aspect = portrait ? rayHeight / rayWidth : rayWidth / rayHeight;
        double roll = pose.roll * DEG, cr = Math.cos(roll), sr = Math.sin(roll);
        Point[] rays = new Point[4];
        double tilt = Math.copySign(Math.min(Math.abs(pose.pitch), cap), pose.pitch) * DEG;
        double furthest = 0;
        for (int i=0; i<4; i++) {
            Point p = FULL_FRAME.get(Math.floorMod(i - pose.rotation / 90, 4));
            rays[i] = turn(lens.ray(work.pixel(p)), pose.rotation);
            double y = -sr * rays[i].x() + cr * rays[i].y();
            furthest = Math.max(furthest, Math.signum(tilt) * y);
        }
        // Keep every corner in front of the levelled projection for extreme off-axis crops.
        if (furthest > 0) tilt = Math.copySign(Math.min(Math.abs(tilt), Math.atan(0.995 / furthest)), tilt);
        double cp = Math.cos(tilt), sp = Math.sin(tilt);
        Point middle = turn(lens.ray(work.pixel(new Point(0.5, 0.5))), pose.rotation);
        Point center = leveled(middle, cr, sr, cp, sp);
        Point[] level = new Point[4];
        for (int i=0; i<4; i++) {
            Point p = leveled(rays[i], cr, sr, cp, sp);
            level[i] = new Point(p.x() - center.x(), p.y() - center.y());
        }
        double maxHeight = h / cp;
        Framing crop = choose(level, aspect, 0, tilt, maxHeight);
        List<Point> corners = new ArrayList<>(4);
        for (int i=0; i<4; i++) {
            Point uv = FULL_FRAME.get(Math.floorMod(i + pose.rotation / 90, 4));
            double x = center.x() + (uv.x() - 0.5) * crop.height() * aspect;
            double y = center.y() + crop.centerY() + (0.5 - uv.y()) * crop.height();
            double z = 1 / cp + sp * y;
            Point rawRay = turn(new Point((cr*x - sr*cp*y) / z, (sr*x + cr*cp*y) / z), -pose.rotation);
            Point p = work.normalized(lens.pixel(rawRay));
            corners.add(new Point(Math.max(0, Math.min(1, p.x())), Math.max(0, Math.min(1, p.y()))));
        }
        return new Guide(work, mm, cap, new Crop(1, (float)(crop.height() / maxHeight), corners));
    }

    /** Inverse of main_vs/main_fs sampling inside the preview's sharp rectangle, including the front mirror. */
    public static Point previewPoint(Point sensor, Box stream, int previewMount, boolean mirrored) {
        Point uv = stream.normalized(sensor);
        Point view = turn(new Point(uv.x() - 0.5, (mirrored ? uv.y() : 1 - uv.y()) - 0.5), 180 - previewMount);
        return new Point(view.x() + 0.5, 0.5 - view.y());
    }
}
