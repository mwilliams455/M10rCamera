# DETAIL4A: noise-aware detail for phone sensors

Build 1.52 (29011) adds a self-calibrated noise stage around the retained M10-R edge pass. It targets the most visible defect in 1.51 photographs: single-frame phone noise that the firmware sharpening, tuned for a full-frame sensor, amplifies into sandy skin and colour speckle. See the [1.51 image-quality audit](../../research/M10R_IQ_AUDIT_151_INDOOR_PORTRAIT.md).

## What it does

It runs in place of the DETAIL3D native call when both `M10R_DETAIL3D` and `M10R_DETAIL4A` are true. The core is the header-only [`m10rDetail4A.h`](detail4a.patch):

1. **Measure.** The noise in the rendered frame is estimated per brightness level as 1.4826 × the median absolute residual, sampled at stride 2. One estimate covers luma, Cb and Cr, and another covers the 5×5 edge high-pass. No phone-model tables are used, so the estimate follows the actual camera, ISO, lens and any future multi-frame merge.
2. **Reduce.** A luma guided filter (radius 2, edge threshold 0.8 σ) keeps half of the residual grain. A chroma filter (radius 6) is guided by the filtered luma and blends in from 1.5 to 3.0 codes of measured chroma noise.
3. **Sharpen.** The DETAIL3D kernel, HighEdge scale table and ISO gains are unchanged. The coring is `max(450, 1.75 × σ_highpass(level))` with the same 551-code range above it.

A frame whose measured noise stays below every gate is rendered **byte-identical to DETAIL3D**.

Empirical image processing, not recovered Leica firmware arithmetic. The sidecar records the measured noise, the gates that engaged, the coring range, timing and memory under `detail4A`. `renderLook` gains `_DETAIL4A`, and `edgeCoringAdaptive` records whether it ran.

## Results on the 1.51 indoor capture

Xiaomi 15 Ultra main camera, ISO 1000, single 10-bit frame ([numbers](results.json)):

| | DETAIL3D (1.51) | DETAIL4A (1.52) |
|---|---:|---:|
| Pixels changed by the edge pass | 2,043,373 | 602,651 |
| Coring threshold, Y14 | 450 | 450–861 by level |
| Luma / chroma noise reduction | none | applied / applied |

At 100%, DETAIL4A removed the sandy texture and blue/yellow mottling from skin while keeping eyelashes, hair strands and fabric weave. Host timing on x86 with 4 threads was 750 ms of noise reduction plus 115 ms of edge pass. Peak scratch memory was 100 MB: an RGB copy plus four 64-row band buffers.

## Verification

All checks below are host-only:

- **Edge arithmetic.** The real `m10rRender.cpp` compiled on the host, using a stub bitmap API and a minimal JNIEnv. Its original `nativeEdgePass` is byte-identical to the DETAIL3D control mode of the new header on the full 12.6 MP frame.
- **JNI entry point.** `nativeDetailPass4A` is byte-identical to the header. It rejects short and non-finite option vectors with −21 and −22.
- **Independent reference.** A numpy implementation ([detail4a_ref.py](verify/detail4a_ref.py)) agrees on 99.998% of pixels, with a largest difference of 1 code from float storage. Changed-pixel counts are identical and noise estimates agree to 5e-7.
- **Clean source.** On a low-noise stand-in (the same frame downsampled 3× and upsampled), both gates stayed closed, coring stayed at 450, and the output equals DETAIL3D byte for byte.
- **Java tests.** `M10RDetail4ATest` (6 tests) and the existing `M10RDetail3DTest` pass under JUnit 4.13.2 with org.json 20250517.
- **Not yet run.** No Android build, installation or on-device capture has been done.

The full-resolution input is the 1.51 colour path replayed from the DNG with a Malvar-He-Cutler demosaic, a stand-in for AMaZE. That stand-in is slightly noisier (2.04 M changed edge pixels against 1.73 M on the phone), so on-device numbers will differ.

Reproduce from any capture's DNG and sidecar:

```sh
python3 experiments/detail4a/verify/verify_detail4a.py \
  --app /path/to/patched/PhotonCamera \
  --assets checkpoints/contrast4b/contrast_assets \
  --dng IMG.dng --sidecar IMG_M10R_CAPTURE1B.json --jpeg IMG.jpg --out result.json
```

Requires g++ with C++17, a JDK for `jni.h`, Python 3.10+, NumPy, SciPy, Pillow and tifffile.

## Build

**Prebuilt test APK.** `M10RCam_1.52_DETAIL4A_TEST.apk` (SHA-256 `157d7034a5e4175c74f28fbaa02d845f7745d2c89c2e0183e2a23d7bbcf6314d`, 117,451,397 bytes) was built on 29 November 2026 by [build/build_apk.sh](build/build_apk.sh):

- Package `com.m10rproject.m10rcam.photon`, version 1.52-m10r-detail4a-test (29011).
- Signed with the same PhotonCamera debug certificate as 1.48–1.51 (`255cb09e…3956`), so it installs over 1.51 and keeps app data.
- 16 KiB page-aligned.
- All 31 native libraries were compiled from the pinned sources. Twelve are byte-identical to the delivered binaries; see [build/NATIVE_LIBRARIES.md](build/NATIVE_LIBRARIES.md).
- Not yet installed or run on a phone.

**From source:**

```sh
ANDROID_HOME=/path/to/sdk experiments/detail4a/build/build_apk.sh /path/to/photoncamera@4ee108e /path/to/workdir
```

The script assembles CONTRAST4B from a git checkout of the pinned PhotonCamera commit, verifying every file against the manifest. It then applies the ten [wb-scene-inputs](../wb-scene-inputs/README.md) patches and `detail4a.patch`, compiles the native libraries and runs `./gradlew -Pm10rDetail3D=true -Pm10rPeerPhotoWb=true :app:assembleDebug`. Requirements: JDK 17 or 21, SDK platform 36, build-tools 35.0.0, CMake 3.22.1, NDK 27.0.12077973 and 27.2.12479018.

**On an existing CONTRAST4B assembly**, apply the patch after the ten WB patches:

```sh
git apply /path/to/M10rCamera/experiments/detail4a/detail4a.patch
```

That layout takes native libraries from the delivered APK, so `libdngCreator` must still be rebuilt from `m10rRender.cpp` to include DETAIL4A. Add `-Pm10rDetail4A=false` for the exact DETAIL3D control.

## First phone result

Build 1.52 (29011) was run on the Xiaomi 15 Ultra main camera on 29 November 2026 at 19:20: indoor evening light, ISO 800, 1/26.5 s, High contrast. The photograph is private and not committed. Sidecar values:

- `renderLook` ends in `_DETAIL4A`. DETAIL4A executed with luma noise reduction applied.
- Chroma noise reduction was gated off: measured chroma σ ≤ 1.2 codes against the 1.5 knee. AMaZE on the phone is far cleaner in chroma than the host MHC stand-in.
- Coring 450–572. 1,026,714 edge pixels changed. A host replay of the same DNG through DETAIL3D changed 1,911,724.
- Timing: noise reduction 198 ms, edge pass 85 ms. The whole detail stage took 283 ms, against 81 ms for DETAIL3D in the 1.51 capture.
- The rebuilt `libm10rfirmwareshadow` reported `nativeSelfTestPassed: true` on the phone.
- The Leica Auto WB was applied (`m10rPhotoWhiteBalance.status = APPLIED`, 2,938 K, 537 / 256 / 601). The host replay reproduced the phone JPEG colour to a blurred mean absolute error of 1.0 / 0.4 / 1.5 codes.
- In the JPEG, a white humidifier measured a\* +1.2 / b\* −0.1 and the ceiling a\* +2.1 / b\* +1.4. Skin hue measured 67–75°. Residual luma grain in a flat wall measured 4.0 codes.

## Phone check

Shoot the same indoor scene on 1.51 and 1.52 at Standard contrast. Keep each JPEG and sidecar. Compare skin and flat fabric at 100%, and check `detail4A.statsAvailable`, `lumaNoiseReductionApplied` and `noiseReductionMs`. A bright daylight frame should show `lumaNoiseReductionApplied=false` or a small σ. Also time the full save on the phone. On-device cost is not yet measured; the host figure above is the only timing.
