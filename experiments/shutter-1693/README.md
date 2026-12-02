# M10-R 1.69.3 shutter priority

Build 29031 builds on 1.69.2 and the 1.69 live-view merge. Two Xiaomi 15 Ultra 1× captures exposed a remaining wait after the user pressed the shutter.

| Handset measurement | 1.69.1 | 1.69.2 |
| --- | ---: | ---: |
| Release to focus ready | 0.26 ms | 0.34 ms |
| Release to photographic request | 1,102 ms | 933 ms |
| Release to start of photographic exposure | 1,222 ms | 1,055 ms |
| Single-RAW development and both saves, before sidecar and final release | 3,429 ms | 2,257 ms |

These captures show different scenes. On 1.69.2 a background meter exposure started 103 ms after the press. Its AMaZE reconstruction took 519 ms. The shutter waited for this meter even though the 1.69 exposure policy ultimately selected the level shown at release, 35.35 ms at ISO 400. The DNG write overlapped other saving work for 480 ms.

## Release behind a background meter

The app judges the calibrated draw and its allocation template at shutter admission. The controller rechecks the active session, physical stream and controls before submission. When a background meter has already submitted its tagged request and the same RAW reader has space for two images, a steady ordinary photograph can queue immediately behind it. The two request owners match each image by sensor timestamp, including when images arrive before capture callbacks.

After Camera2 accepts the independently exposed photograph, outstanding analysis of that background measurement can finish early. The meter gate retains ownership until it drains the matched meter image. A single-slot reader waits for the meter image to close and can use the exposure that was current at the press within the existing 1.2-second evidence limit. Motion, clipping, an uncalibrated draw or a changed camera retain the guarded metering paths.

## Processing

The photographic RAW statistics scan reads one sampled sensor row at a time and reuses the fixed grid coordinates. RGGB and BGGR share the same green sites in both meter calculations. On the 4096 × 3072 RGGB stream this reduces the Java scan from 786,432 to 393,216 sites. GRBG and GBRG retain the union of both sample patterns. The tests compare normalized RAW16 values and the recorded metering statistics across all four patterns, including the full Java fallback.

## Handset check

Take one steady 1× Auto photo shortly after opening the camera, then check the matching capture JSON.

- `m10rExposure1C.shutterLatency.actionToRequestMs` and `actionToExposureMs` show the release delay. The latter uses the device’s sensor clock when comparable.
- `m10rExposure1C.backgroundHandoff1693` reports `queued_behind_tagged_meter` when the photo shared the reader, or `after_meter_raw_release` when it waited for a slot. `shutterLatency.steadyDecision1693` records the steady decision or the reason the allocation or display evidence failed its check.
- `savePathTiming3E.elapsedMs` measures RAW acquisition through both saves. `rawNormalization3G.javaScanAndSetupMs` and `javaSensorSitesVisited` isolate the photographic statistics scan.

## Rebuild

```sh
python3 experiments/shutter-1693/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT"
```

[Signed build and test results](verification.json) · [1.69.2 baseline](../shutter-1692/README.md) · [Gradle setup](../live-view-162/README.md)
