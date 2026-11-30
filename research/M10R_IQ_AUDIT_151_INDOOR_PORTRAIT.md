# Image-quality audit of a 1.51 indoor capture

One Xiaomi 15 Ultra main-camera photograph taken on 29 November 2026 at 17:53 with build 1.51 (29010): Auto WB, High contrast, ISO 1000, 1/26 s, f/1.63, a single 10-bit 4096 × 3072 RAW frame. The JPEG, DNG and capture sidecar were analysed offline. The photograph is private and is not committed; only numeric results are recorded here.

The question was whether white balance explains why the saved photos look poor. For this frame it does not. The visible problems are, in order: sharpened sensor noise, crushed shadows from High contrast, and a yellow shift in skin from the experimental CC1 placement.

## Method

The 1.51 colour path was replayed on the host from the DNG: source model, scene white, M10-R synthetic neutral, CA9 gains, rendered CC0, nativeProcessTile and TONECAL1A ([replay code](../experiments/detail4a/replay/m10r_replay.py)). The replay reproduces the sidecar's synthetic neutral exactly, its sensor-to-XYZ D50 matrix to 1e-7 and its scene white to 4 decimals. After a 4-pixel blur, it matches the saved JPEG with a mean absolute error of 0.8 / 0.4 / 1.8 codes in R / G / B (95th percentile 2 / 1 / 4). The residual is demosaic (2×2 superpixel instead of AMaZE) and JPEG coding. A plain DNG-spec render with the phone's own ForwardMatrix and as-shot neutral served as a colorimetric control.

## White balance

**What the app used.** The Leica selector returned NO_CANDIDATE (OUTSIDE_PROFILE_INTERVAL, EV100 2.77). The photo therefore used the vendor neutral 0.632 / 1 / 0.322. Neutral fabric rendered at a\* −1.1, b\* +7.6, a mildly warm white that is plausible for evening lamp light.

**The green scene white does not reach the JPEG.** Through the main camera's Camera2 colour matrices the vendor neutral becomes xy 0.4286 / 0.4545, about 3,507 K and Duv +0.021. That is far greener than any household light. It agrees with the +0.020 to +0.036 uv bias already measured across 26 archived main-camera captures in [PEER_STREAM.md](../experiments/wb-scene-inputs/PEER_STREAM.md). The bias produces an M10-R neutral of 0.370 / 1 / 0.350, with a lower blue ratio than the M10-R's own tungsten A white. That neutral is outside anything a real M10-R produces.

It does not change the photograph. `M10RRenderedColor1A.reconstruct` builds CC0 as `PCS · inverse(M10_CM(K) · Bradford(D50 → white))`, the exact inverse of the source-to-target conversion. The product `targetToWorking · srcToTargetCamera` therefore equals `PCS · sensorToXyzD50` for any white, apart from CC0 quantisation (largest coefficient difference 0.007 on this frame). Applying the main-stream source scale 1.4547 / 1 / 1.1855 to the fallback path moves the white to 2,724 K, Duv +0.002, and the gains to 493 / 256 / 605. The saved pixels change by a mean of 0.05 codes (largest 3).

So in the current renderer:

- Saved JPEG white balance is determined only by the physical sensor neutral, which here is the vendor's.
- Saved colour is the phone ForwardMatrix colorimetry followed by the Leica tone, CC1, DG and TONECAL1A stages. The M10-R ColorMatrices act only through CA9 clipping and quantisation.
- The miscalibrated main-camera matrices still matter where M10-R raw values are used directly: the Auto WB selector's scene classification, CA9 clipping, and DNG and sidecar metadata.

**Implication.** Better white balance in saved JPEGs can only come from a better physical neutral, meaning a working selector, not from correcting the scene-white mapping alone. Projecting the vendor white onto the locus without rebuilding CC0 made skin much yellower (b\* 31 → 48). That is a trap for anyone tuning only `srcToTargetCamera`.

## Colour

Median CIELAB of matched regions:

| Region | 1.51 JPEG | Colorimetric control | 1.51, CC1 after DG |
|---|---|---|---|
| White duvet | L 77.3, a −1.1, b 7.6 | L 68.0, a −1.4, b 8.8 | L 77.1, a −0.2, b 7.3 |
| Cheek | L 68.9, a 7.3, b 31.8, h 77° | L 59.8, a 9.4, b 25.9, h 70° | L 71.0, a 12.7, b 33.2, h 69° |
| Ear | L 71.4, a 10.1, b 28.2, h 70° | L 62.9, a 15.6, b 25.4, h 58° | L 73.7, a 14.5, b 31.5, h 65° |
| Hair | L 4.5 | L 15.7 | L 4.5 |

Skin in the 1.51 JPEG is 7–12° yellower than the colorimetric control. Because CC0 cancels, the shift comes from the tone stages. The 1.51 build applies CC1 (ProPhoto → sRGB) before the per-channel DG table (`M10R_COLORORDER1A`, labelled a photographic hypothesis without ASIC routing proof). The v2.47 firmware trace (`M10R_v247_cc1_jpeg_handoff_closure.txt` on `m10r-render1o-cc1on1a`) describes the opposite order: working RGB → tone and DG → CC1 → output. Building with `-Pm10rColorOrder1A=false` restores that order and brings skin hue to 65–69°. This audit does not change the default: no reference comparison yet decides the order, and the same flag also feeds metering and preview.

## Tone

High contrast halves the tone gain in deep shadows. Hair fell to L\* 4.5 against 15.7 in the control, and the wall behind to 7 against 20. Standard contrast raises hair only to L\* 5.7, so the deep toe belongs to the Leica table. High is the wrong choice for dim indoor portraits.

## Noise and sharpening

This is the main visible defect.

- **Underexposed RAW.** The brightest pixel was 604 of 1023 (0.83 stop of unused headroom). The mean signal was about 65 codes above black. Measured single-frame SNR in the half-resolution green channel was 13–20 in the midtones.
- **No noise reduction.** The path has none (`amazeRawNoiseCorrectionEnabled=false`). In flat regions of the saved JPEG, luma noise is 4–8 codes and blue/yellow chroma noise is 2.5–4 codes. Blue receives 2.9× gain under the lamp.
- **Edge pass tuned for a clean sensor.** DETAIL3D applies the M10-R edge pass with a fixed coring of 450/16383. That threshold assumes M10-R full-frame noise. The single phone frame exceeds it in ordinary skin, and 1.73 M of 12.6 M pixels were changed, many of them noise peaks. The result is the sandy skin texture and colour speckle.

[DETAIL4A](../experiments/detail4a/README.md) addresses this without changing the Leica edge arithmetic.

## Not tested here

- No M10-R reference exists for this scene.
- Real M10-R JPEG references are needed to judge the CC1 order and the target appearance of skin.
- The selector's failure at EV100 2.77 is part of the open dim-exposure work in [DIM_WB.md](../experiments/wb-scene-inputs/DIM_WB.md).
