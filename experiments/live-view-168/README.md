# M10RCam 1.68 · The level stays within a stop of the RAW

**1.68-m10r-level-bound-test (29027)** follows the Xiaomi 15 Ultra recording of 1.67 on 1 December 2026. Recorded on the handset; one photo checked. [Verification record](verification.json)

## What the 1.67 recording shows

The 28-second clip opens on the desk and monitor. It pans through the doorway and across the room with the TV, window and sofa, and back. The 1.67 overlay adds the clipped share of the metered grid and the gap from the shown level to the latest RAW plan.

- **The viewfinder and the shot agreed.** That is by design since 1.65, so the shot shared every error below.
- **The level was too dark for long stretches.** The RAW gap had a median of +0.9 stop and was +1 stop or more in 44% of readable samples, peaking at +2.4. In the dark doorway (4.5–6 s) the viewfinder sat 2.4 stops below the phone's own preview (gain ×0.17–0.2).
- **The clipped share stayed below the 4% highlight threshold** once the meter had a level. It reached 5–7% only in the first two seconds, before that. `highlight_RAW` never engaged.

The level was learned at the opening monitor view, where the RAW plan holds the monitor down with highlight protection. It was then carried into the doorway and the room, where it was too dark. The settled test rarely passed. It also rejected any reading whose phone AE state was searching, which a moving phone reports.

## What changed

1. **The level is bounded.** After every paired RAW, settled or not, the level is kept within 1 stop of that RAW's own level. A level learned in one scene can no longer carry a larger error into the next. Settled RAWs still recalibrate it with 1.67's steps: the first in full, later ones half way or three quarters.
2. **Settled means steady exposure.** Two or more readings around the RAW within 1/6 stop of each other and of its reference qualify. The phone's reported AE state is no longer required.
3. **Overlay.** The **M10R_INPUT** line adds `A` (settled alignments), `H` (RAWs held while the phone moved) and `B` (bounds applied), for example `· A3 H7 B2`. Diagnostics add `levelBounds` under revision `M10R_METERLEVEL168`.

The bound means a large phone swing on a steady subject, more than 1 stop, now pulls the level to within a stop of the phone-anchored RAW. Smaller wander is still ignored.

## Verification

- **Host tests:** all 803 app JVM tests and the 1 circularbarlib test pass, with 1 app test skipped.
- **New test:** `M10RSettle167Test.aLevelFromAnotherSceneIsBoundedByTheNextRaw` replays the 1.67 doorway. The live reading follows 1.4 stops of darkening while the phone climbs 3.4. A RAW 2.4 stops above the level arrives while the phone is still moving. The level ends 1 stop below that RAW.
- **Updated tests:** three tests use realistic phone-anchored RAWs, or a phone swing within the new bound.
- **Patch check:** the patch applies to a clean 1.67 assembly and reproduces the built source.

## Handset check

Repeat the pan with the debug overlay on, holding for a few seconds on the monitor, the doorway and the room.

- **RAW gap:** it should stay within ±1 and approach 0 during holds.
- **Counters:** **A** should increase during holds. If **H** keeps climbing while **A** stays still, the phone is not being seen as settled.
- **Photos:** one photo during a hold and one just after a pan, each with its JSON, would show the saved exposure against the viewfinder.

## First handset recording

The user recorded 1.68 on the Xiaomi 15 Ultra 1× camera at 15:46 on 1 December 2026: desk and monitor, doorway, room with the window, sofa, the ceiling lamp and the TV. [Trace](handset-recording-20261201-1546.json)

- **RAW gap:** stayed within ±1 stop throughout, with a median of 0. In 1.67 the median was +0.9 and the peak +2.4. It touched the ±1 bound in 22% of readable samples.
- **Counters:** by 15 s the overlay read **A4 H5 B2**: four settled alignments, five RAWs held while the phone moved, and two bounds.
- **Shot and viewfinder:** the viewfinder and the HUD pair the shot takes agreed within about 0.1 stop outside transitions.
- **Appearance:** the frames show no flare or dark hold in any of the scenes.
- **Phone preview:** the viewfinder still differs from the phone's own preview by up to 2 stops either way. In dim light the M10-R plan uses 1/25–1/30 s while the phone's preview stays at 1/100–1/60 s.
- **Photos:** no photo with JSON was taken during this recording. The next section covers the first one.

## First handset photo

The user took a photo on the 1× camera at 15:52:41 on 1 December 2026, just after panning from a hold onto the sofa, and sent its JSON and a screen recording. [Record](handset-photo-20261201-1552.json)

- **The shot matched the viewfinder exactly:** 1/30 s at ISO 400.
- **The fresh measurement at the shutter wanted a stop more:** 1/29 s at ISO 800. That is about the level of the phone's own preview, 1/100 s at ISO 2676. The viewfinder was drawn at half the phone's preview.
- **The press came mid-transition.** During the 2-second pan the phone's ISO rose from 370 to 2676, 2.85 stops. The viewfinder rose 1.94 stops. The live reading had followed 2.05 stops of darkening since the last alignment.
- **The bound had nothing to act on.** No RAW plan was paired during the pan. The last alignment was a settled RAW from the hold before it, which agreed with the level to 0.08 stop.

So 1.68 keeps the shot and the viewfinder together, as designed. Shortly after a large scene change, both can still be a stop off the fresh measurement.

## Build

```sh
python3 experiments/live-view-168/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT"
```

The input APK is the verified 1.60 handset APK or the original 1.59 APK. Use the Gradle options from 1.62. [Host build setup](../live-view-162/README.md)
