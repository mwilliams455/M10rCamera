# Measuring the M10-R input colour conversion

Android's `M10RNativeRenderer.prepareColour` builds `srcToTargetCamera` from the physical camera's calibrated transform and the selected scene white. For a column vector of demosaiced, unbalanced linear phone RGB, the predicted M10-R RGB is

```text
M10R_ColorMatrix(scene_K) × Bradford(D50 → scene white) × sourceSensorToXYZD50 × phone_RGB
```

The capture's source transform includes the phone's forward calibration. Target-channel clipping (CA9) comes between this prediction and the recovered target-to-working matrix (CC0). For a pixel within the clipping bounds, the two matrices can be multiplied and compared directly with the phone's transformation into the same working space.

## Prediction accuracy on measured RAW

The M10-R prediction differed across cameras viewing the same objects. The test used three October 18 Xiaomi 15 Ultra lens-switch sequences. Green-channel measurements determined alignment and patch admission. Ten of 14 pairs passed, with 184 patch comparisons reserved for scoring. Nine accepted pairs used the 11.5 mm telephoto and one used the ultrawide as the second camera. Some pairs share frames. The data represent three scenes.

The calibration experiment kept each capture's original physical sensor neutral. It fitted the main camera's existing per-stream calibration method on two sequences at a time, excluded the entire sequence being scored, and reran the app's source calibration, scene-white calculation and target matrix. The secondary camera kept its own calibration. The fit used recorded white estimates from the other scenes. The scores used registered, black-subtracted RAW patch measurements. Red/green and blue/green ratios remove an exposure multiplier. For each patch, take the larger absolute red/green or blue/green log-ratio error in stops. Take the median within each pair, then the median across pairs.

| Primary test, 10 pairs | Current transform | Source calibration fitted on the other scenes |
| --- | ---: | ---: |
| Disagreement between the two predicted M10-R RAW colours | 0.669 | 0.196 |
| Error predicting the secondary camera's physically recorded RAW | 0.582 | 0.179 |
| M10-R colour disagreement after dividing by each prediction's own white | 0.124 | 0.130 |

All ten pairs improved on the first measure. One pair still differed by 0.608 stop after calibration. Swapping the alignment and scoring cells gave 0.669 → 0.196 stop. Fixing the optical scale gave 0.669 → 0.197 stop on nine pairs. The primary test's improvement came chiefly from putting the cameras' predicted whites closer together. The measurements also include effects such as framing differences, noise and lens shading.

On the separate 1.52 Standard portrait, the sidecar identified the registered main-camera profile. The WB solver returned `NO_CANDIDATE`, and the photo path used its baseline source calibration. Applying the registered profile offline while preserving the physical neutral changed the cheek's predicted M10-R RAW ratios (R/G, B/G) from **(0.534, 0.280) to (0.727, 0.321)**. With the corresponding target gains and CC0, the final cheek average moved from **(121.22, 86.17, 51.43) to (121.30, 86.35, 51.67)**. This test isolates a source-calibration error relative to the other lenses. Absolute M10-R skin colour remains unmeasured on this capture.

The fixture contains the measured patch ratios for both cameras, source JSON hashes, original matrices and scene-held-out matrices produced by a Java replay of the app. The unadjusted Java matrices agreed with the transform reconstructed from each capture's saved inputs to within 2 × 10⁻¹². Alignment follows `experiments/wb-scene-inputs/raw-transfer-check/check_patch_transfer.py` at full precision. Source scales come from `experiments/wb-scene-inputs/fit_peer_profile.py` and `peer_sequences.json`. For each held-out main capture, divide each row of its two CameraCalibration matrices by the corresponding fitted channel scale, keep its selected physical neutral, and rerun `buildSourceModel` and `prepareColour`.

```sh
python3 score_raw_prediction.py benchmark lens_switch_chromaticities.json
python3 score_raw_prediction.py paired phone-capture.json matched-patches.csv
```

For a genuine M10-R comparison, supply the physical phone and Leica linear RAW means for corresponding unclipped areas captured in the same light. The CSV header is `source_r,source_g,source_b,reference_r,reference_g,reference_b`. Use black-subtracted, white-level-normalised channels before white balance. The second command tests the phone prediction directly against measured Leica RAW. For a second phone, `--reference-sidecar` projects the prediction into that camera's sensor coordinates before comparing it with its measurements. A common transform applied to both phones cancels from that peer test, so even perfect inter-phone agreement cannot establish absolute Leica colour.

## Does the M10-R matrix cancel?

Across 55 archived capture JSONs with recovered CC0 active, the relative matrix difference was **0.040% to 0.176%, median 0.109%**. This measures the coefficient difference before tone and output rendering. For each capture the measure was

```text
norm(CC0 × srcToTargetCamera − PCS × sourceSensorToXYZD50) / norm(PCS × sourceSensorToXYZD50)
```

Here `norm` is the Frobenius norm and `PCS` maps D50 XYZ into the renderer's linear working space. The small difference supports near-cancellation in the unclipped linear stage. Target clipping and subsequent colour, tone and encoding operations can still affect the photograph.

## Same-RAW test on 1.52 Standard

The Xiaomi 15 Ultra capture used physical camera 2, ISO 400, the recorded camera white and the Standard contrast table. The replay used the original AMaZE interior, OpenCV edge-aware border and 1.52 DETAIL4A processing. The following patch means are in RGB channel order.

| Measurement on the same 18,450 cheek pixels | Red | Green | Blue |
| --- | ---: | ---: | ---: |
| Physical camera RGB, linear | 0.06208 | 0.06932 | 0.01614 |
| Predicted M10-R RGB before CA9, linear | 0.03698 | 0.06925 | 0.01942 |
| After CA9 and CC0, linear working space | 0.08797 | 0.06990 | 0.03777 |
| Direct physical camera conversion, same working space | 0.08804 | 0.06992 | 0.03779 |
| Phone's saved JPEG, 8-bit | 121.18 | 86.19 | 51.36 |
| Current transform, 8-bit replay | 121.22 | 86.17 | 51.43 |
| White-matched inverse ColorMatrix control, 8-bit replay | 118.80 | 86.36 | 22.65 |

The neutral mapped through the current matrix agreed with the separately recorded synthetic M10-R neutral to within 0.000058 per channel after green normalisation. Full-frame upper-clipping counts matched the phone exactly at 40,124 red, 65,114 green and 65,384 blue. These represent 66,551 distinct pixels, all in the television area. No cheek pixels hit either the lower or the upper limit.

The control used the inverse of the interpolated physical-camera calibration and ColorMatrix product to estimate scene XYZ. It mapped the recorded phone neutral to exactly the current target RGB, using the same M10-R profile, target gains, renderer and settings. The colour of the cheek moved visibly towards yellow. This shows sensitivity to the upstream calibration while holding white balance fixed. An independent observation of the same colours by an M10-R is needed to measure which prediction is closer.

## Repeat on another capture

The probe uses the transform, illuminant and gains in the capture's JSON. The optional control uses the physical camera's own calibration, including any per-stream scale applied for that shot. The archived set includes a capture with the per-stream scale active. The full-frame pixel-count and saved-JPEG comparison above was run on the 15 Ultra capture.

```sh
python3 inspect_source_to_target.py CAPTURE.json --compare-color-matrix \
  --rgb 0.06207517 0.06931566 0.01614105
```

`--rgb` accepts a linear source triplet after black subtraction, white-level normalisation, lens shading and demosaic, with the temporary AMaZE storage scale removed. Repeat the option for more samples. Add `--rgb16 sensor_rgb16.npy` to count clipping on the exact reconstructed uint16 RGB plane, in sensor orientation with storage scaling still applied. The command exits with status 1 if channel counts differ from the capture.
