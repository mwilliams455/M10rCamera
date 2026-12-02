# M10RCam 1.70.1 JPEG sharpness and monochrome

Built from standalone main 1.69.13 at `c4230e7`. In **Settings → M10-R photo settings**, tap **JPEG sharpness** to open a single-choice dialog with Low, Standard and High. The row shows the saved setting. In the dialog, tapping a level applies it immediately and Cancel keeps the previous selection. The picker uses the same preference key and values as 1.70, so upgrades keep the saved choice. Monochrome switches the live image and the saved JPEG to black and white. Colour and Standard sharpness are the defaults.

Each Photo or Motion shutter press freezes both choices and the saved colour saturation. Monochrome disables the saturation control and bypasses its colour adjustment. Turning monochrome off restores the saved colour saturation. Contrast remains available in both modes. JPEG EXIF records Soft, Normal or Hard sharpness. The capture sidecar records the selection in `jpegSettings`.

## Image formation

| Setting | What the port does |
| --- | --- |
| Low sharpness | Skips the high-frequency edge pass while retaining the same noise reduction. |
| Standard sharpness | Calls the shipping 1.69.13 detail path. |
| High sharpness | Uses the existing edge kernel with the High record selected by delivered sensor ISO. The active gain words are 256 at ISO ≤160, 205 at ISO 161–640 and 128 above ISO 640. Standard uses 160, 128 and 80 in those bands. |
| Monochrome | After colour development, tone and spatial detail, converts each output pixel to one luminance value using the port’s Q12 weights of 1224, 2403 and 469 for red, green and blue. The viewfinder applies the same weights after its colour transform and before focus peaking. |

Sharpness is applied at saved-image resolution. The separate metering draw samples the physical colour preview. Camera2 exposure, white balance and the colour CFA DNG path keep their 1.69.13 behaviour.

The camera manual documents the controls and how monochrome affects saturation. The firmware survey records the sharpness enables and ISO-specific words. The port retains its existing interpretation of the gain word and noise-adaptive coring. Further High record fields and the camera’s precise internal monochrome transfer have not been validated against matched physical-camera JPEGs. [Leica M10-R manual, pp. 62–63](https://leica-camera.com/sites/default/files/pm-59231-EN_M10-R.pdf#page=63) · [High-frequency selector survey](https://github.com/mwilliams455/M10rCamera/actions/runs/34259027248) · [High and low frequency record differences](https://github.com/mwilliams455/M10rCamera/actions/runs/34253596393)

## Verification

The native regression runs the same noisy, coloured edge chart at ISO 160, 400 and 1000. It compares against the actual 1.69.13 JNI entry point, checks Low and High responses, and verifies monochrome pixel values, alpha and padded rows. A software GLES 3 draw also checked the live colour image, provisional preview and blurred backdrop through a monochrome toggle. The APK was signed with the same test certificate as 1.69.13. Handset validation is pending. [Verification results](verification.json)

To reproduce the APK source, use the same input APK, SDK and Gradle setup as 1.69.13. The preparation step builds the additional two JNI entry points for each supported ABI. [Baseline build instructions](../shutter-16913/README.md)

```sh
python3 experiments/jpeg-controls-170/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT" --ndk "$ANDROID_NDK_HOME"
```

To reproduce the pixel checks from the repository root, set `MAIN_CPP` and `JPEG_CPP` to the `app/src/main/cpp` directories of reconstructed 1.69.13 and 1.70.1 trees respectively. Use a Linux JDK with JNI headers.

```bash
out=$(mktemp -d)
flags=(-std=c++17 -O3 -ffp-contract=off -fno-fast-math -pthread
       -Iexperiments/detail4a/verify/stub -I"$JAVA_HOME/include" -I"$JAVA_HOME/include/linux")
g++ "${flags[@]}" -shared -fPIC "$MAIN_CPP/m10rRender.cpp" -o "$out/main-detail.so"
g++ "${flags[@]}" experiments/jpeg-controls-170/verify_native.cpp "$JPEG_CPP/m10rRender.cpp" -ldl -o "$out/verify"
"$out/verify" "$out/main-detail.so"
```
