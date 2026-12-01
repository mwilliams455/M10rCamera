# M10RCam 1.62 · Continuous Live View metering

**1.62-m10r-live-meter-test (29021)** adapts the M9 app's continuous meter timing to the M10-R Photo and Motion viewfinder. Version 1.60 is the merged photographic baseline. The 1.62 Xiaomi 15 Ultra handset comparison is pending.

## Touch and hardware controls

Open the camera, frame and tap the shutter once. The viewfinder simulates exposure continuously, including manual shutter. A phone or grip that delivers Android's distinct physical focus key can still lock a fresh metered exposure for recomposition. Use **Settings → General → Stabilize live exposure** to compare the new timing with the preceding permanent preview. The switch defaults to on, including for users who tried the 1.61 half-press setting. Both choices keep the normal touchscreen shutter.

## Metering and capture

The meter reads a 22 × 16 grid from the live camera texture before the display transform, focus peaking and UI overlays. It pairs each grid with the same physical frame's sensor timestamp, using its reported tone curves, colour matrix, white balance gains and post-RAW boost to recover relative sensor green. Reported shutter time and ISO then separate the phone's own exposure changes from a change in scene brightness. A grid with missing calibration or a largely clipped metering area is skipped.

Spot uses the selected spot, centre-weighted uses the app's integral mask, and multi-field uses whole-frame brightness to follow relative changes between photographic readings. The existing RAW spot, centre-weighted or multi-field calculation and highlight protection set the absolute photographic exposure.

Eligible Auto shutter frames sample at most four times per second. The latest four distinct readings have weights of 4, 2, 1 and 1. Changes smaller than about 0.1 EV are held. A change above 2 EV bypasses the four-reading average. The display moves to the accepted target over 250 ms in exposure stops. The shutter × ISO product is interpolated before dividing out the incoming preview frame's physical exposure. The existing background RAW schedule supplies the reference for this calculation.

| What is on screen | What happens on a shutter tap |
| --- | --- |
| A fresh guarded RAW exposure has settled and the delivered preview exposure is stable | The existing reuse checks can select that shutter and ISO. |
| The live meter sees a change, or the display is gliding | The provisional exposure is display-only. The camera checks a fresh RAW measurement for the shot. |
| Timing is off, or its required inputs are unavailable | The viewfinder uses the available guarded target or the camera exposure reference. The ordinary capture checks still apply. |
| Manual shutter or a physical metering lock | The preview shows the selected or locked pair directly. |

The JSON records the display status and exposure decision at the shutter tap, before autofocus or RAW processing can change them. It keeps the measured viewfinder patch under `m10rExposure1C.liveView161.frame`. For eligible frames its `meterTiming162` object reports the source, number and age of accepted readings, held fluctuations, large changes and relative EV where available. Ordinary reuse, a physical lock and a foreground recheck are recorded by the capture path. An ISP preview and a RAW-developed JPEG can differ where the source preview clipped.

The M9 project's timing, large-change recovery and removal of the early pan-and-hold experiment are documented in its build history. [M9 3.56 timing](https://github.com/mwilliams455/M9Camera_refresh/blob/1a341efe165565da6f33ab59543655740cabf886/patches/metertiming356/README.md) · [M9 3.57 fast recovery](https://github.com/mwilliams455/M9Camera_refresh/blob/1a341efe165565da6f33ab59543655740cabf886/patches/fastrecover357/README.md) · [M9 3.60 handset confirmation](https://github.com/mwilliams455/M9Camera_refresh/blob/1a341efe165565da6f33ab59543655740cabf886/patches/metercleanup360/README.md)

## Xiaomi 15 Ultra comparison

1. At 1×, leave WB and shutter on Auto and use 0 EV. With stabilization on, hold on a still midtone, pan to a bright window, pause, and pan back. A screen recording preserves the movement and time to settle.
2. Tap once during the return pan and once after settling on the same midtone. Save each JPEG and matching JSON. Repeat with **Stabilize live exposure** off, keeping framing and settings as close as possible.
3. For the settled pair, disable focus peaking and compare the centre patch using the supplied tool. The tool reports the JPEG minus preview brightness and the delivered sensor exposure minus the displayed target, both in stops. It skips a brightness comparison if the exposure changed between the centre sample and the tap. The moving shot tests exposure rechecking.

```sh
python3 experiments/live-view-161/compare_preview.py shot.json shot.jpg
```

## Reproduce the build

From the repository root, use the verified 1.60 handset APK or the original 1.59 APK. The assembler reconstructs the pinned Android source, checks the native libraries, then applies the 1.61 and 1.62 patches in order.

```sh
python3 experiments/live-view-162/prepare.py "$INPUT_APK" "$OUTPUT_PROJECT"
cd "$OUTPUT_PROJECT"
./gradlew -I build-support/verified-natives.gradle \
  -I build-support/maven-central-mirror.gradle -I build-support/photo-build-compat.gradle \
  -Pm10rKotlinVersion=2.3.21 -Pm10rLibraryCompileSdk=36 \
  -Pm10rDetail3D=true -Pm10rPeerPhotoWb=true -Pm10rUnitGreenRender=true :app:assembleDebug
```

Use the host JNI fixtures and unit-test setup documented in the earlier build instructions. The build receipt contains the APK digest, signer, asset comparison and host regression totals. [Host setup](../live-view-161/README.md) · [1.62 verification](verification.json)
