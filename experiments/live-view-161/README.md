# M10RCam 1.61 · Live View exposure

Android test build **1.61-m10r-live-view-test (29020)** for Photo and Motion. Version 1.60 (29019) is the merged baseline. Version 1.61 awaits testing on the Xiaomi 15 Ultra. [Verification record](verification.json)

## Shooting

Open **Settings → General → Exposure simulation**. **Permanent** is the app default and shows the intended exposure continuously as metering becomes available. **Release button half pressed** uses a framing exposure at rest. Press and hold the on-screen shutter to see the simulated exposure and the enabled histogram. Release to take the picture or drag off the button to cancel. A two-stage hardware shutter can provide Android focus and camera key events. The volume shutter retains its existing single-click behavior.

With Auto shutter, hold until **AE-L** appears before recomposing. The app locks a fresh exposure decision, including the allocated ISO. A touch hold qualifies after 180 ms. A hardware focus press qualifies immediately. If a fresh RAW-backed measurement is unavailable, the label waits for one. A quick tap uses the ordinary fresh-plan or shutter recheck path. Manual shutter uses the requested shutter time and the still program's ISO.

The M10-R manual describes the two preview settings, the first-pressure metering memory lock in aperture priority and the histogram following the preview setting. It also describes differences between monitor brightness and the recorded photo under some lighting conditions. [Leica M10-R manual, pp. 77, 81 and 91](https://leica-camera.com/sites/default/files/pm-59231-EN_M10-R.pdf#page=81)

## How exposure is calculated

| Situation | Live View | Shutter decision |
| --- | --- | --- |
| Auto shutter, Auto or fixed ISO | Scale the delivered preview to the guarded metered shutter × ISO. Apply the scale in linear light before the film curve. | Spot, centre-weighted or multi-field metering and the existing highlight guard determine capture. A recent, stable displayed decision can be reused. An ordinary shutter press with insufficient evidence measures again. |
| Half-press at rest | Compensate the preview's reported EV for framing. With manual shutter use the unmodified live meter grid to keep the scene visible. | Background RAW metering continues independently. Screen gain and histogram bins never enter the calculation. |
| Explicit AE lock | Keep showing the locked shutter × ISO while the phone's repeating exposure adapts to the new framing. | Preserve the original guarded pair through recomposition. Sensor, session or exposure-control changes retire the lock. Releasing without taking a picture clears it. |
| Manual shutter | Apply the ratio of the intended still shutter × ISO to the delivered preview shutter × ISO. This accounts for the repeating stream's 1/5 s cap. | The manual still allocator supplies the target and freezes its pair at shutter admission. Manual preview metadata has display authority only. |

The scale uses the **delivered** preview exposure, so a stop of compensation in the input is counted once. The normal reuse path retains its 1.2-second RAW age limit, 250 ms display/reference checks and 1/6-stop stability criterion. A deliberate hold locks a measurement that met the admission constraints. The photographer may then keep it through a lighting change. This is recorded separately from ordinary reuse.

The live histogram samples the sharp exposure transform before focus peaking and UI overlays. The independent meter continues sampling its original input. A second display-only path can use the 1.60 photographic Auto WB calculation on a recent background metering RAW with a proven physical stream identity. It reuses the existing RAW acquisition. Time, stream, controls, reported white point and exposure bound reuse. Manual WB and gaps use the current frame's Camera2 colour information. The saved JPEG and DNG keep their own photographic frame. The live camera stream has already passed through the phone ISP, so clipped highlights and deep shadows can still differ from the saved RAW rendering.

## First handset check

1. On 1×, keep a matte, evenly lit surface near the centre. Use Auto WB and turn focus peaking off. Under **Permanent**, take a shot at 0 EV and one at +1 EV, allowing the preview to settle each time.
2. Select **Release button half pressed** and Spot. Hold on a darker subject until **AE-L** appears, pan to something brighter and release. Repeat with a quick tap on the brighter subject. The held shot should keep the indicated pair. The quick tap should expose for the new scene.
3. Fix ISO, compare a manual 1/5 s and 1 s exposure in dim, steady light and compare the preview with each saved JPEG. Keep the centre patch away from black and clipping. Repeat on another physical lens before treating results as cross-device evidence.

Each photo's capture JSON includes the most recent sampled centre patch at shutter admission, when available. It includes age, sensor and texture timestamps, scaling, colour source, plan ID, focus peaking and the simulated or framing state. The source is the sharp GL window framebuffer, before panel overlays. The sample interval is 120 ms and samples older than 300 ms are identified as expired. Screen auto-brightness is outside the measurement.

With Python 3.11+ and Pillow, place the original JPEG beside its JSON and use the following command.

```sh
python3 experiments/live-view-161/compare_preview.py IMG_…_M10R_CAPTURE1B.json
```

A positive `jpegMinusPreviewStops` means the saved centre patch is brighter. Use still, matched framing for this comparison. The tool reports unavailable or unsuitable samples explicitly. The 11 outdoor 1.60 shots all received the requested shutter and ISO, with seven reusing a displayed plan. Those shots predate framebuffer sampling.

## Reproduce the Android build

From the repository root, use the verified 1.60 handset APK or the original 1.59 test APK, JDK 17, Gradle 8.11.1, Android SDK 36 and build tools 35.0.0. Set `INPUT_APK` and a new `OUTPUT_PROJECT` directory.

```sh
python3 experiments/live-view-161/prepare.py "$INPUT_APK" "$OUTPUT_PROJECT"
cd "$OUTPUT_PROJECT"
./gradlew -I build-support/verified-natives.gradle \
  -I build-support/maven-central-mirror.gradle -I build-support/photo-build-compat.gradle \
  -Pm10rKotlinVersion=2.3.21 -Pm10rLibraryCompileSdk=36 \
  -Pm10rDetail3D=true -Pm10rPeerPhotoWb=true -Pm10rUnitGreenRender=true :app:assembleDebug
```

The assembler verifies the baseline source and native libraries, applies the existing guard-aware 1.60 integration tests, then applies the 1.61 source and regression tests. All 33 packaged native libraries match 1.60. For JVM tests, build the Linux host JNI libraries using the 1.60 handset kit's `host_tests.py`, provide the RAW fixture through `M10R_RAW16_FIXTURE` and pass `build-support/test-agent.gradle` and `build-support/shadow-tests.gradle` as additional Gradle init scripts. The signed test build's APK SHA-256 is `25d82c883462619aaabb257538fe05d0fb779500e3d0882777dad3adc40db32b`.
