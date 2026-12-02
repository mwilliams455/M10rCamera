# M10-R 1.69.2 shutter and RAW processing test

Build 29030 includes the 1.69 live-view merge and the 1.69.1 changes to focus, background RAW handoff and single-frame submission. This build addresses a Xiaomi 15 Ultra 1× shot in which a second, full-resolution exposure measurement delayed the photograph.

| 1.69.1 handset measurement | Time |
| --- | ---: |
| Release to focus ready | 0.26 ms |
| Release to photographic request | 1,102 ms |
| Release to start of sensor exposure | 1,222 ms |
| Single-frame development | 2,524 ms |
| JPEG encoding, writing and EXIF | 294 ms |
| DNG encoding and writing | 590 ms |
| RAW acquired through both saves, before sidecar and release | 3,429 ms |

## Shutter

At release the app freezes the actual drawn exposure and the latest guarded allocation template. A recent, timestamp-matched draw can authorize capture when two live readings agree, both exposure ranges are below one-third stop, the field is below the clipping threshold, and its learned placement agrees with physical RAW metering within one-third stop. The template supplies the camera’s exposure allocation and ISO limits. The displayed exposure supplies the target. The controller can use this path even if the display is finishing an exposure transition and its displayed plan ID is zero.

Moving, clipped, stale and uncalibrated readings continue through the 1.69 guarded exposure decision. Manual exposure, half-press lock, flash and session changes keep their existing paths. Autofocus and camera-reader ownership still gate capture.

## Processing

The JPEG develops from the same single RAW. AMaZE replaces the interior of each central band. OpenCV now computes just the two side strips needed for those bands, with the same Bayer phase and sufficient neighbourhood for the edge-aware filter. On a 4096 × 3072 shot this sends 2,235,520 samples to OpenCV, down from 12,943,360 including tile halos. The portrait writer transposes the same ARGB values in small blocks.

On a stream up to 16,777,216 pixels with enough available memory, one DNG worker starts after AMaZE releases its scratch and the renderer finishes reading the RAW. Detail processing and JPEG encoding can proceed during that write. The DNG writer uses the original sensor buffer and the same request-bound physical colour profile. The saver joins it before releasing the RAW or reporting completion. Larger streams and memory-constrained devices save sequentially.

## Handset check

With the countdown off, take one steady 1× Auto shot and one during a pan. Read the sidecar for each photograph.

| Field | What it records |
| --- | --- |
| `m10rExposure1C.exposureDecision161` | `steady_measured_live_level` when the calibrated display supplies the exposure |
| `m10rExposure1C.shutterLatency` | Release to request, sensor exposure where the clock is comparable, and any foreground meter start |
| `m10rExposure1C.meterLevel165` | Difference between the final and displayed exposure, plus fresh-meter information when a recheck occurs |
| `savePathTiming3E.elapsedMs` | Time from the acquired RAW to both saved files, excluding the sidecar and final release |
| `savePathTiming3E.dngWrite1692` | Write mode, DNG duration and the portion completed before the saver joined the writer |
| `eaBorderOnlyBands1692` | Number of central photographic bands that used the reduced OpenCV pass |

## Rebuild and verification

```sh
python3 experiments/shutter-1692/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT"
```

The host pixel comparison runs the production Java border packing and copy methods, OpenCV 4.13 EA and the project’s AMaZE JNI. It checks every reconstructed RGB16 component across all four Bayer layouts and includes odd dimensions and partial bands. To repeat it, use a JDK, NumPy, OpenCV 4.13 for Python, the host-built AMaZE library, and a 4096 × 3072 little-endian RAW16 fixture.

```sh
python3 experiments/shutter-1692/tests/verify_tiles.py "$NEW_ANDROID_PROJECT" "$HOST_JNI_DIR" "$RAW16_FIXTURE"
```

[Build and test results](verification.json) · [Gradle setup](../live-view-162/README.md) · [1.69.1 baseline](../shutter-1691/README.md)
