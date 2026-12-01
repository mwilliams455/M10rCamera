# M10-R 1.69.6 repeat shutter release

Build 29034 addresses a foreground RAW meter request on the second of two photographs. The 1.69.5 Xiaomi 15 Ultra screen recording showed the new thumbnail about 3.05 s after the first touch and 4.90 s after the second. The second press matches the supplied sidecar by its 18.9 ms, ISO 1726 physical preview and 1.76× exposure simulation. The first capture has video timings only.

## What 1.69.5 measured

| Interval or setting | Second photograph |
| --- | ---: |
| Shutter action to focus ready | 0.4 ms |
| Shutter action to foreground RAW meter | 481 ms |
| Foreground meter request and analysis | 1,140 ms |
| AMaZE reconstruction within that meter | 755 ms |
| Shutter action to photographic request | 1,721 ms |
| Photographic request to actual sensor exposure | 110 ms |
| Shutter action to actual sensor exposure | 1,831 ms |
| Photographic RAW through both JPEG and DNG saves | 2,655 ms |
| Delivered exposure | 35.97 ms at ISO 1600 |

The frozen viewfinder paired its physical metadata to the exact displayed frame 26 ms before admission. It recorded calibration plan 1, two agreeing readings, a stable phone exposure and 1.4% peak clipping across the vote window. The shutter reported `allocation_unavailable_at_press`. In 1.69.5 that diagnostic combines several rejection reasons. The controller replay reproduces it by aging the allocation past its 2.5 s display hold while keeping that calibrated live view. The subsequent fresh RAW decision was 0.82 EV below the displayed exposure. The existing steady-view policy ultimately chose the displayed exposure for the photograph.

The 1.69.5 shared tone cache was active. It hit on 84.1% of this shot’s pixels. Photographic colour and tone took 596 ms, AMaZE band reconstruction 738 ms, and detail processing with chroma noise reduction 671 ms.

## Capture change

An expired allocation can identify the RAW calibration for the captured view. To release on that view, 1.69.6 requires a matching physical session, stream and controls, the exact aligned and placed plan, a settled draw with exact sensor timestamps, and continuous, recent readings below the project's movement and clipping thresholds. The shutter freezes aperture and equivalent focal length alongside the paired frame’s exposure time and ISO. It uses those current values, the displayed exposure product and the existing M10-R A-mode allocator to choose the still request. Physical limits and fixed ISO apply. Previous RAW sensitivity supplies no gain allowance to a new live allocation.

When either the calibration or the physical frame cannot support the decision, the foreground meter remains available. The controller keeps the existing reader-ownership rules for an overlapping background RAW. A successful sidecar records `steady_measured_live_level`, `allocationReference1696 = paired_live_frame`, the paired reference ISO and time, the allocated still exposure and the meter handoff.

## Verification

With the same repeat-shot inputs, the previous controller started a foreground RAW meter. The new controller prepared the requested 35,966,549 ns at ISO 1600 in both an idle-reader case and a case with a tagged background RAW outstanding. Further cases cover missing lens metadata, frame continuity, clipping, fixed ISO and physical analog limits. All 845 host tests passed. Twelve normalized RAW and photographic metering comparisons matched their reference output across four Bayer layouts. All 33 native libraries and 280 assets match the signed 1.69.5 APK. The package, signature and 16 KiB APK alignment were verified.

The handset check is a pair of 1× Auto captures in steady light, with the second press as soon as the first thumbnail appears and the shutter accepts it. Compare the `shutterLatency` fields, `allocationReference1696` and `savePathTiming3E.elapsedMs` from both sidecars. Actual 1.69.6 device timing is pending.

```sh
python3 experiments/shutter-1696/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT" --ndk "$ANDROID_NDK_HOME"
```

[Verification and measurements](verification.json) · [1.69.5 colour processing](../shutter-1695/README.md) · [Android build setup](../live-view-162/README.md)
