# 1.60 Auto WB guard: Leica temperature, phone tint

Version `1.60-m10r-wb-tint-guard-test` (29019) builds on 1.59 and changes only how an applied Leica Auto WB white is used.

## Why

On the Xiaomi 15 Ultra, every photo where the Leica Auto WB selector was applied had magenta neutrals: white a\* +1 to +7, and skin hue as low as about 29°. All of these photos were taken under warm indoor lamp light. In a tungsten-lit room the selector also chose a warmer temperature, giving a blue cast. Photos using the phone's own white did not show this, and neither did a white set manually on a white duvet. The visible fault is the white the camera chooses under tungsten, not the M10-R colour rendering. [Diagnosis](../../research/M10R_WB_TUNGSTEN_158.md)

## What changes

When the selector is applied, both whites are expressed as scene chromaticities through the same calibrated physical-camera model:

- the selector's white;
- the frame's phone white, Camera2 `SENSOR_NEUTRAL_COLOR_POINT`.

Each is split on the renderer's Leica locus table into a temperature (mired) and a tint (signed distance along the isotemperature line). The photograph then uses:

- the **selector's temperature**, limited to **±12 mired** of the phone white;
- the **phone white's tint**.

The result is converted back to a physical sensor neutral with the same CameraCalibration, ColorMatrix and DNG interpolation-factor model. The JPEG and the matching DNG's AsShotNeutral both use it.

When the capture result has no phone white, the selector's white is used unchanged. If the guard itself fails, the existing 1.59 error path applies: the phone's own white (`BASELINE`), with the error recorded as the reason. Fallback, manual and preset white balance are untouched. The capture JSON records the inputs and the result under `m10rPhotoWhiteBalance.tintGuard160`: both whites, temperatures and tints, whether the cap applied, and both sets of gains. Build with `-Pm10rWbTintGuard160=false` for the 1.59 behaviour.

This is an empirical guard, not recovered Leica firmware behaviour.

## Replay on recorded captures

The same DNGs were rendered through the replay renderer; only the white changes. Values are CIELAB a\* / b\* of white surfaces.

| Capture | Surface | 1.59 (Leica white) | 1.60 | Phone white |
|---|---|---|---|---|
| 1.52, 29 Nov 19:20 | Humidifier | +1.2 / −0.1 | −0.2 / +2.7 | −0.0 / +3.3 |
| | Ceiling | +2.1 / +1.4 | −0.5 / +6.7 | −0.3 / +7.4 |
| 1.58, 30 Nov 18:14, tungsten-lit room | Door panel | +2.0 / −12.9 | −1.0 / −5.7 | −0.5 / −1.9 |
| | Right door | +2.0 / −11.9 | −2.1 / −3.1 | −1.5 / +0.7 |
| | Skirting | +3.8 / −14.3 | −0.7 / −5.6 | +0.4 / −2.3 |

- **19:20, and 19:31 (no white surface to measure):** the selector's temperature was within 3 mired of the phone's, so 1.60 changes only the tint. The guarded neutral is within 0.02 stop of the phone white in B/G.
- **18:14:** the selector was 18 mired warmer than the phone white. The 12-mired cap leaves 6 mired of it, so whites stay slightly blue (b\* −3 to −6).

These figures were corrected on 1 December 2026. The first version of this table, and of the test fixture, applied the stream's source scale twice.

`M10RWbTintGuardTest` (8 JUnit tests) covers:

- uv/xy round trips and compose/decompose inversion;
- the cap;
- the tint sign against an independent CIE 1960 Duv;
- the three recorded tungsten captures as regression cases.

## Cameras

The guard has no per-sensor constants. It reads each physical camera's own Camera2 calibration, color matrices and reference illuminants, and the frame's own `SENSOR_NEUTRAL_COLOR_POINT`, so it runs on any camera where the Leica selector is applied. The 12-mired cap is a single policy value chosen from the Xiaomi 15 Ultra main-camera captures above. Every capture so far was under warm indoor light; the selector has not yet been applied in daylight on the phone.

| | Status |
|---|---|
| Devices tested with 1.60 | None yet |
| Replay data | Xiaomi 15 Ultra main camera, three DNGs under tungsten light (1.52 and 1.58) |
| Software path | Any camera on which the Leica Auto WB selector reports `APPLIED` |

## Test APK

`M10RCam_1.60_WB_GUARD_TEST.apk` was built on 1 December 2026 ([provenance](APK_PROVENANCE_1.60.json)):

- SHA-256 `9814cf92e2ba38cb003db6b334eb413c35d90ec02d3de49bdf7a4523ca1c0036`, 118,140,450 bytes.
- Package `com.m10rproject.m10rcam.photon`, version 1.60-m10r-wb-tint-guard-test (29019).
- Same PhotonCamera debug certificate as 1.48–1.52 (`255cb09e…3956`). It installs over any build signed with that certificate and keeps app data.
- 16 KiB page-aligned.
- Includes DETAIL4A and the 1.59 saturation stage.
- Not yet installed or run on a phone.
- Built before the corrections of 1 December 2026, which changed only the test fixture and one source comment (same line count). The guard code in the APK is unchanged.

## Build

Apply `wb-guard-160.patch` to the assembled 1.59 source (`experiments/saturation-159/prepare.py` on branch `m10r-saturation-159`), then build as documented for 1.59:

```sh
git apply /path/to/M10rCamera/experiments/wb-guard-160/wb-guard-160.patch
./gradlew -I /path/to/M10rCamera/experiments/detail4a/build/maven-central-mirror.gradle \
  -I /path/to/M10rCamera-m10r-saturation-159/experiments/wb-scene-inputs/photo-build-compat.gradle \
  -Pm10rKotlinVersion=2.3.21 -Pm10rLibraryCompileSdk=36 \
  -Pm10rDetail3D=true -Pm10rPeerPhotoWb=true -Pm10rUnitGreenRender=true :app:assembleDebug
```

The patch was checked against a fresh 1.59 assembly: it applies cleanly and reproduces the built source exactly. The delivered test APK compiled its native libraries from the pinned sources, as described in [the 1.52 build notes](../detail4a/build/NATIVE_LIBRARIES.md). The 1.59 saturation library was compiled with `experiments/saturation-159/build_native.sh`.

## Phone check

Shoot two Auto WB photos in Photo mode, with DNG saved: the living room with the white duvet, and the tungsten-lit room. Check that `m10rPhotoWhiteBalance.tintGuard160.applied` is true, and compare whites and skin with the earlier photos.
