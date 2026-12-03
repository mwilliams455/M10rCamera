package com.particlesdevs.photoncamera.m10r;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;

/** Batch interface for the desktop comparison against the camera and its published XMP. */
final class ForwardReplay {
    public static void main(String[] args) throws IOException {
        try (var input = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8))) {
            String line;
            while ((line = input.readLine()) != null) {
                String[] fields = line.split(" ");
                var crop = M10RPerspectiveGeometry.solve(
                        Float.parseFloat(fields[0]), Float.parseFloat(fields[1]),
                        Integer.parseInt(fields[2]), Integer.parseInt(fields[3]),
                        Integer.parseInt(fields[4]), Integer.parseInt(fields[5]));
                var result = new StringBuilder().append(crop.status()).append(' ')
                        .append(crop.valid() ? 1 : 0).append(' ').append((double) crop.heightScale());
                for (var point : crop.corners()) {
                    result.append(' ').append(point.x()).append(' ').append(point.y());
                }
                System.out.println(result);
            }
        }
    }
}
