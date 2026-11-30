# 1.59 saturation test

Photo and Motion have independent Saturation and Contrast settings. Saturation defaults to Standard on upgrade. The shutter records the selected level when it admits a photograph. The JPEG renderer, JPEG EXIF Saturation tag and capture JSON all use that selection. The preview colour cube uses the same native adjustment. A saturation change retires the previous colour preview while preserving valid exposure measurements and plans.

| Saturation | Firmware gain word | Gain | JPEG EXIF Saturation |
| --- | ---: | ---: | ---: |
| Low | 6964 | 0.8501× | 1 |
| Standard | 8192 | 1× | 0 |
| High | 9830 | 1.2000× | 2 |

At Low and High the renderer scales RGB colour differences around the recovered luma, using weights 1224, 2403 and 469 over 4096. It applies the change after RGB gamma and before output gamut mapping. The project selected this placement by replaying camera-original files. Matched Leica Low and High captures would be needed to quantify fidelity at those settings. Standard calls the shipped 1.58 native colour path. The meter and single-frame DNG retain the 1.58 path at all three levels. [Saturation study and provenance](https://chatgpt.com/library?file_id=libfile_fde3_f-bffe2f3abda4819185fc5cdd54130de1_66d026a0889c8191bc570f724dfbe2cb&account_id=personal)

## Build

Start with the pinned PhotonCamera checkout at `4ee108e169496f429c0afa0cc33e57bb6b2ec724`, the signed 1.58 APK and Android NDK r27c. Use the same Android SDK, project signing key and Gradle setup as 1.58. The command below verifies the baseline source and all 31 original native libraries, applies the 1.59 patch, and builds the additional colour library for both ARM ABIs. Omit both optional paths for a source-only reconstruction. [1.58 build instructions](../live-view-158/README.md)

```sh
M10R="$PWD"
python3 "$M10R/experiments/saturation-159/prepare.py" "$UPSTREAM" "$APP" \
    --native-apk "$APK_158" --ndk "$ANDROID_NDK_ROOT"
(
  cd "$APP" && ./gradlew -I "$M10R/experiments/wb-scene-inputs/photo-build-compat.gradle" \
    -Pm10rKotlinVersion=2.3.21 -Pm10rLibraryCompileSdk=36 \
    -Pm10rDetail3D=true -Pm10rPeerPhotoWb=true -Pm10rUnitGreenRender=true :app:assembleDebug
)
```

## Verification

The app tests cover preview colour-cache changes, continued meter access, shutter-bound selection, legacy defaults, neutral pixels, and parity among the reference and both optimized JPEG kernels. A separate replay takes a 64 × 64 grid from each of 19 real Leica exposures. It compares the production host JNI code at every level against the original study and checks Standard against the 1.58 renderer. Input files come from Photography Blog, DPReview and DPReview TV. The comparisons measure implementation agreement with the study. Leica's Standard JPEGs supplied the independent camera reference for the earlier colour analysis. [Verification results](verification.json)

The replay uses NumPy, the original study's `capture_colorspec.py` and its compiled `native-build/kernels.so`. Prepare the five fixture directories described in the linked study and the subsequent gallery comparison. The 1.58 host JNI build supplies `libdngCreator.so`, JDK headers and the Android bitmap header stub. [Additional camera fixtures](https://chatgpt.com/library?file_id=libfile_fde3_f-b3d445a7c35c81918aad7da1a41eccfb_66d026a0889c8191bc570f724dfbe2cb&account_id=personal)

```sh
R="$M10R/experiments/saturation-159/replay"
CPP="$APP/app/src/main/cpp"
J="$APP/app/src/main/java/com/particlesdevs/photoncamera/m10r"
python3 "$R/prepare_inputs.py" --study-tools "$STUDY/tools" --study-kernel "$KERNEL" \
    --baseline-app "$APP_158/app" --assets "$M10R/checkpoints/contrast4b/contrast_assets" \
    --fixtures "$ARCHIVED" --fixtures "$FRESH" --fixtures "$COLOUR" \
    --fixtures "$DPREVIEW" --fixtures "$DPREVIEW_TV" --output "$TMP/corpus.bin"
g++ -shared -O3 -ffp-contract=off -fno-fast-math -std=c++17 -fPIC -pthread \
    -DM10R_SATURATION_TILES_ONLY -I"$JAVA_HOME/include" -I"$JAVA_HOME/include/linux" -I"$HOSTJNI" \
    "$CPP/m10rRender.cpp" "$CPP/m10rColour3H.cpp" "$CPP/m10rColour3I.cpp" \
    -o "$HOSTJNI/libm10rsaturation159.so"
javac -d "$TMP" "$R/VerifyTiles.java" "$J/M10RSaturationNative.java"
java -Djava.library.path="$HOSTJNI" -cp "$TMP" com.particlesdevs.photoncamera.m10r.VerifyTiles "$TMP/corpus.bin"
```

## First handset comparison

Open Settings → M10-R photo settings → Saturation. On 1×, use Standard contrast, fixed white balance, ISO and shutter. Photograph the same indoor scene at Low, Standard and High. Skin beside a neutral object and a colourful subject make hue shifts visible. Compare preview and saved JPEG, and retain each JPEG and its capture JSON. The first on-device comparison is pending.
