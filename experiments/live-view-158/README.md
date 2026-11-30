# M10RCam 1.58 · Live View metering

Version `1.58-m10r-live-view-fixed-iso-test` (29017) uses the M10-R's image-sensor Live View as the exposure reference. In Photo and Motion, selecting a fixed ISO with the shutter on Auto keeps Spot, Centre-Weighted or Multi-Field metering active. The dial uses the physical camera's reported ISO range. The preview labels use the accepted exposure plan and the still request applies that shutter and ISO to a single RAW frame. The log records `liveViewExposureProgram` and `selectedFixedIso`. [Leica M10-R manual, pp. 76–77](https://leica-camera.com/sites/default/files/pm-59231-EN_M10-R.pdf#page=76)

This checkpoint includes each source change between the 1.53 calibration branch and the signed 1.58 test APK. The patches apply in version order.

| Version | Change |
| --- | --- |
| 1.54 | Use the M10-R factory warm and cool target matrices and temperature endpoints. |
| 1.55 | Use the registered calibration for the identified physical RAW stream. |
| 1.56 | Correct saved JPEG ISO and report the colour temperature used for matrix diagnostics. |
| 1.57 | Apply the target neutral scale for rendering. |
| 1.58 | Meter at a fixed ISO with Auto shutter and bind the selected ISO to the displayed plan and still request. |

## Reconstruct and build

Use Python 3.11+, Git, JDK 17, Android SDK platform 36 and build-tools 35.0.0. Start in the M10rCamera repository root. Set `UPSTREAM` to a clean checkout of `eszdman/PhotonCamera` at `4ee108e169496f429c0afa0cc33e57bb6b2ec724`, `APP` to a new directory, and `NATIVE_APK` to a delivered 1.53–1.58 test APK. Set `ANDROID_HOME` to your SDK.

```sh
M10R="$PWD"
python3 "$M10R/experiments/live-view-158/prepare.py" "$UPSTREAM" "$APP" --native-apk "$NATIVE_APK"
(
  cd "$APP" && ./gradlew -I "$M10R/experiments/wb-scene-inputs/photo-build-compat.gradle" \
    -Pm10rKotlinVersion=2.3.21 -Pm10rLibraryCompileSdk=36 \
    -Pm10rDetail3D=true -Pm10rPeerPhotoWb=true -Pm10rUnitGreenRender=true :app:assembleDebug
)
```

The assembler verifies the pinned CONTRAST4B source, applies the white-balance, DETAIL4A and source-calibration changes, then applies the five patches in this directory. It verifies all 1,249 source files against the tree used for the signed APK, and all 31 native libraries against the tested payload. For source-only checks and the exposure replay, omit `--native-apk`. [1.53 calibration checkpoint](../source-calibration/README.md) · [Native build provenance](../detail4a/build/NATIVE_LIBRARIES.md)

## Verify the exposure replay

The 17 numeric records contain the phone's starting exposure, metered correction, physical limits and recorded automatic request. The replay verifies each recorded shutter and ISO, then checks the same metered target at ISO 100, 200, 400 and 800.

```sh
REPLAY="$M10R/experiments/live-view-158/replay"
SRC="$APP/app/src/main/java/com/particlesdevs/photoncamera/m10r"
CLASSES=$(mktemp -d)
javac -d "$CLASSES" "$SRC/M10RAeOracle.java" "$SRC/M10RAe1BPolicy.java" \
  "$SRC/M10RPhoneExposure2U.java" "$REPLAY/ExposureReplay.java"
java -cp "$CLASSES" ExposureReplay "$REPLAY/inputs.csv"
```

The signed handset APK has SHA-256 `1d147fcff192942932cd7ff447c42690b1d625f02a3922a116bfed857d58498a`. A clean reconstruction passed all 744 app tests and the control library's one test, plus 17 recorded Auto ISO and 68 fixed-ISO replay comparisons. The RAW packing test used a 4096 × 3072 physical sensor plane. All 280 assets, 31 native libraries and the signing certificate matched the handset APK. Two DEX entries carried different D8 checksum strings in the clean build. Both produced identical annotated disassembly.

## First handset test

Use 1×, ISO 200, Auto shutter and 0 EV with exposure lock off. Frame a still subject with a bright and a shaded area. Take one Multi-Field and one Centre-Weighted shot from the same position. Compare requested and delivered ISO and shutter in each capture log and DNG, then compare the subject in both JPEGs. These are the first on-device checks for 1.58. Calibration of the recovered Leica Multi-Field meter's absolute brightness and focus inputs is still open.
