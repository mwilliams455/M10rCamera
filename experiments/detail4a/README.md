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

Assemble the CONTRAST4B application, apply the ten patches in [wb-scene-inputs](../wb-scene-inputs/README.md), then apply this one:

```sh
git apply --check /path/to/M10rCamera/experiments/detail4a/detail4a.patch
git apply /path/to/M10rCamera/experiments/detail4a/detail4a.patch
./gradlew -Pm10rDetail3D=true -Pm10rPeerPhotoWb=true :app:assembleDebug
```

The patch changes native code, so libdngCreator must be rebuilt from `m10rRender.cpp`. Native libraries recovered from the 1.51 APK do not contain DETAIL4A. Add `-Pm10rDetail4A=false` for the exact DETAIL3D control.

## Phone check

Shoot the same indoor scene on 1.51 and 1.52 at Standard contrast. Keep each JPEG and sidecar. Compare skin and flat fabric at 100%, and check `detail4A.statsAvailable`, `lumaNoiseReductionApplied` and `noiseReductionMs`. A bright daylight frame should show `lumaNoiseReductionApplied=false` or a small σ. Also time the full save on the phone. On-device cost is not yet measured; the host figure above is the only timing.
