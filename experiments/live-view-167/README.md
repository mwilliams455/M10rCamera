# M10RCam 1.67 · Settled RAWs set the level

**1.67-m10r-settle-align-test (29026)** follows the Xiaomi 15 Ultra recording of 1.66 on 1 December 2026. The handset check for 1.67 is pending. [Verification record](verification.json)

## What the 1.66 recording shows

The 24-second clip opens on the desk and monitor. It pans through the doorway, across the room and window to the sofa, and back to the desk. The debug overlay was read at 10 frames per second.

- **The viewfinder and the shot agreed** to within about 0.1 stop wherever the overlay could be read.
- **The window pan was steady.** From 9.5 to 15.5 s the viewfinder stayed between 3.7 and 4.15 while the phone moved between 3.2 and 3.8. Both are log2(seconds × ISO), so they differ in stops.
- **The highlight rule never engaged.** `highlight_RAW` did not appear.
- **The monitor stayed too bright.** As the monitor filled the view (20–21.5 s), the phone cut its exposure by 3.6 stops but the viewfinder by only 2.3. During the hold that followed, the viewfinder stayed ×3.5–4.5 above the phone's preview. It crept down only 0.2 stop in 1.4 s, although the phone was settled.

## What changed

1. **A settled RAW is no longer lost when a newer one appears.** In 1.65–1.66 a RAW waited for one live reading after it before it could recalibrate the level. If the next RAW was published first, the older one was dropped unchecked. Whenever RAWs arrive faster than the 250 ms readings, the level is rarely recalibrated, which is consistent with the slow creep. The overlay does not show the RAW rate, so this is the likely cause, not a measured one.

   1.67 keeps one RAW pending and decides it when the next reading arrives. It then takes up the newer one.
2. **Faster recalibration once the phone is settled.** A settled RAW measures the photograph's own exposure:
   - The first settled RAW after the opening estimate is taken whole.
   - Later ones move the level half way, or three quarters when they are more than 1 stop apart. 1.65–1.66 used a quarter and a half.
   - The settled test looks at the last 0.75 s, down from a full second, still within 1/6 stop.
3. **Near-clipped cells count as clipped.** A grid cell averages many pixels, so a partly blown monitor rarely reads exactly 255. Cells at code 250 or above now count toward the 4% clipped share that the 1.66 highlight rule uses.
4. **Overlay.** The **M10R_INPUT** line adds the clipped share and how far the latest RAW would move the level, for example `· clip 12% · RAW -1.8` (positive is brighter). Diagnostics add `rawMinusLevelEv` under revision `M10R_METERLEVEL167`.

## Verification

- **Host tests:** all 802 app JVM tests and the 1 circularbarlib test pass, with 1 app test skipped.
- **New test:** `M10RSettle167Test` replays the 1.66 monitor hold, using the phone ISO values from the overlay. The live reading misses 1.3 stops of the brightening. Once the phone has settled, the shown level reaches the settled RAW to within 0.1 stop; 1.66 stayed about 1.3 stops above it.
- **New overlay test:** `M10RHighlight166Test` checks the new overlay text.
- **Updated tests:** the alignment-step tests now use 1.67's step sizes.
- **Patch check:** the patch applies to a clean 1.66 assembly and reproduces the built source.

## Handset check

Repeat the same pan with the debug overlay on, and include a few seconds of holding still on the monitor and on the room.

- **After each hold,** the viewfinder should settle within about a second. **RAW** on the overlay should approach 0.
- **If the overlay keeps showing a large RAW value while you hold still,** note the clip percentage too. That tells whether the live reading or the photo plan disagrees.

## Build

```sh
python3 experiments/live-view-167/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT"
```

The input APK is the verified 1.60 handset APK or the original 1.59 APK. Use the Gradle options from 1.62. [Host build setup](../live-view-162/README.md)
