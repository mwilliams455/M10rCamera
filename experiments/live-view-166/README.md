# M10RCam 1.66 · Bright sources entering the view

**1.66-m10r-highlight-follow-test (29025)** follows the Xiaomi 15 Ultra recording of 1.65 on 1 December 2026. The handset check for 1.66 is pending. [Verification record](verification.json)

## What the 1.65 recording shows

The 30-second clip pans across the room, through the doorway to the desk and monitor, and back. The debug overlay was read at 10 frames per second.

- **The viewfinder and the shot agreed.** The displayed exposure and the HUD pair the shot takes stayed within 0.1 stop, apart from brief transitions of up to 0.35 stop and three misread frames.
- **The phone's AE no longer moves the view.** From 4 to 12 s the phone's exposure fell 1 stop while the viewfinder held within ±0.35 stop.
- **A bright source entering a dark view flared for 1–2 seconds.**
  - **Monitor, 14.9–16.3 s:** the phone cut its exposure by 3.4 stops. The viewfinder held at first, reached 2.8 stops above the phone's preview (gain ×6.9), and settled 2 s later.
  - **Window, 20.4–22.2 s:** the same thing happened again.

The monitor and the window were clipped in the phone's overexposed preview. Clipped pixels hide how much brighter the new source is, so the live reading saw almost no change until the phone's own exposure dropped far enough.

## What changed

The M9 handles the same limit by following its pipeline whenever its own reading cannot see the scene. When a 5–6 stop change falls outside its probe ladder, it follows the pipeline. [M9 3.57](https://github.com/mwilliams455/M9Camera_refresh/blob/1a341efe165565da6f33ab59543655740cabf886/patches/fastrecover357/README.md)

1.66 follows the fresh M10-R RAW plan when all of these hold:

- at least 4% of the metered field is clipped in the live grid;
- the phone has cut its exposure by at least a third of a stop within the last second;
- the plan completed within the last 600 ms and is darker than the live level.

In that state, the viewfinder and the shot use the RAW plan, which includes the phone's reaction and the M10-R highlight protection. Each new plan glides in over 250 ms.

Once the phone holds its exposure for a second, or the preview stops clipping, the live level takes over again. A steady clipped window, or a phone cutting exposure on an unclipped scene, keeps the live level.

Diagnostics add `clippedShare` and `highlightPlanFollows` to `meterTiming162`, under revision `M10R_METERLEVEL166`. The overlay shows **highlights entering / RAW plan** in that state. The overlay text for the live level is now **live meter level / shot follows**.

## Verification

- **Host tests:** all 800 app JVM tests and the 1 circularbarlib test pass, with 1 app test skipped.
- **New tests:** `M10RHighlight166Test` adds four:
  - A replay of the recorded monitor entry, using the phone ISO values from the overlay. The viewfinder follows the darker plan by the fifth reading.
  - A steady clipped window keeps the live level.
  - An unclipped phone exposure cut keeps the live level.
  - The shot accepts a highlight-plan frame.
- **Patch check:** the patch applies to a clean 1.65 assembly and reproduces the built source exactly.

**Test APK.** `M10RCam_1.66_HIGHLIGHT_TEST.apk`:

- **Digest:** SHA-256 `341a808165212621166fdd4ec98ef83467a4510115fb5a7ca4b213571b30151c`, 118,174,218 bytes.
- **Signing and alignment:** same project certificate, 16 KiB aligned.
- **Native libraries:** identical to 1.65.
- **Not yet run on a phone.**

## Handset check

Repeat the 1.65 pan with the debug overlay on, including the dark corner to the monitor and the doorway to the window.

- **When the monitor or window enters,** the view should darken with the phone instead of flaring, and the overlay should show **highlights entering / RAW plan**.
- **When holding still,** the room should look as in 1.65.

A photo taken as the monitor enters, sent with its JSON, would show the exposure the shot took.

## Build

```sh
python3 experiments/live-view-166/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT"
```

The input APK is the verified 1.60 handset APK or the original 1.59 APK. Use the Gradle options from 1.62. [Host build setup](../live-view-162/README.md)
