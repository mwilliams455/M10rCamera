package com.particlesdevs.photoncamera.m10r;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;

/** Forward reference for Leica's M10-R crop, using the orientation-adjusted angles in its XMP. */
public final class M10RPerspectiveGeometry {
    public record Point(double x, double y) {}
    /**
     * Firmware status codes are 1 (valid), 2 (orientation), 3 (pitch), 4 (roll),
     * 5 (focal length below 16 mm), and 6 (source aspect ratio).
     * Valid corners can describe the full frame.
     */
    public record Crop(int status, float heightScale, List<Point> corners) {
        public Crop {
            corners = Collections.unmodifiableList(new ArrayList<>(corners));
        }

        public boolean valid() {
            return status == 1;
        }
    }

    record Framing(double centerY, double height) {}

    static final List<Point> FULL_FRAME = Collections.unmodifiableList(Arrays.asList(
            new Point(0, 0), new Point(1, 0), new Point(1, 1), new Point(0, 1)));
    private static final double DIAGONAL_MM = Math.hypot(36, 24);
    private static final double RADIANS_PER_DEGREE = 3.14159265 / 180;

    private M10RPerspectiveGeometry() {}

    /**
     * Pitch and roll are relative to the upright photograph. Orientation (0, +90, -90,
     * or 180 degrees) maps the upright guide back to the stored, landscape sensor frame.
     * Source dimensions describe the unrotated 3:2 working frame. Focal length uses the
     * camera's integer 35 mm lens setting.
     */
    public static Crop solve(float pitchDegrees, float rollDegrees, int focalLength35mm,
                             int orientation, int sourceWidth, int sourceHeight) {
        if (!Float.isFinite(pitchDegrees) || !Float.isFinite(rollDegrees)) {
            throw new IllegalArgumentException("A finite exposure pose is required");
        }
        double sourceAspect = (double) sourceWidth / sourceHeight;
        if (sourceWidth <= 0 || sourceHeight <= 0 || Math.abs(sourceAspect - 1.5) >= 0.002) {
            return new Crop(6, 1, FULL_FRAME);
        }
        if (focalLength35mm < 16) return new Crop(5, 1, FULL_FRAME);
        double pitchLimit = switch (focalLength35mm) {
            case 16, 18 -> 24;
            case 21 -> 27;
            case 24 -> 29;
            case 28 -> 32;
            case 35 -> 36;
            case 50 -> 42;
            case 75, 90, 135 -> 45; // The global pitch cutoff is reached first.
            default -> 0;
        };
        if (pitchLimit > 0 && Math.abs(rollDegrees) > 15) return new Crop(4, 1, FULL_FRAME);
        if (pitchLimit > 0 && Math.abs(pitchDegrees) > 45) return new Crop(3, 1, FULL_FRAME);
        if (orientation != 0 && orientation != 90 && orientation != -90 && orientation != 180) {
            return new Crop(2, 1, FULL_FRAME);
        }
        if (pitchLimit == 0 || (Math.abs(pitchDegrees) < 0.001f && Math.abs(rollDegrees) < 0.001f)) {
            return new Crop(1, 1, FULL_FRAME);
        }

        double pitch = Math.max(-pitchLimit, Math.min(pitchLimit, pitchDegrees)) * RADIANS_PER_DEGREE;
        double roll = rollDegrees * RADIANS_PER_DEGREE;
        double cosPitch = Math.cos(pitch), sinPitch = Math.sin(pitch);
        double cosRoll = Math.cos(roll), sinRoll = Math.sin(roll);
        double aspect = Math.abs(orientation) == 90 ? 1 / sourceAspect : sourceAspect;
        double height = DIAGONAL_MM / Math.hypot(1, aspect);
        double width = height * aspect;
        double focalMm = focalLength35mm;

        Point[] level = new Point[4];
        for (int i = 0; i < level.length; i++) {
            Point source = FULL_FRAME.get(i);
            double x = (source.x - 0.5) * width;
            double y = (0.5 - source.y) * height;
            double uprightY = -sinRoll * x + cosRoll * y;
            double scale = focalMm / (cosPitch * focalMm - sinPitch * uprightY);
            level[i] = new Point((cosRoll * x + sinRoll * y) * scale,
                    (cosPitch * uprightY + sinPitch * focalMm) * scale);
        }

        double maxHeight = height / cosPitch;
        Framing crop = choose(level, aspect, focalMm * Math.tan(pitch), pitch, maxHeight);

        List<Point> sensorCorners = new ArrayList<>(4);
        for (int i = 0; i < 4; i++) {
            Point corner = FULL_FRAME.get(Math.floorMod(i + orientation / 90, 4));
            double x = (corner.x - 0.5) * crop.height * aspect;
            double y = crop.centerY + (0.5 - corner.y) * crop.height;
            double uprightY = cosPitch * y - sinPitch * focalMm;
            double scale = focalMm / (sinPitch * y + cosPitch * focalMm);
            double u = 0.5 + (cosRoll * x - sinRoll * uprightY) * scale / width;
            double v = 0.5 - (sinRoll * x + cosRoll * uprightY) * scale / height;
            Point sensor = switch (orientation) {
                case 90 -> new Point(v, 1 - u);
                case -90 -> new Point(1 - v, u);
                case 180 -> new Point(1 - u, 1 - v);
                default -> new Point(u, v);
            };
            sensorCorners.add(new Point(unit(sensor.x), unit(sensor.y)));
        }
        return new Crop(1, (float) (crop.height / maxHeight), sensorCorners);
    }

    static Framing choose(Point[] level, double aspect, double axisY, double pitch, double maxHeight) {
        Framing centered = fit(level, aspect, axisY, 0.5, maxHeight);
        if (pitch == 0) return centered;
        double edgeY = pitch > 0 ? Math.min(level[0].y, level[1].y) : Math.max(level[2].y, level[3].y);
        Framing shifted = fit(level, aspect, edgeY, pitch > 0 ? 0 : 1, maxHeight);
        return shifted.height > centered.height ? shifted : centered;
    }

    /**
     * Each image edge bounds the candidate rectangle's height. In the shifted candidate
     * one horizontal edge is fixed. Leica sizes it from the opposite two corners, then
     * clips each final sensor coordinate into [0,1].
     */
    private static Framing fit(Point[] polygon, double aspect, double anchorY,
                               double topSlope, double maxHeight) {
        double height = maxHeight;
        for (int i = 0; i < polygon.length; i++) {
            Point start = polygon[i], end = polygon[(i + 1) % polygon.length];
            double dx = end.x - start.x, dy = end.y - start.y;
            double inside = -dx * (anchorY - start.y) - dy * start.x;
            for (Point corner : FULL_FRAME) {
                double ySlope = topSlope - corner.y;
                if (ySlope == 0) continue;
                double slope = dx * ySlope - dy * (corner.x - 0.5) * aspect;
                if (slope > 0) height = Math.min(height, inside / slope);
            }
        }
        return new Framing(anchorY + (topSlope - 0.5) * height, height);
    }

    private static float unit(double coordinate) {
        return (float) Math.max(0, Math.min(1, coordinate));
    }
}
