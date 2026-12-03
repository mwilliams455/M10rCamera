package com.particlesdevs.photoncamera.m10r;

/** Monotonic, device-axis gravity samples used by the guide and retained briefly for capture callbacks. */
public final class M10RPoseHistory {
    public record Sample(long time, long nearestAgeNs, double x, double y, double z) {}
    private static final long MAX_AGE_NS = 120_000_000;
    private static final int SIZE = 512;
    private final long[] times = new long[SIZE];
    private final double[] xs = new double[SIZE], ys = new double[SIZE], zs = new double[SIZE];
    private int next, count;

    public synchronized void clear() { next = count = 0; }
    public synchronized void add(long time, double x, double y, double z) {
        double norm = Math.sqrt(x*x + y*y + z*z);
        if (!(norm > 0 && Double.isFinite(norm)) || time <= 0) return;
        if (count > 0 && time - times[(next - 1 + SIZE) % SIZE] < 3_000_000) return;
        times[next] = time;
        xs[next] = x/norm; ys[next] = y/norm; zs[next] = z/norm;
        next = (next + 1) % SIZE;
        count = Math.min(SIZE, count + 1);
    }
    public synchronized Sample at(long target) {
        if (target <= 0 || count == 0) return null;
        int later = -1;
        for (int k = 0; k < count; k++) {
            int i = (next - 1 - k + SIZE) % SIZE;
            long delta = target - times[i];
            if (delta >= 0) {
                if (later >= 0 && delta <= MAX_AGE_NS && times[later] - target <= MAX_AGE_NS) {
                    double t = delta / (double)(times[later] - times[i]);
                    return new Sample(target, Math.min(delta, times[later] - target),
                            xs[i] + t*(xs[later]-xs[i]), ys[i] + t*(ys[later]-ys[i]), zs[i] + t*(zs[later]-zs[i]));
                }
                if (later >= 0 && times[later] - target < delta) return near(later, target);
                return near(i, target);
            }
            later = i;
        }
        return near(later, target);
    }
    private Sample near(int i, long target) {
        long age = Math.abs(times[i] - target);
        return age <= MAX_AGE_NS ? new Sample(times[i], age, xs[i], ys[i], zs[i]) : null;
    }
}
