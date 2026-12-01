# M10-R 1.69.5 photo processing

Build 29033 speeds up the last colour operation in the single-frame photographic renderer. Each native colour library keeps a 4 MiB table of exact TONECAL1A results across workers, image bands and photographs. The input is the 24-bit RGB triplet produced after the frame’s colour matrices, saturation, tone, digital gradation and gamut mapping. Alpha passes through separately. One atomic word publishes the key remainder and the result together. On a miss or collision the worker runs the existing TONECAL1A calculation. Per-render diagnostics record shared table size, hits and misses for the active library.

## Two captures on 1.69.4

The Xiaomi 15 Ultra submitted both 1×, 4096 × 3072 photographs using its calibrated live reading. Brightening was already visible in the recording before the second shutter press.

| Measured interval or setting | First shot | Second shot |
| --- | ---: | ---: |
| Shutter action to focus ready | 0.3 ms | 111 ms |
| Shutter action to photographic request | 20 ms | 141 ms |
| Photographic request to sensor exposure | 120 ms | 130 ms |
| Shutter action to sensor exposure | 141 ms | 272 ms |
| RAW acquisition through JPEG and DNG saves | 2.263 s | 2.557 s |
| Recorded shutter animation to new thumbnail, approximate | 2.80 s | 3.25 s |
| Native colour and tone | 597 ms | 663 ms |
| AMaZE band reconstruction | 544 ms | 645 ms |
| Detail processing | 317 ms | 652 ms |
| Chroma noise reduction | Off | On |
| Delivered sensor exposure | 36.00 ms at ISO 640 | 35.00 ms at ISO 1600 |

The camera delivered both requested exposure settings. Their exposure products differ by 1.28 EV. The physical preview meter reading changed by 0.13 EV while its RAW-derived calibration offset moved from −3.99 EV on the first alignment to −2.72 EV on the settled alignment. Both shutter actions had a calibrated reading available. The branch for a shutter press before calibration still needs a handset sample.

## Verification

Five alternating pairs of fresh host processes ran the complete standard-saturation JNI colour stage against identical bands prepared from one 12.6 MP sensor RAW. Each run used the project’s AMaZE interior, OpenCV edge-aware border, capture-specific colour parameters, standard tone table and digital gradation table. Median native time was 634 ms on 1.69.4 and 439 ms on 1.69.5. The median cache hit rate went from 15.6% to 88.1%. Timings cover the native colour stage on the host. Handset processing and thumbnail timing for 1.69.5 await a device capture.

All twelve output bands and all 24 photographic counters matched across the three saturation settings and both CC1 orders. An independent cache test checked both alpha paths for all 16,777,216 RGB inputs and 400,000 contended lookups at a single table slot. All 840 Gradle tests passed, including twelve RAW and metering comparisons across four Bayer patterns.

Rebuilding the four original Android colour libraries from source with NDK r27c reproduced their previous APK bytes on arm64-v8a and armeabi-v7a. The four updated binaries retain the same exported symbols, dependencies and at least 16 KiB ELF load alignment. Package signature, APK alignment, all 280 assets and the other 29 native binaries were checked against the preceding build.

## Rebuild and handset check

```sh
python3 experiments/shutter-1695/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT" --ndk "$ANDROID_NDK_HOME"
```

The native rebuild uses Android NDK r27c on Linux. The Android build and signing setup follows the project rebuild instructions. For a handset comparison, take two 1× Auto shots in steady light. The sidecar reports the actual cache hit fraction under `nativeColour3I`, colour time under `rendererTiming3E.stages.nativeColourAndTone`, processing through both saves under `savePathTiming3E.elapsedMs`, and release timing under `m10rExposure1C.shutterLatency`.

`verify_cache.cpp` builds against the reconstructed project's C++ include directory with C++17, pthreads, `-O3 -ffp-contract=off -fno-fast-math`. `ReplayColour.java` calls the original JNI signatures in a desktop JVM. Pass a prepared input directory, saturation word and CC1 order. It reads little-endian RGB16 bands, the decoded standard `TONE.bin` (U32) and `DG.bin` (U16). Its whitespace-delimited `parameters.txt` holds width, height, inverse storage scale, nine source matrix values, three CA9 gains, and the two nine-value working/output matrices. Every process outputs per-band hashes, final counters and the native timing subtotal.

[Build verification and replay measurements](verification.json) · [1.69.4 shutter work](../shutter-1694/README.md) · [Android build setup](../live-view-162/README.md)
