# Measuring the M10-R input colour conversion

Android's `M10RNativeRenderer.prepareColour` builds `srcToTargetCamera` from the physical camera's calibrated transform and the selected scene white. For a column vector of demosaiced, unbalanced linear phone RGB, the predicted M10-R RGB is

```text
M10R_ColorMatrix(scene_K) × Bradford(D50 → scene white) × sourceSensorToXYZD50 × phone_RGB
```

The capture's source transform includes the phone's forward calibration. Target-channel clipping (CA9) comes between this prediction and the recovered target-to-working matrix (CC0). For a pixel within the clipping bounds, the two matrices can be multiplied and compared directly with the phone's transformation into the same working space.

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
