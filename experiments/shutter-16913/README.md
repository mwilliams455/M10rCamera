# M10-R 1.69.13 (29041) · live metering at shutter release

This Android test build follows 1.69.12. It adapts the M10-R exposure policy to physical phone preview frames. Single-frame photographic RAW, JPEG development and DNG storage continue to use the existing pipeline.

## What happens at a press

| View at the press | How the display and ordinary Auto shutter choose exposure |
| --- | --- |
| Opening or awaiting a confirmed RAW | Use the current physical shutter time × ISO, the selected live metering mode’s correction and user compensation. Before the first usable grid, the physical reference supplies the starting exposure. |
| Confirmed and steady | Use the current displayed exposure, including its quiet-scene smoothing. Confirmation requires independent physical preview readings bracketing the RAW sensor timestamp, with stable exposure and scene readings. |
| Confirmed and panning | A change of at least ⅓ EV in the normalized scene reading over 750 ms takes the full newest reading on that draw. Both the 4:2:1:1 filter and the 250 ms display glide yield. The small sensor-oriented grid is sampled at 125 ms intervals on quiet views and approximately 83 ms during movement or clipping, subject to a new frame and matching metadata. |
| At least 4% of the selected field clips | Use the corrected physical exposure. Suppress positive automatic lift and preserve explicit user EV. A recent, darker guarded RAW can further cap exposure when its sensor time falls in the same clipped interval and its physical reference still agrees. Spot and centre weighting use their selected area. |
| No usable physical preview | The existing guarded RAW acquisition can supply the shot. Manual shutter, explicit exposure lock and flash retain their own release paths. |

The shutter freezes an exposure before camera admission or autofocus. A freshly paired viewfinder frame remains the reference if the next preview result has already arrived. Each queued shot owns its own physical exposure. A physical limit can constrain the selected shutter time or ISO. The tagged photo report records the selected pair and the delivered sensor result records what the phone used.

## What the recordings establish

The 11:23:46 photo on 1.69.11 used a separate foreground meter 497 ms after the press. The app requested the photograph at 1,340 ms and the sensor exposed it at 1,483 ms. The live scene moved 0.113 EV while the phone moved 0.343 EV. The old first RAW had already placed the display 1.06 EV above the phone preview. In 1.69.13 the phone variation is relevant to confirming a RAW calibration. Only normalized scene readings trigger pan response.

In the 1.68 photo the meter saw 2.05 EV while phone exposure changed by 2.85 EV. In the 1.67 doorway it saw 1.4 EV against a 3.4 EV change. Host replays use those recorded amplitudes and modeled green values. They check the full measured step on the first applicable draw and preserve the respective 0.80 and 2.0 EV differences. Absolute live brightness from calibrated, linear RAW per physical stream is still a separate investigation. [Earlier phone evidence](../live-view-168/README.md)

The 1.69.11 file records a correction of −0.193 EV from the later RAW. Applying it to the physical preview captured at the tap gives about 7.44 ms at ISO 100, versus the delivered 7.28 ms. That is a retrospective comparison. The original file does not contain the complete pre-press grid needed to recover the exact correction this build would have chosen.

## Verification and handset check

The host tests exercise the production shutter controller with opening, panning and clipped draws, successive press-time snapshots, fixed ISO and physical source changes. They also check the 4% boundary, fully clipped fields, delayed metadata, invalid calibration and the normalized RAW and metering hashes. All 896 host tests passed. Twelve normalized RAW and photographic metering comparisons matched the references. Applying both test-branch patches to the verified 1.69.11 source reproduced all 1,404 project inputs. [Signed APK verification](verification.json)

On the Xiaomi 15 Ultra 1× camera, press soon after opening, hold on the same subject for two presses and then press during a doorway pan. The sidecar records the branch in `tapExposure16911.source`, the selected exposure in `meterLevel165`, and the time to camera request, exposure, render start and both files saved in `shutterLatency`. For a usable live press, expect `exposureDecision161 = live_exposure_at_press` and `temporaryMeterRawRequested = false`. Handset timing and exposure repeatability on 1.69.13 await measurement.

## Rebuild

```sh
python3 experiments/shutter-16913/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT" --ndk "$ANDROID_NDK_HOME"
```

Use the input APK and Android setup described in [1.69.12](../shutter-16912/README.md).
