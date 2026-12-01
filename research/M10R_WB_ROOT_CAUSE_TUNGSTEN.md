# Root cause: Leica Auto WB under tungsten light

*1 December 2026. Xiaomi 15 Ultra main camera, builds 1.52–1.58. The photographs are private and not committed. Detailed evidence: [M10R_WB_TUNGSTEN_158.md](M10R_WB_TUNGSTEN_158.md).*

## Summary

The magenta and blue colour shifts come from the white that the Leica Auto WB selector chooses under tungsten light. The colour conversion that follows works as intended. Given the right white, the same RAW files render clean neutrals and M10-R colour.

Under warm lamp light the selector's white differs from the actual light in two ways:

- **Tint.** In all three photographs it assumes light 0.003–0.004 uv greener than the lamp. Correcting for green that isn't there turns whites magenta: a\* +1 to +4 on white surfaces and up to +7 on a white duvet, with skin pushed toward pink.
- **Temperature.** In one room it also assumes light 18 mired warmer than the lamp. That adds about 0.2 stop of blue, leaving white doors at b\* −12 to −14.

## Why tungsten

On the phone the selector returns a white only in dim scenes, at EV100 2.6–6.5. Every photograph where it was applied was taken indoors under warm lamp light; the user identified the light in the clearest case as tungsten. Brighter scenes fall back to the phone's white. The selector has therefore not yet been applied in daylight on the phone: its daylight behaviour is untested, not known to be correct.

| Capture | Light | EV100 | Leica white | Phone white | Result with the Leica white |
|---|---|---:|---|---|---|
| 1.52, 29 Nov 19:20 | Warm indoor lamp | 3.1 | 2,937 K, Duv +0.0011 | 2,961 K, Duv −0.0019 | Magenta whites, a\* +1.2 to +2.1 |
| 1.52, 29 Nov 19:31 | Warm indoor lamp | 2.6 | 2,890 K, Duv +0.0013 | 2,886 K, Duv −0.0026 | Same tint offset; no white surface to measure |
| 1.58, 30 Nov 18:14 | Tungsten | 6.5 | 2,981 K, Duv +0.0017 | 3,148 K, Duv −0.0023 | Blue-magenta whites, a\* +2 to +4, b\* −12 to −14 |

Positive Duv is the green side of the blackbody curve. The phone's whites sit on that curve at 2,890–3,150 K, which is where a tungsten lamp sits. In the 18:14 photograph, white surfaces measured directly in the RAW data agree with the phone white to within 0.04 stop.

## Why the colour conversion is not the cause

1. **Same RAW, same colour path, different white.** Replaying each DNG with only the white changed removes the cast. At 18:14 the door panel goes from b\* −12.9 to −1.9. At 19:20 the humidifier goes from a\* +1.2 to 0.0, and the ceiling from +2.1 to −0.3. The user's manual white balance on a white duvet gave the duvet a\* −1.8 to −2.3, b\* +4 and skin hue 68°, against a\* +2.6 to +7.3 and about 29° on Auto. The user judged that result to look very much like an M10-R.
2. **A colour conversion cannot tint neutrals.** Both the app's conversion and a Leica-style conversion map the chosen white exactly to neutral, checked to 2 × 10⁻⁴ in XYZ. A cast on white surfaces can only come from the white.
3. **The conversion matches the firmware.** On ten genuine Leica DNG/JPEG pairs, the port reproduces all 90 integer CC0 coefficients and all ten rounded white-balance temperatures, with a mean colour error of 1.02 ΔE76. At Standard the firmware applies a global saturation gain of 1.0 and no regional (Multi_Axis) correction, so no hue stage is missing.
4. **Under tungsten the conversions agree closely.** The M10-R firmware builds CC0 from its colour matrix and a Bradford adaptation. At the three phone whites, a conversion built the same way from the phone's matrices differs from the app's by 0.7 ΔE76 median on a 24-patch chart. Yellows and oranges differ most, by up to 4.4 ΔE. That comes from the stream's sensor calibration, which was fitted to whites only. It is a minor colour question and cannot produce these casts.

## What is ruled out and what is not yet isolated

- **Ruled out: the phone-to-Leica sensor calibration.** The selector was re-run on the host from each photograph's RAW grid, reproducing the logged result exactly. Using the calibration from the evening (about 3,040 K) sequence alone moved its white further from the lamp's in every photograph.
- **Not yet isolated: why the selector leans green and warm under tungsten.** These are candidates, not findings:
  - **No infrared reading.** The M10-R's selector weights scene colours using an infrared reading from the camera's external light sensor, and tungsten light is rich in infrared. The phone has no equivalent; the port evaluates every possible reading and keeps the most consistent result.
  - **Estimated brightness.** The selector's brightness input on the phone is an estimate, not a measurement.
  - **End of the search range.** Its search settles near the warm end of its range (index 118–125 of 128, where 128 is illuminant A).
- **Unknown: the genuine camera.** Whether a genuine M10-R makes the same choice under tungsten needs original M10-R DNG/JPEG pairs taken under tungsten.

## Fix

Build 1.60 keeps the selector's temperature within 12 mired of the phone's white and takes the phone's tint. It leaves the colour conversion unchanged. Host replay predicts:

- **19:20 and 19:31:** within 0.02 stop of the phone white.
- **18:14:** whites improve from b\* −12 to −14 to about b\* −3 to −6.

If the photographed result still looks cool, the next step is to use the phone's temperature as well under tungsten. [Guard details](../experiments/wb-guard-160/README.md)

## Testing status

- **Tested device:** the Xiaomi 15 Ultra 1× main camera only.
- **Handset result:** the signed 1.60 rebuild on main (29019, SHA-256 `57c0223e…ff19`) has the same white-balance patch, built with the 1.59 native libraries and assets. [Build record](../experiments/wb-guard-160/handset-build/README.md) The user reviewed two tungsten and eleven outdoor captures with it. On 1 December 2026 the user reported that the colour issue appears to be resolved. White-surface measurements from those captures have not yet been recorded here.
- **Separate test APK:** the independently compiled 1.60 APK (`9814cf92…0036`) has not been run on a phone.
- **Not yet tested:** the phone's other cameras; other phone models.
