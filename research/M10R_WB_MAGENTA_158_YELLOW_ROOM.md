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
