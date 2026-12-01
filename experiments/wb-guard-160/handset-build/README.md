# M10RCam 1.60 handset build

Version code **29019**. The 116,911,650-byte signed rebuild has SHA-256 `57c0223e4b9b4570c9ad4856a442c3d389b075143adb66ffb59393486346ff19`. It uses the committed 1.60 white-balance patch, the 1.59 Android assets and native libraries, and the same project test certificate. The earlier independently compiled 1.60 APK has its own [build record](../APK_PROVENANCE_1.60.json).

Two tungsten and eleven outdoor captures on the Xiaomi 15 Ultra 1× main camera were reviewed after this rebuild. The verification JSON describes the build-time checks. The white-balance checks used the saved JPEG, the DNG, and frame-matched capture diagnostics. Other camera streams require their own calibration and device validation.

From the repository root, assemble a fresh Android project with Python 3.11 or later. The input APK supplies the verified assets and native libraries.

```sh
python3 experiments/wb-guard-160/handset-build/prepare.py "$INPUT_APK" "$OUTPUT_PROJECT"
```

The preparation script also accepts `--local-project` and `--local-upstream` for existing Git checkouts. Use JDK 17, Gradle 8.11.1, SDK platform 36 and Android build tools 35.0.0. Set `CHECKPOINT` to this repository's absolute path and run the following in the assembled project.

```sh
./gradlew -I "$CHECKPOINT/experiments/wb-guard-160/handset-build/verified-natives.gradle" \
  -I "$CHECKPOINT/experiments/detail4a/build/maven-central-mirror.gradle" \
  -I "$CHECKPOINT/experiments/wb-scene-inputs/photo-build-compat.gradle" \
  -Pm10rKotlinVersion=2.3.21 -Pm10rLibraryCompileSdk=36 \
  -Pm10rDetail3D=true -Pm10rPeerPhotoWb=true -Pm10rUnitGreenRender=true :app:assembleDebug
```
