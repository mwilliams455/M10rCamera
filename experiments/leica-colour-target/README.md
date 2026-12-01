# Leica M10-R colour target: SpyderCHECKR 48 in daylight

[m10r_spydercheckr48_daylight_leica_profile.json](m10r_spydercheckr48_daylight_leica_profile.json) holds Leica's colour for all 48 patches of a Datacolor SpyderCHECKR 48. It is the M10-R side of the phone-to-Leica colour calibration that `research/M10R_IQ_AUDIT_151_INDOOR_PORTRAIT.md` identifies as missing.

## Source

The values come from a genuine M10-R DNG (`DGLY0408-SpyderCHECKR-WarmMidDay.DNG`, Lloyd Chambers, diglloyd.com):

- Shot at ISO 100, f/4, 1/500 s in midday sun.
- Rendered in Adobe Camera Raw with Leica's embedded **LEICA M10-R** camera profile, not an Adobe profile.
- White balance 5250 K, tint −10. The grey ramp renders neutral.

The DNG itself was not available. The values were measured from a 5120 × 2880 screenshot tagged Adobe RGB (1998). The screenshot is copyrighted and is not committed; only the derived numbers are kept here.

This is original M10-R sensor data passed through Leica's own matrices. It follows `AGENTS.md`: no third-party camera profile and no Cobalt material.

## Limits

- **Display-referred.** Camera Raw's tone curve and the screen encoding are still included. The two grey ramps (columns D and E) will be used to calibrate that curve against the phone's linear grey ramp.
- **Daylight only.** Tungsten and indoor light need another source.
- **Approximate.** The screenshot is 8-bit JPEG, with within-patch spread of at most 3.1 codes. Expect about 1–3 ΔE of uncertainty.

## Next

1. Shoot the same 48-patch SpyderCHECKR with the phone in direct midday sun: DNG, app 1.52 or later, unclipped, about a third of the frame.
2. Fit phone RAW → M10-R colour through Leica's matrices and the calibrated tone curve.
3. Validate on held-out patches, then apply it per physical camera stream.

Re-run the extraction with [extract_patches.py](extract_patches.py).

## Findings against the chart reference (no phone data)

Datacolor's 48 reference colours come from darktable's measured table. Leica's rendering was compared with them after calibrating the Camera Raw tone from the 12 grey patches. [Numbers](leica_vs_reference_analysis.json)

- **Leica's colour is close to the true colour:** mean ΔE2000 2.1 over 48 patches, which is about the size of this method's uncertainty.
- **A single 3×3 "Leica signature" does not help:** held-out error is 2.57 without it and 2.62 with it.
- **A smooth hue-dependent model helps somewhat:** held-out error drops from 4.5 to 3.7 ΔE76 on 30 colour patches. Greens, cyans and yellow-greens render about 15–20% less saturated and yellows about 10% less; hue shifts stay within a few degrees.

Leica colour is therefore mostly accurate colour with somewhat muted greens and yellows. The larger unknown is how far the phone's own colour departs from the truth, and only a phone shot of the same chart can measure that. Do not ship a correction from this data alone.
