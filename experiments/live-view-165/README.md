# M10RCam 1.65 · One meter for the viewfinder and the shot

**1.65-m10r-meter-level-test (29024)** follows the Xiaomi 15 Ultra recording of 1.64 on 1 December 2026. The handset check for 1.65 is pending. [Verification record](verification.json)

## What the 1.64 recording shows

The 27-second clip pans from a desk with a bright monitor to a dark doorway, then across a room with a window. The debug overlay was read at 10 frames per second. The displayed exposure is the preview gain × the phone's shutter × ISO. The photo exposure is the pair on the HUD.

| Time | View | Viewfinder minus photo exposure |
|---|---|---|
| 3.5–6 s | Desk and monitor | Within 0.1 stop |
| 6.5–9 s | Panning to the doorway | −0.3, then −1.25 stops |
| 9.5 s | Same doorway framing | Viewfinder jumps +2.1 stops |
| 11–14 s, 21–25 s | Holding on the room | Within 0.1 stop |
| 15.5 s, 17–18 s | Window pan | −0.7 and +0.6 stops |

Two 1.64 rules caused the hold and the jump:

- **A new photo measurement was ignored while the phone's exposure moved.** From 6 to 9 s the phone raised ISO from 256 to 639 at 1/100 s.
- **Between measurements, the viewfinder moved only as far as the phone's exposure moved in the same direction, plus a third of a stop.** The live meter also averaged only the middle half of the field in Multi-Field. When the monitor left the frame, the phone and the photo meter reacted but the live meter did not.

The photo exposure itself is the phone's auto exposure × a Leica correction. In the clip that correction ranged from ×0.84 to ×1.89 between readings on nearly the same view, for example ×1.89 at 15.5 s and ×0.84 at 17 s.

## What changed

1.65 follows the M9 meter timing ([3.56](https://github.com/mwilliams455/M9Camera_refresh/blob/1a341efe165565da6f33ab59543655740cabf886/patches/metertiming356/README.md), [3.57](https://github.com/mwilliams455/M9Camera_refresh/blob/1a341efe165565da6f33ab59543655740cabf886/patches/fastrecover357/README.md)). One level drives both the viewfinder and the shot.

1. **Live reading.** Each 250 ms grid gives log2(shutter × ISO ÷ green), using the selected mode's own field:
   - **Multi-Field:** the full field, plus the M10-R Multi-Field correction computed from the same grid.
   - **Centre-weighted:** the Integral mask.
   - **Spot:** the spot.

   The frame's own exposure cancels, so the reading does not move when the phone's auto exposure moves.
2. **Learned level.** The offset between that reading and the M10-R RAW plan:
   - **First RAW:** sets the offset.
   - **Later RAWs:** move it only if the phone was settled over the second around the RAW: exposure within 1/6 stop and no auto-exposure search reported.
   - **Step size:** a quarter of the difference, or half when they are more than 1 stop apart. This matches the M9's 8% per reading at its higher reading rate.

   The level survives short gaps in readings. A lens, controls or presentation change clears it.
3. **Viewfinder.** It shows the reading plus the level. The M9 timing is unchanged: 4:2:1:1 smoothing, about 0.1 EV dead zone, a bypass above 2 EV and a 250 ms glide. 1.64's third-of-a-stop bound and its settled-phone requirement are removed from the display.
4. **Shot.** The photograph takes the exposure the viewfinder showed at shutter admission:
   - **How:** the reused or freshly rechecked allocation is solved again for that product. It uses the same M10-R A-mode oracle, reference, ISO ceiling and physical limits.
   - **HUD:** it shows the same pair.
   - **Unchanged:** AE-L, manual shutter and **Stabilize live exposure** off keep their 1.64 behaviour.
   - **Record:** the capture JSON reports `meterLevel165` with the pair before and after, and the difference from the displayed exposure.

`meterTiming162` diagnostics add:

- `revision` (`M10R_METERLEVEL165`) and `liveReadingEv`;
- `levelOffsetEv` and `lastRawLevelEv`;
- the alignment counts and `lastAlignment`;
- `drawnExposureProduct`.

### Limits

- **Highlight protection reaches the level only through alignment**, over one to three seconds. Right after a bright source enters, highlights can clip more than a fresh plan would allow.
- **Fast pans shoot from the live reading.** A shot during a fast pan uses the live reading, not a RAW measured at that moment.
- **Empirical port behaviour.** This is not recovered Leica firmware behaviour.

## Verification

- **Host tests:** all 796 app JVM tests and the 1 circularbarlib test pass, with 1 app test skipped. 1.64 recorded 790 app tests.
- **New tests:** `M10RMeterLevel165Test` adds six:
  - A replay of the recording's 6–9.5 s pan, using the phone ISO values from the overlay and synthetic greens. Mid-pan the viewfinder has followed more than 1.2 of the 2.06 stops, while the phone had added 0.62. It is within 0.15 stop of the final level by reading 12, and no step exceeds 0.1 stop when the settled RAW arrives. 1.64 held, then jumped 2 stops.
  - The alignment steps, and a RAW taken during a phone ramp being held back.
  - The full-field Multi-Field reading.
  - The shot allocation, and which frames may set the shot.
- **Updated tests:** eight 1.62–1.64 tests that encoded the removed rules keep their purpose with the 1.65 expectation, noted in comments.
- **Patch check:** the patch applies to a clean 1.64 assembly and reproduces the built source exactly.

**Test APK.** `M10RCam_1.65_METER_LEVEL_TEST.apk`:

- **Digest:** SHA-256 `24a873b5f5fbe294f5c14523d66f03ce78f0e7b2cbee2a205c19b2ab3cc5d0cc`, 118,174,210 bytes.
- **Signing and alignment:** project test certificate (`255cb09e…3956`), 16 KiB aligned.
- **Native libraries:** the 33 libraries are those of the independently compiled 1.60 APK. 14 are byte-identical to the 1.60 handset rebuild; the other 19 differ by build ID or build path.
- **Not yet run on a phone.**

## Handset check

1. Use the 1× camera with Auto shutter, Auto ISO, Multi-Field, **Stabilize live exposure** on and the debug overlay on.
2. Repeat the 1.64 pan: monitor, doorway, then the room with the window.
3. Take one photo after holding on the doorway, and one during the pan.
4. Send the screen recording and each JPEG with its JSON.

The viewfinder should no longer hold and then jump. In each JSON, `meterLevel165.shotMinusDisplayedEv` should be near zero, and the saved photo should match the last viewfinder frame.

## Build

From the repository root, use the verified 1.60 handset APK or the original 1.59 APK as the native payload:

```sh
python3 experiments/live-view-165/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT"
```

Then build with the Gradle options and host-test setup used for 1.62. [Host build setup](../live-view-162/README.md)
