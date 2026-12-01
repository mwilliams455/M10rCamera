# Leica Auto WB under tungsten light (1.52–1.58)

Root-cause summary: [M10R_WB_ROOT_CAUSE_TUNGSTEN.md](M10R_WB_ROOT_CAUSE_TUNGSTEN.md).

A 1.58 capture on 30 November 2026 at 18:14 showed a magenta-blue cast on white surfaces. Settings: Xiaomi 15 Ultra main camera, Standard contrast, ISO 100, 30.1 ms, EV100 6.46. The room is lit by tungsten light. Its warm colour comes from the light, not from yellow paint; an earlier version of this note wrongly called it a yellow room. The photograph is private and not committed.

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

The white surfaces' black-subtracted, lens-shading-corrected RAW ratios agree with the phone white to within 0.04 stop. The Leica selector over-corrected blue by about 0.25 stop and red by about −0.09 stop. The cause is examined [below](#every-applied-capture-was-under-tungsten-light).

## Guard

Build 1.60 keeps the selector's temperature, limited to 12 mired of the frame's phone white, and takes the phone white's tint. See [wb-guard-160](../experiments/wb-guard-160/README.md).

## Every applied capture was under tungsten light

*1 December 2026.* Whites below are scene chromaticities from the app's own source model: Camera2 matrices with the stream's source scale applied once. Positive Duv is the green side of the blackbody curve.

| Capture | Build | EV100 | Photo WB | Leica white | Phone white | Leica B/G vs phone |
|---|---|---:|---|---|---|---:|
| 29 Nov 17:53 | 1.51 | 2.8 | Phone (no Leica candidate) | – | – | – |
| 29 Nov 19:20 | 1.52 | 3.1 | Leica | 2,937 K, Duv +0.0011 | 2,961 K, Duv −0.0019 | −0.12 stop |
| 29 Nov 19:26 | 1.52 | 4.2 | Phone (no Leica candidate) | – | – | – |
| 29 Nov 19:31 | 1.52 | 2.6 | Leica | 2,890 K, Duv +0.0013 | 2,886 K, Duv −0.0026 | −0.14 stop |
| 29 Nov 19:32 | 1.52 | 6.0 | Phone (no Leica candidate) | – | – | – |
| 30 Nov 18:14 | 1.58 | 6.5 | Leica | 2,981 K, Duv +0.0017 | 3,148 K, Duv −0.0023 | −0.22 stop |

All three applied Leica whites were under warm indoor lamp light. The user identified the 18:14 light as tungsten. The 19:32 frame was backlit by a window.

- **The selector has only been tested under warm indoor light.** On the phone it produced a white only at EV100 2.6–6.5. Daylight frames are above its exposure range and fall back to the phone white.
- **The phone whites sit on the blackbody curve, as a tungsten lamp does.** The calibrated model puts all three within Duv −0.0019 to −0.0026. The same neutrals through the uncorrected Camera2 matrices land at Duv +0.021 to +0.024, so the stream's source calibration is essential.
- **The Leica whites sit 0.003–0.004 uv on the green side.** That gives magenta neutrals in all three photographs. Temperatures agree to within 3 mired at 19:20 and 19:31. At 18:14 the Leica white is 18 mired warmer, which gives the blue cast.

**The source calibration is not the cause.** The stream's source scale (1.455 / 1 / 1.185) averages three October sequences at about 7,100 K, 4,950 K and 3,040 K. The selector was re-run on the host from each sidecar's RAW grid, and the logged gains were reproduced exactly with the averaged scale. With the evening (3,040 K) sequence's scale, 1.395 / 1 / 1.276, the Leica whites moved further from the phone white: B/G fell another 0.03–0.05 stop in each capture.

**Colour conversion under tungsten.** The M10-R firmware builds CC0 from its colour matrix and a Bradford adaptation. The port renders phone colour through the phone's forward matrix, and CC0 cancels the Leica matrices. The two conversions were compared on the 24-patch chart (L\*a\*b\* D50 reference values) at the three calibrated phone whites:

- Median 0.7 ΔE76 across the chromatic patches.
- Largest differences: yellow 4.4, orange yellow 3.3, yellow green 2.6, orange 2.5. The Leica-style conversion is less yellow (b\* −2.4 to −4.3).
- At the phone matrices' own A and D65 points, the two agree to 0.3–0.4 median.

The gap comes from the source scale, which was fitted to whites only. Settling it needs reference data under tungsten.

**Open: genuine M10-R behaviour under tungsten.** It is unknown whether the camera's own Auto WB keeps some warmth, or picks a white on the green side as the port's selector does. This needs original M10-R DNG/JPEG pairs under tungsten. Several of the project's 14 Leica reference frames are dim (EV100 2.7–5.6), but their lighting was not recorded.

**Correction.** An earlier version of this section reported temperature errors of 14 and 35 mired and a tint of 0.09–0.11 stop. The first 1.60 replay table and the guard test fixture applied the stream's source scale twice: the saved DNG's CameraCalibration already includes it. All figures above use the app's model. Rendered colour for a given physical neutral does not depend on the scale, so the a\*/b\* measurements of the Leica and phone whites are unchanged.

**Handset confirmation.** The user white-balanced a living-room scene manually on a white duvet. The duvet came out at a\* −1.8 to −2.3 and b\* +4, and skin hue at 68°. The user judged the result to look very much like an M10-R.

**Conclusion.** The visible fault is the Auto WB decision under tungsten, not the M10-R tone path (tone, CC1, DG). Colour conversion under tungsten differs by about 1 ΔE at the median and needs tungsten reference data before any change.
