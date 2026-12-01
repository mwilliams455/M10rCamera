# Leica Auto WB over-correction in a yellow room (1.58)

A 1.58 capture on 30 November 2026 at 18:14 showed a magenta-blue cast on white surfaces. Settings: Xiaomi 15 Ultra main camera, Standard contrast, ISO 100, 30.1 ms, EV100 6.46. The scene was dominated by mustard-yellow walls and a warm wood floor. The photograph is private and not committed.

## Decision recorded in the sidecar

| | R/G | B/G | Target |
|---|---:|---:|---|
| Leica selector (applied) | 0.564 | 0.328 | 2,981 K, gains 546 / 256 / 601 |
| Phone capture white (`m10rWhiteBalanceProbe1D.sourceSensorNeutral`) | 0.540 | 0.383 | about 3,150 K, gains 569 / 256 / 533 |

`m10rPhotoWhiteBalance.status` was `APPLIED` with the `october_peer_sequences_v1` source calibration.

## Measurements

The host replay (`experiments/detail4a/replay`, 1.57 unit-green scale) matched the saved JPEG to a blurred mean absolute error of 0.8 / 0.5 / 1.3 codes. Only the white was changed between the two renders.

| White surface | Saved, Leica white (a\*, b\*) | Phone white (a\*, b\*) | Raw B/G vs Leica / phone white |
|---|---|---|---|
| Door panel | +2.0, −12.9 | −0.5, −1.9 | +0.25 / +0.03 stop |
| Right door | +2.0, −11.9 | −1.5, +0.7 | +0.21 / −0.02 stop |
| Skirting | +3.8, −14.3 | +0.4, −2.3 | +0.26 / +0.04 stop |

The white surfaces' black-subtracted, lens-shading-corrected RAW ratios agree with the phone white to within 0.04 stop. The Leica selector over-corrected blue by about 0.25 stop and red by about −0.09 stop. A strongly coloured scene probably pulled its estimate warm. The port feeds it estimated brightness and IR inputs, not the camera's own measurements.

## Proposed guard (not implemented)

Accept the selector's white only within about 0.12–0.15 stop of the frame's phone capture white, per R/G and B/G. Otherwise use the phone white and record the reason. Before adopting it, check this frame and the earlier APPLIED captures by replay.

## Systematic tint in Leica-selected whites (1 December 2026)

Every Auto WB capture in which the Leica selector was applied showed magenta neutrals:

- 1.52 indoor: a\* +1 to +4.
- 1.58 yellow room: a\* +2 to +4.
- A living-room capture: duvet a\* +2.6 to +7.3, skin hue about 29°.

Captures that used the phone white did not. The phone white and the Leica white were each measured against the calibrated physical-camera blackbody curve, separating warmth (along the curve) from tint (across it). In both replayable APPLIED captures, the Leica white assumed light about **0.09–0.11 stop greener** than the phone white. The yellow room also had a 35-mired temperature error, the indoor capture 14 mired.

**Replay of the candidate rule.** Keep Leica's temperature, capped at ±15 mired from the phone white, and use the phone white's tint. Results:

- Indoor: humidifier a\* +1.2 → −0.9, ceiling +2.1 → −1.0.
- Yellow room: doors a\* +2.0 → −1.0 to −1.7, b\* −12.9 → −3.0 to −5.7.

**Handset confirmation.** The user white-balanced the same living-room scene manually on the white duvet. The duvet came out at a\* −1.8 to −2.3 and b\* +4, and skin hue at 68°. The user judged the result to look very much like an M10-R.

**Conclusion.** The visible colour fault is the Auto WB decision, not the M10-R colour rendering (CC0, tone, CC1, DG). Fixing the selector's tint and limiting its temperature departures takes priority over sensor-response calibration.
