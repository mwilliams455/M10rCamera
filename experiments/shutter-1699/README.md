# M10-R 1.69.9 consecutive captures

Build 29037 addresses exposure metering on the shutter path and RAW reconstruction in the save worker. On the normal viewfinder the existing **In camera**, **Saving**, and **Saved** counters follow each accepted JPEG/DNG pair. A 4096 × 3072 RAW16 stream on the tested Xiaomi 15 Ultra qualified for six slots in 1.69.8.

## Measured on the Xiaomi 15 Ultra in 1.69.8

The ten capture sidecars cover tickets 4–7 of the first group and all six tickets of the second. Nine photos requested a fresh exposure check. The median time from starting that check to submitting the photographic request was 1.44 seconds. AMaZE reconstruction in the probe alone took a median 914 ms. Five checks reached their freshness deadline and continued through the existing exposure fallback. All ten photographs completed.

Eight of ten preview textures were ahead of the physical result available at draw time. On most of these the difference was one 33 ms frame. The second burst below shows seconds from each photo's own shutter press. The two waiting columns are durations within those intervals.

| Shot | Waiting for camera | Foreground meter to request | Press to exposure | RAW waiting for renderer | Press to both saved |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0.00 | 1.35 | 1.59 | 0.00 | 4.38 |
| 2 | 1.48 | 1.43 | 3.03 | 1.11 | 6.89 |
| 3 | 2.94 | 1.46 | 4.51 | 2.09 | 9.46 |
| 4 | 4.45 | 1.47 | 6.17 | 3.06 | 12.31 |
| 5 | 6.11 | steady live reading | 6.34 | 5.73 | 14.97 |
| 6 | 6.27 | 1.47 | 7.97 | 6.76 | 18.65 |

The fifth shot got the camera 6.11 seconds after the press. It submitted the photographic request 10 ms later using a steady live reading. The sixth spent 6.27 seconds waiting for the camera, 6.76 seconds waiting for the renderer after RAW delivery, and 3.79 seconds in its own save worker. Across all ten shots the median save-worker duration was 2.75 seconds, including 2.40 seconds of rendering and 0.29 seconds of JPEG encoding, writing and EXIF. Parallel DNG encoding and writing took a median 0.83 seconds, with a median final DNG join of 0.02 ms.

## Capture and processing changes

When a preview draw used nearby metadata, the shutter can now look up the exact physical result for that texture in the camera's existing frame history. The lookup only uses results already delivered at admission. Shutter time, ISO and their product must each agree with the draw within 1/24 stop. Capture still requires the same session and controls, a settled draw for the new route, fresh stable votes, acceptable clipping and agreement with the physical RAW calibration. The original draw record retains its original timestamps. A separate `shutterPair1699` records the later match and `shutterPairing1699` records its use. The sidecars from 1.69.8 did not log the matching result's arrival, so they cannot establish how many historical checks this would have avoided.

Each required fresh RAW check now exports the 176 × 128 AMaZE samples consumed by the exposure estimator directly from native code. For the 4096 × 3072 stream, this reduces RGB16 transfer from 70.7 MiB of interior pixels to 132 KiB per meter frame. The 1.2-second freshness deadline, global AMaZE tile alignment, sampling coordinates, reset between tiles and RGB16 rounding are preserved. Both photographic and meter reconstruction skip tiles whose 16-pixel halo leaves no writable output. For photographic development, up to four workers pack independent rows for output after reconstruction finishes. A single JNI caller writes the interior into the established EA borders. The photographic staging buffer is reused and requires at most 5.95 MiB on this stream. The meter never allocates it.

## Verification

All 870 Gradle host tests passed, including exact late pairing, missing metadata, offsetting shutter and ISO changes, motion, clipping, stale votes, unsettled draws and camera replacement. Twelve normalized RAW and photographic metering results matched the earlier reference. Separate 1.69.8 and 1.69.9 host JNI libraries matched every photographic RGB16 component and every meter sample in 24 comparisons across four Bayer patterns, including a 4096 × 3072 RAW16 fixture and five synthetic dimensions with uneven tile and band boundaries. The same 24 comparisons were also run with the scalar AMaZE path used by the ARM builds.

| Offline 4096 × 3072 reconstruction | 1.69.8 median | 1.69.9 median |
| --- | ---: | ---: |
| Foreground meter | 410.5 ms | 197 ms |
| Photographic RAW | 341.5 ms | 266.5 ms |

These Linux x86-64 times cover native input preparation, reconstruction and output. Each median uses four warmed runs. Xiaomi shutter and file-save timings for 1.69.9 require a handset run. In the next six-photo sequence, compare the sixth press-to-exposure time and press-to-pair time against 7.97 s and 18.65 s. The number of foreground checks and expired checks helps interpret both.

The signed package passed v2 signature and 16 KiB alignment checks. Both ARM ABIs contain the rebuilt AMaZE library. The other 31 native libraries and all 280 assets are byte-identical to build 29036.

```sh
python3 experiments/shutter-1699/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT" --ndk "$ANDROID_NDK_HOME"
python3 experiments/shutter-1699/verify_reconstruction.py "$PREVIOUS_HOST_JNI" "$CURRENT_HOST_JNI" "$RAW16_FIXTURE" --benchmark
```

[Build and capture measurements](verification.json) · [Six-slot handset baseline](../shutter-1698/README.md)
