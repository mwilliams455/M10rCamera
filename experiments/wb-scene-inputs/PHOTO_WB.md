# M10-R photographic white balance · test build 1.49

Version code 29008 updates the CONTRAST4B test app (29007). Select Photo, main camera at 1×, 12 MP and Auto WB. The live preview and exposure meter still use the existing white balance. Inspect the saved JPEG for the effect.

The app measures the same single RAW frame that it renders. It admits the stored source profile only when the physical fingerprint, delivered-stream identity, uncropped dimensions, timestamps, frame number and Auto WB mode match. Both solver starting points must agree. At least one measured colour class must carry final weight. Rebuilding the target gains through the photographic colour model must reproduce each selected gain to within one integer code. The normal capture path supplies the white for manual settings, presets, missing matches and failed convergence. The profile registry currently has one calibrated test entry.

The JPEG uses the chosen physical-camera neutral and the adapted calibration matrices, including AMaZE conditioning. For a matching DNG the saver writes the physical AsShotNeutral, illuminants, calibration, colour and forward matrices from that JPEG preparation. The sensor samples retain their original values. The DNG reader determines the final look. Its output need not reproduce the rendered JPEG.

## What passed

| Recorded RAW | Selector temperature | Selected R / G / B | Gains used by the saved-photo colour code |
|---|---:|---|---|
| Nov 29, tree and sky | 6,050 K | 897 / 256 / 368 | 898 / 256 / 368 |
| Nov 29, room and toy car | 3,511 K | 630 / 256 / 500 | 630 / 256 / 500 |

The photographic unit test uses the recorded camera matrices and independently replayed RAW selections. Both photos reached the actual JPEG matrix preparation without reading the phone's as-shot neutral. The test checked the matching DNG metadata and rejected mismatched frame numbers and timestamps. Twenty-seven focused JVM tests passed across ten test classes. These cover manual WB, source calibration, scene selection, fallback and JPEG/DNG metadata preparation. Camera capture and native DNG file writing still need a phone run.

A scan of all 143 supported profile indices found zero self-consistent solutions for either November scene when the bright October calibration sequence was omitted from the fit. The shipped profile uses all three October sequences. The APK leaves the camera in control for a cycle. The sky uses the experimental outdoor brightness extrapolation. These scenes have no simultaneous Leica M10-R reference.

## Build and package verification

Use the eight patches in README order. The shipped test APK was built with Java 17, Gradle 8.11.1, AGP 8.10.1, compile SDK 36 and build tools 35.0.0. The available build environment used Kotlin 2.3.21, AndroidX Lifecycle 2.10.0, SavedState 1.4.0 and coroutines 1.10.2. From the assembled application directory the equivalent build is

```sh
./gradlew -I /path/to/M10rCamera/experiments/wb-scene-inputs/photo-build-compat.gradle \
  -Pm10rKotlinVersion=2.3.21 -Pm10rLibraryCompileSdk=36 \
  -Pm10rDetail3D=true -Pm10rPeerPhotoWb=true :app:assembleDebug
```

The source checkpoint verified all 1,221 manifest files before the eight patches. The recovered 1.48 APK has SHA-256 `106f3d8ea16f17fd71e547057e08cd84a7f88324c42c3268b75870b08c2c2e45`. Both packages have ID `com.m10rproject.m10rcam.photon` and signing certificate SHA-256 `255cb09eaddd26a9cc680786e4985372cf24d0e54bb120fc44d48f3273ff3956`. Android signature verification, archive integrity and the packaged profile check passed. All 31 native libraries across both ABIs match 1.48 byte for byte. The distributed APK SHA-256 is `18457495184543d17294c1b1757b11088cd9803fd77aa91a1a364401c6cd9fb1`.

## Check on the phone

Take a daylight scene and a mixed-light room using the same settings, then keep each JPEG, DNG and matching capture JSON. No grey card is necessary. The field `m10rPhotoWhiteBalance.status` reads `APPLIED` for an admitted white. A value of `BASELINE` comes with a reason. The DNG field `dngWhiteBalance3O.peerSourceProfileWritten` records whether the matching profile was saved. A telephoto shot is a useful control for the unregistered stream path.
