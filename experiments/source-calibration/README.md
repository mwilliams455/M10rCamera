# M10-R mobile source calibration, build 1.53

In 1.52, Auto WB could find the profile for the delivered phone RAW stream, decline to select a scene white, and discard the profile along with that decision. This changed what `srcToTargetCamera` predicted for the M10-R sensor. Build 1.53 selects the source calibration independently while keeping the captured frame's physical sensor white when the Leica solver declines.

## What changes in Photo mode

When both the request and delivered frame report Auto WB, the app first tries the existing Leica selector. If it declines, a registered stream profile can still calibrate both source CameraCalibration matrices used by the phone-to-M10-R calculation. The physical sensor fingerprint, delivered stream identity, full-frame geometry and frame timestamps must match. The sibling DNG stores those adjusted matrices and the captured AsShotNeutral alongside the physical RAW samples. A successful Leica selection retains its existing path. Each other supported RAW camera uses its own calibration metadata. The only measured profile currently registered belongs to the Xiaomi 15 Ultra main 4096 × 3072 stream.

In the affected case, the capture JSON records `m10rPhotoWhiteBalance.status = BASELINE`, the solver's original reason, `authority = VENDOR_CAPTURE_RESULT`, `sourceCalibrationApplied = true` and the matched profile ID. The sensor white remains available under `sourceSensorNeutral`. An Android regression exercises the actual 1.52 portrait metadata through JPEG preparation and checks the sibling DNG profile, including the frame match.

## What the replay measured

| Same 1.52 Standard portrait | Original | With the source profile |
| --- | ---: | ---: |
| Predicted M10-R cheek R/G before white balance | 0.534 | 0.727 |
| Predicted M10-R cheek B/G before white balance | 0.280 | 0.321 |
| Target white-balance gains, R/G/B (green = 256) | 690 / 256 / 736 | 492 / 256 / 608 |
| Mean rendered cheek, 8-bit R/G/B | 121.22 / 86.17 / 51.43 | 121.30 / 86.35 / 51.67 |

The cheek measurements cover 18,450 pixels. Source calibration corrects a measurable inconsistency between the phone's physical cameras. On ten lens-switch pairs in three scenes, fitting the main stream on the other scenes reduced median cross-camera disagreement in predicted red/green and blue/green ratios from 0.669 to 0.196 stop. After normalising each prediction by its own white, disagreement went from 0.124 to 0.130 stop. This distinction matters for interpreting the almost identical rendered skin values. The photo has no simultaneous M10-R RAW measurement. [Measurements, replay commands and definitions](../detail4a/replay/SOURCE_TO_TARGET.md)

## Build and validation

Apply this patch on top of an assembled 1.52 DETAIL4A PhotonCamera project. The build target uses the same Android application ID and test signer as the earlier project APK. [Base project assembly](../detail4a/README.md)

```sh
git apply /path/to/M10rCamera/experiments/source-calibration/source-calibration.patch
./gradlew -Pm10rDetail3D=true -Pm10rPeerPhotoWb=true :app:assembleDebug
```

The packaged APK uses the project's verified 1.51 binaries for 29 of 31 native library entries and rebuilds the 1.52 DETAIL4A renderer for both ARM ABIs. All 280 assets match the delivered 1.51 package byte for byte. Both packaged renderers export the DETAIL4A JNI entry point. Android signature verification and 16 KiB ZIP alignment passed. [Native assembly variant](../detail4a/build/NATIVE_LIBRARIES.md)

APK version code 29012. SHA-256 `8788113502631cc65ee01dadc1d3fa07a1d60e013ead6be6baf27d5d060b8389`.

All 726 Android JVM tests passed with host JNI libraries and the original captured RAW plane supplied to the optional RAW packing test. The test JVM allows Android stub camera keys to change between fixtures. The previous still-mode saver test called an obsolete overload on 1.52. It now verifies that the actual DNG writer receives the same profile produced during JPEG preparation, including after a mode switch.

The offline transform probe reproduces both versions of the portrait calculation and accepted all 55 archived capture JSONs. Device validation of 1.53 is pending. One ordinary Auto WB Photo capture on the registered 1× stream can verify the saved profile and captured white. For a direct test of the remaining colour prediction, use the same stationary surfaces in unchanged light on a supported phone and a real M10-R. Keep original DNGs and camera JPEGs plus the phone capture JSON. Use corresponding midtone regions in the existing paired scorer, then repeat in a second scene before adopting a colour correction. A grey card is optional.
