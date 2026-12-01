# M10RCam 1.63 · Window-pan preview correction

**1.63-m10r-preview-settle-test (29022)** follows the 1.62 Xiaomi 15 Ultra comparison with the M9 app. Touch capture still takes one tap. This candidate awaits the repeat handset test.

## What the 1.62 recording shows

The M9 appears first, from roughly 2 to 17 seconds. It settles on the door and then moves back across the room. The M10-R appears from roughly 20 seconds. Its pan continues farther into the bright window. The two end framings differ, so their absolute brightness does not establish an exposure bias between cameras.

| Time | M10-R overlay or measured display |
| --- | --- |
| 25.7–28.6 s | The HUD alternates between 1/100 s at ISO 3197 and 1/25 s at ISO 800. Their shutter × ISO products differ by about 0.0014 stop. |
| 34.0 s | The overlay reports 1.82× preview gain as the window enters. |
| 37.6 s | The overlay reports 0.62× with the window held in frame. |
| 38.0–38.6 s | The same small screen region on the blind brightens and holds near 125 on an 8-bit grayscale decode. Its median was 96 at 37.6 s. The gain readout reaches 0.91× at 38.6 s. |

The last measurement uses the region x=98…107, y=107…121 after scaling the portrait recording to 180 × 400 and resampling at 30 Hz. The region stays on the blind and clear of the overlay. The codes describe the recording's brightness. A matched photographic JPEG and diagnostics are needed to measure saved exposure.

## What changed

Version 1.62 could move between the phone exposure, a prediction relative to one RAW frame, and the next guarded RAW result during one pan. It also restarted the 250 ms display glide whenever the predicted target changed. During movement, the photographic preview correction and the phone's own exposure response could briefly pull the screen in opposite directions. The HUD read the still allocation on acknowledged frames and the sensor's repeating shutter/ISO on intervening frames.

Version 1.63 retains the measured relationship between scene brightness and photographic exposure while current live readings are available. A provisional prediction follows the change in physical shutter × ISO and can deviate from its calibrated relationship by up to one-third stop. The bound also applies to the gain actually drawn during a glide. This is a mobile preview tuning choice. The limit releases for the settled photographic target. The 0.1-stop deadband, large-change detection and one-tap RAW recheck continue to apply.

The exposure readout shows the latest valid photographic allocation while a new prediction is provisional. It shows a dash before a usable allocation is available. The last metered numbers have display authority only. A background RAW request now includes the active viewfinder surface and passes that exposure's matching Camera2 result to the display path. Foreground requests retain the single photographic RAW flow. White balance and still exposure use the existing M10-R processing.

The per-shot diagnostics retain the display state at shutter admission. The live meter details also report the placement reference, source, number of RAW anchors and the provisional prediction limit. The earlier M9 app documented its continuous meter and retention of a learned reference across temporary interruptions. [M9 timing and recovery](https://github.com/mwilliams455/M9Camera_refresh/blob/1a341efe165565da6f33ab59543655740cabf886/patches/fastrecover357/README.md)

## Handset check

Use the 1× camera with Auto shutter, Auto ISO and **Stabilize live exposure** on. Pan from the door to the window, hold the window for three seconds and return. Compare whether the blind darkens and then brightens again during the hold. A single tap while holding the window provides a matching JPEG and JSON for the preview comparison. A recording alone is sufficient to compare visible settling.

## Build

Run the prepare script from the repository root using the 1.60 handset rebuild or original 1.59 APK for the verified native payload. Build the reconstructed project with the same Gradle options used for 1.62. [Gradle and host-test setup](../live-view-162/README.md) · [1.63 verification receipt](verification.json)

```sh
python3 experiments/live-view-163/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT"
```
