# Calibrating the M10-R white-balance selector

The earlier Android trial used the camera firmware's initializer record as its target calibration. Its two red-to-green anchor ratios are approximately 0.470 and 0.704. In the two real M10-R exports those ratios are 0.33–0.34 and 0.50–0.51. The selector uses these anchors both to classify colours and to turn the selected coordinates into gains.

The development patch uses the recorded calibration from public DNG body A. Every input camera supplies its own matrices and black and white levels. The existing exposure trial and its baseline remain available for comparisons. The new calculation writes to the capture sidecar under `m10rWbSelector3Y.targetCalibrationTrial`. Applying this candidate to a JPEG, capture request or DNG requires a separate change.

## Reference results

All gain errors are the larger of the red and blue absolute log₂ gain ratios to the camera's recorded Auto WB, with green normalized. The native live AWB grids are unavailable. The 12 public DNGs use pooled still statistics. The Photography Blog captures use pooled pre-WB pixels sampled from their DNGs. Body A supplied 12 of the prior 14 reference frames. Body B supplied the other two, plus the eight additional frames. Those eight were held out from the brightness fit. Their own private brightness controls were unavailable.

| Comparisons with identical grids and controls | Frames | Initializer, median / worst | Body A anchors, median / worst |
|---|---:|---:|---:|
| Prior M10-R files, camera-recorded controls | 14 | 0.149 / 0.591 | 0.007 / 0.109 stop |
| Additional files from body B, fixed controls | 8 | 0.418 / 0.507 | 0.220 / 0.358 stop |
| Additional files from body B inside the exposure model’s range, estimated ExtBv | 6 | 0.436 / 0.522 | 0.137 / 0.262 stop |

The last two rows give the cross-body check. The photographs come from a single additional sample set. Some scenes yield similar recorded whites, so this sample gives limited coverage of different illuminants. These comparisons test anchor choice on real camera data. They do not measure the accuracy of a phone's estimate under the same light.

## Shared Android calculation

The trial normalizes each canonical RAW channel to the documented 15,000-code reference white using the physical camera's delivered white and its respective CFA phase black level. It combines the two normalized green channels. It uses the own-camera exposure estimate only when bound to the physical RAW and within the fitted range. The second selector control stays fixed at 256. The project has yet to establish an Android equivalent for this input.

The input transform interpolates the delivered camera calibration/color-matrix products between D65 and A. It interpolates the two Leica target matrices at the same reciprocal-temperature fraction. Two independent starting assumptions, indices 32 and 96 on a 0–128 grid, each have eight steps to settle on the same index. Each pass runs the selector, requires a nonzero final weight from classes using measured coordinates, then obtains the next index from the renderer's target-white calculation. The solver returns a candidate only when both starts agree. Other outcomes record the reason. Convergence tests internal agreement. It gives no independent neutral reference for the scene.

## Same-RAW phone comparison

Both original 15 Ultra DNGs reproduced every one of the 1,408 recorded pre-WB channel sums per photograph. The replay also tested the per-pixel gain maps embedded in each DNG. In the outdoor test, using the full gain map produced a supported daylight solution under the fixed-control experiment. Indoors the same full-map rule cycled between two profiles. The Android patch uses the black-subtracted grid before lens shading for this trial. The daylight exposure was above the trained exposure range and the Android path declined it.

Indoors the two starts agreed at index 67. The target gains were [728, 256, 541], giving an estimated target white of 3,901 K and a phone-space neutral of [0.60424, 1, 0.45775]. Twelve of 15 final weight units came from classes using measured coordinates. As a one-variable check, at the fixed incandescent endpoint and scale 16, substituting body A’s anchors changed gains from [630, 256, 434] to [728, 256, 537]. Most of the gain change was already present at the fixed endpoint.

| Same patch, median 8-bit sRGB at Standard contrast | Phone Auto WB | Prior exposure candidate | New candidate |
|---|---|---|---|
| Hallway face | 126, 87, 63 | 91, 92, 27 | 107, 90, 54 |
| Doorframe | 174, 185, 186 | 119, 191, 140 | 146, 188, 177 |
| Window-side arm | 190, 185, 199 | 144, 190, 164 | 169, 187, 192 |

All three columns use the same DNG, exposure, demosaic, Standard tone and detail path. The cast diminished and remains visible. The room contained mixed lighting and has no measured white or physical M10-R comparison.

## Coverage

| 15 Ultra physical focal length | Captures | Candidates | Other results |
|---|---:|---:|---|
| 8.72 mm main | 26 | 7 | 8 outside exposure range, 8 without measured colour weight, 2 cycles, 1 disagreement |
| 11.5 mm telephoto | 9 | 6 | 3 outside the supported colour-temperature interval |
| 25.1 mm telephoto | 1 | 0 | Outside exposure range |
| 2.13 mm ultrawide | 1 | 0 | Outside exposure range |

The two current captures used the complete source-result binding. Thirty-five older recordings supplied timestamp-matched photographic RAW grids, delivered exposure fields and their own camera matrices for **offline** replay. Their app versions predate the full physical-result binding. These counts measure when the algorithm produced a white, separately from whether the white was accurate. A second phone model and in-range ultrawide/long-telephoto tests remain outstanding.

The Android Java calculation and an independent grid replay agreed on all 27 in-range paths, including disagreements and cycles, and on the accepted gains and source neutrals. Ten out-of-range captures were declined. Synthetic tests covered all four Bayer layouts, unequal phase black levels, and 10-, 12- and 14-bit white levels. The previous 18 phone checks and 117 intermediate hashes passed. Testing used a host JVM. Android packaging, on-device timing, and real-time capture behaviour remain unverified.

## Reproduce

Apply `exposure-trial.patch` and then `reference-calibration.patch` from a clean, assembled CONTRAST4B app. Both patches were applied in sequence and their resulting files verified. From the assembled app, the relevant Android unit tests are:

```sh
./gradlew -Pm10rDetail3D=true :app:testDebugUnitTest --tests '*M10RWb*TrialTest'
```

For the native-camera comparison, run `verify_reference_calibration.py` from this directory with Python 3.10+, NumPy and a JDK. The inputs are the extracted `M10R_12MP_WB_Replay_Evidence_20261129.zip`, the CONTRAST4B overlay, `M10R_RENDERER_REF1A_Replay_Inputs_20261017.zip`, and `M10R_RENDERER_REF1A_Reference_Validation_20261017.zip`, in that order.
