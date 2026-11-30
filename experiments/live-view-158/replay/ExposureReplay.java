import com.particlesdevs.photoncamera.m10r.M10RAe1BPolicy;
import com.particlesdevs.photoncamera.m10r.M10RPhoneExposure2U;
import java.nio.file.Files;
import java.nio.file.Path;

/** Replay recorded Auto ISO requests and the same metered targets at four fixed ISOs. */
public class ExposureReplay {
    private static final int[] FIXED_ISOS = {100, 200, 400, 800};

    public static void main(String[] args) throws Exception {
        var rows = Files.readAllLines(Path.of(args[0]));
        int recorded = rows.size() - 1;
        if (recorded != 17) {
            throw new IllegalArgumentException("Expected 17 recorded exposures, found " + recorded);
        }
        for (String row : rows.subList(1, rows.size())) {
            String[] col = row.split(",");
            var decision = M10RAe1BPolicy.solve(
                    Long.parseLong(col[1]), Integer.parseInt(col[2]),
                    Double.parseDouble(col[4]), Double.parseDouble(col[5]),
                    Double.parseDouble(col[3]), 100, 50000);
            long minTime = Long.parseLong(col[6]);
            long maxTime = Long.parseLong(col[7]);
            int minIso = Integer.parseInt(col[8]);
            int maxIso = Integer.parseInt(col[9]);
            int autoCeiling = Integer.parseInt(col[10]);
            var auto = M10RPhoneExposure2U.allocate(decision, minTime, maxTime, minIso, autoCeiling);
            if (auto.exposureNs != Long.parseLong(col[11]) || auto.iso != Integer.parseInt(col[12])) {
                throw new AssertionError("Recorded Auto ISO or shutter mismatch in " + col[0]);
            }
            double target = Double.parseDouble(col[13]);
            for (int iso : FIXED_ISOS) {
                var fixed = M10RPhoneExposure2U.allocate(decision, minTime, maxTime, minIso, maxIso, iso);
                long expectedTime = Math.max(minTime, Math.min(maxTime, Math.round(target / iso)));
                if (fixed.iso != iso || fixed.exposureNs != expectedTime) {
                    throw new AssertionError("Fixed shutter or ISO mismatch in " + col[0] + " at ISO " + iso);
                }
            }
        }
        System.out.printf("Passed %d recorded Auto ISO and %d fixed-ISO comparisons.%n",
                recorded, recorded * FIXED_ISOS.length);
    }
}
