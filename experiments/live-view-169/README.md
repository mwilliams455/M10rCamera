# M10RCam 1.69 · A press mid-transition takes the fresh measurement

**1.69-m10r-shutter-transition-test (29028)** follows the first 1.68 handset photo, taken on the Xiaomi 15 Ultra on 1 December 2026. Recorded on the handset with one photo; the transition rule still needs a photo taken mid-pan. [Verification record](verification.json)

## What the 1.68 photo showed

The user pressed the shutter just after panning from a hold onto the sofa. [Record](../live-view-168/handset-photo-20261201-1552.json)

- **The shot matched the viewfinder exactly:** 1/30 s at ISO 400. That is by design since 1.65.
- **The fresh measurement at the shutter wanted one stop more:** 1/29 s at ISO 800, about the level of the phone's own preview.
- **The viewfinder was still catching up.** In the second before the press the phone's ISO rose from 975 to 2676, 1.46 stops. The live level lags large scene changes, and no RAW plan had been paired during the pan.

## What changed

1. **A press while the view is adjusting takes the fresh measurement.** The view counts as adjusting when the phone's exposure or the live reading moved by 1/3 stop or more over the last 0.75 s. In that case the shot keeps the viewfinder's exposure only if it is within 1/3 stop of the fresh M10-R measurement made at the shutter. Otherwise the shot is set 1/3 stop from that measurement, on the viewfinder's side. Replayed on the 15:52 photo, the shot would have been 0.71 stop brighter than 1.68's: 1/3 stop below the fresh measurement instead of 1.05.
2. **When the view is steady, nothing changes.** The shot takes exactly what the viewfinder shows, as in 1.65–1.68.
3. **The shutter measurement also re-levels the viewfinder.** After the shot, it is shared with the live meter like a background RAW plan, under the same rules. If the phone was steady around it, the level is recalibrated. If not, the level is kept within a stop of it. This needs the preview to keep running through the shot.
4. **Overlay and JSON.** The **M10R_INPUT** line ends with `· adjusting` while a press would take the fresh measurement. The meter diagnostics add `recentPhoneRangeEv`, `recentReadingRangeEv` and `adjusting` under revision `M10R_METERLEVEL169`. The photo's `meterLevel165` block, revision `M10R_METERLEVEL169_CAPTURE`, adds `viewfinderAdjusting`, `freshMeasurement`, `freshExposureProductNsIso`, `targetExposureProductNsIso`, `transitionBandEv` and `shotMinusFreshEv`.

Half-press locks, manual exposure and frames drawn without the live meter keep their own selection, as before.

## Known limits

- **The HUD still shows the viewfinder's pair.** During a transition the saved shutter and ISO can differ from it by up to the gap to the fresh measurement.
- **Press at the very start of a pan.** The fresh measurement follows the phone's AE, which may not have moved yet, so the shot can then be up to 1/3 stop from where the phone is heading. The recordings so far show the opposite case: the live level lagged the phone after large changes.
- **No faster RAW plans during pans.** A background RAW plan in flight delays the shutter, so the 1.5 s plan interval is unchanged.

## Verification

- **Host tests:** all 809 app JVM tests and the 1 circularbarlib test pass, with 1 app test skipped.
- **New tests:** `M10RShot169Test` has six:
  - It replays the 15:52 photo: the shot lands 1/3 stop below the fresh measurement, 0.71 stop above 1.68's.
  - A gap within 1/3 stop keeps the viewfinder's exposure, and a view that is not adjusting always does.
  - The phone ISO from the second before that press marks the view adjusting, and the flag clears after a steady hold.
  - A half-stop change in the live reading at a fixed phone exposure also counts as adjusting.
  - The frozen-frame check and the overlay text are tested.
- **APK:** signed with the same certificate as 1.65–1.68 and 16 KB aligned. All 33 native libraries are identical to 1.68's.
- **Patch check:** the patch applies to a clean 1.68 assembly and reproduces the built source.
- **Not host-tested:** sharing the shutter measurement with the viewfinder runs in the camera controller, which needs the handset.

## Handset check

- **Pan, then press straight away,** with the debug overlay on, as in the 15:52 photo. The overlay should show `· adjusting` during the pan. The photo's JSON should show `viewfinderAdjusting` true and `shotMinusFreshEv` within ±0.33.
- **Hold, then press.** `· adjusting` should be absent and `shotMinusDisplayedEv` should be 0.
- **After the first photo,** the overlay's **A** or **H** counter should go up by one shortly after the shot, from the shared shutter measurement.

## First handset recording

The user recorded 1.69 on the Xiaomi 15 Ultra 1× camera at 17:16 on 1 December 2026 and took one photo at 8.9 s. No capture JSON was sent, so the photo was checked from its EXIF. [Record](handset-recording-20261201-1716.json)

- **The `adjusting` flag behaved as designed.** It showed during each movement, including a swing toward the lamp and back, and cleared within half a second of each hold.
- **The photo matched the viewfinder.** The press came 0.5 s after the last `adjusting`, so the new rule correctly stayed out. The viewfinder drew 0.96× the phone's preview, which ran at 1/50 s and ISO 1782. The photo is 1/30 s at ISO 1000, 0.03 stop from it.
- **The RAW gap stayed within ±0.5 stop.** The viewfinder and the HUD agreed to a median of 0.02 stop before the press.
- **Counters:** **A** went from 2 to 4 around the shot. That fits the shared shutter measurement, but without the JSON it cannot be told apart from a background plan that was in flight.
- **Shutter lag:** 1.8 s from the press to the submitted shot, against 1.3 s for the 15:52 photo. A background RAW plan was shown at 10.0 s, before the shutter recheck at 10.4 s.
- **Still to check:** a photo taken mid-pan, with its JSON, to see the transition rule engage.

## Build

```sh
python3 experiments/live-view-169/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT"
```

The input APK is the verified 1.60 handset APK or the original 1.59 APK. Use the Gradle options from 1.62. [Host build setup](../live-view-162/README.md)
