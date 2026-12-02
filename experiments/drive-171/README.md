# M10-R 1.71 drive mode

This build follows standalone 1.70.1 (29044) with its JPEG sharpness picker and monochrome rendering. In Photo or Motion, tap the stacked-frames button in the viewfinder or open **Settings → M10-R photo settings → Drive mode**. Both menus show the same radio choices. Interval and bracketing options appear beneath the selected mode in Settings.

| Drive mode | Shutter behavior |
| --- | --- |
| Single | One photograph per press. This is the default. |
| Continuous low speed | Hold the on-screen, camera or volume shutter to repeat. The port targets up to 3 frames per second. |
| Continuous high speed | Hold to repeat at up to 4.5 frames per second. A quick tap takes one photograph. |
| Interval | Set 1–9,999 frames and 1–86,400 seconds between starts. The first shot is immediate. The finder shows completed frames and time to the next shot. Tap the shutter again to stop. |
| Exposure bracketing | Set 3 or 5 frames and a step of ⅓–3 EV. Press once for the series. Shutter time varies around the first metered or manual exposure, from dark to bright. ISO stays fixed. |
| Self-timer 2 s / 12 s | Press to start the countdown. Press again during the countdown to restart it. Open Drive mode to cancel. The camera samples exposure at the end of the countdown. |

The default interval is 10 frames at 5 seconds. The default bracket is 3 frames at 1 EV. A continuous hold takes one photograph with flash enabled. Each exposed frame goes through the current single-RAW JPEG and DNG path. A full photo buffer delays the next request. Releasing a hold, opening the drive menu, switching camera modes or lenses, or leaving the viewfinder stops further shots as appropriate. Captures already submitted to the sensor can finish saving.

The physical M10-R's continuous rates depend on shutter speed and shooting conditions. The port's delivered rate also depends on the phone's autofocus, exposure time, RAW readout and save throughput. [Leica M10-R manual, serial exposures through self-timer](https://leica-camera.com/sites/default/files/pm-59231-EN_M10-R.pdf)

## Verification

The host regressions exercise timing, buffer pressure, release, cancellation, timer restart, recovery from stale callbacks and file failures, fixed bracket ISO, fractional EV steps and physical shutter limits. The Android request test checks the actual exposure and sensitivity fields written into the still builder. The file sidecar records each drive frame under `m10rExposure1C.shutterLatency.driveMode`, including the series ID, frame number and delivered shutter/ISO when the matching physical capture result is available. [Verification results](verification.json)

Handset frame rates and delivered exposure spacing are pending. For a 3-frame, 1 EV bracket on the Xiaomi 15 Ultra, expect three JPEG/DNG pairs. All three should share an ISO, and adjacent exposure times should be approximately double until a physical shutter limit is reached.

To reconstruct the Android source, use the input APK and Android toolchain from the previous build. [1.70.1 build instructions](../jpeg-controls-170/README.md)

```sh
python3 experiments/drive-171/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT" --ndk "$ANDROID_NDK_HOME"
```
