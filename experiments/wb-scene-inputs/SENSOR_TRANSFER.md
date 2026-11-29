# Sensor-space transfer and daylight evidence

The daylight result on the Xiaomi 15 Ultra can be reproduced with native Leica image data. At the tree capture's estimated brightness, 156 of 640 crops from genuine M10-R photographs gave weight only to unoccupied classes. All 156 produced the tree result of 862 / 256 / 381. The source photographs have real recorded Auto WB gains for the full frames. The crops were created after capture, so they have no independently recorded camera white.

## RAW conversion checks

The original outdoor and indoor phone DNGs reproduced the sidecars' 1,408 black-subtracted channel sums for each frame. Their two illuminant labels, colour matrices, camera calibration matrices, forward matrices and as-shot neutral matched the sidecars. Both files had unit default analog balance. The target colour matrices agreed to rounding precision with the ten Leica DNG metadata records.

The baseline maps native linear sensor RGB through the inverse source XYZ-to-camera matrix and then the Leica XYZ-to-camera matrix. A second implementation used the phone's normalized forward matrix, its reference-neutral gain correction, and Bradford adaptation from D50 back to the hypothesized scene white. The two variants used a nominal A-to-D65 white interpolated in 1960 uv, or the white derived from the phone's recorded neutral. Both mappings reproduced each chosen neutral algebraically. The Android/DNG forward matrix requires a whitepoint for mapping into D50. The app keeps that operation separate from identifying which scene colours should determine the white. [Android CameraCharacteristics](https://developer.android.com/reference/android/hardware/camera2/CameraCharacteristics) · [DNG SDK colour transform](https://android.googlesource.com/platform/external/dng_sdk/+/refs/heads/android14-prebuilt-test/source/dng_color_spec.cpp)

| Same frame, original brightness input | Baseline colour matrix | Forward matrix, nominal white | Forward matrix, recorded white |
|---|---|---|---|
| Outdoor tree | No measured colour weight | No measured colour weight | No measured colour weight |
| Indoor mixed light | Both starts settle at 3,901 K | Profile search cycles | Two starts settle at different indices |

Each outdoor method returned the same illustrative target gains. The inverse mappings back into the phone differ, particularly when the recorded phone white is used. On the baseline outdoor grid, substituting each of nine distinct original Leica IR inputs while holding the brightness and index fixed also produced the same gains and zero measured weight.

## Density and scene content

Dense sampling used all complete Bayer quads within the original 16-pixel border. Each of the 352 grid regions was also divided into 2×2, 4×4 or 8×8 smaller regions. The replay grouped matching subregion positions across the whole frame into valid 22×16 selector inputs. The table uses the highest density at the baseline solution for each photograph.

| 15 Ultra main camera | Smaller regions tested | Regions in any included class | Regions in classes 2 or 3 | Groups with measured weight |
|---|---:|---:|---:|---:|
| Tree, index 16 | 22,528 | 318 | 0 | 0 / 64 |
| Indoor, index 67 | 22,528 | 2,048 | 24 | 64 / 64 |

The phone's recorded outdoor neutral passed a separate flat-field control. A synthetic grid filled with that neutral at 3,000 target green codes landed in class 13 and produced measured weight. A grid filled with either bright Leica reference neutral landed in class 2. On the actual outdoor frame the transformation reached valid table coordinates, but there were insufficient matching regions to supply measured colour.

## Native Leica controls

**Whole scenes.** Ten actual pre-WB Leica grids were converted into simulated 15 Ultra linear RGB by inverting the independently constructed forward-matrix mapping. They were then converted back using the app's colour-matrix route. Six assumed illuminant positions were tested per scene. All cells fit the simulated source headroom. All 60 results retained weight from measured scene colours. Relative to the native grid, the median change in the selected red or blue gain was 0.0094 stop and the largest was 0.0550 stop. At index 16 the two bright scenes reproduced their native selector gains exactly. This is a test of sensitivity to two different profile models on identical scenes. A simultaneous capture by the two physical cameras would also include real spectral response differences.

**Crops.** Each of the ten native frames was split into a fixed 8×8 grid. Each crop supplied a new 22×16 grid directly from its original pre-WB Leica pixels. No phone matrices entered this test. At the original exposure-derived control for each full frame, 104 of 640 crops had zero weight from measured means, including 76 where the weighted mix used only unoccupied classes. At the phone tree's brightness input of 1861 and IR of 256, 156 crops used only unoccupied classes. All 156 gave the same gains as the phone tree. Ten such crops came from bright reference 04; none came from reference 10. The comparison isolates scene selection and brightness from cross-sensor conversion. The hardware choice for the original tree remains unknown.

## Android source profiles

The diagnostic solver previously required the input camera to advertise both A and D65. It now uses a complete single calibration directly, or interpolates between the physical camera's own two profiles in reciprocal temperature. Beyond the endpoints it uses the nearer calibration. The Leica target retains its A/D65 model. The lookup reuses the app's existing Camera2 illuminant-temperature table. An unknown dual calibration temperature, an incomplete advertised second profile, or different matrices at the same nominal temperature produces an explicit reason. Where the original A/D65-only sidecar trials have no matching endpoint, the sidecar can still report a completed source-profile evaluation.

Thirty-seven archived 15 Ultra results retained all previous values and decisions. Twenty-eight entered a source-profile trial and received new metadata. Host tests covered a single D50 calibration, A/D50 in either order, D55/D75, clamping, ambiguous and incomplete metadata, and the original A/D65 path. Two recorded frames exercised those synthetic profile configurations through the integration points. These tests verify code behaviour. A physical handset with those other profile configurations and a new Android build remain untested. The saved JPEG and DNG continue to use the existing white balance.

## Reproduce

Apply the four Android patches in the order given in [the build notes](README.md). For the sensor audit, use Python 3.10+, NumPy, Pillow and a JDK. The first four inputs are the same replay evidence, overlay, fixture and validation archives as in [the preceding calibration check](CALIBRATION.md). Supply the original tree and indoor DNGs next to their matching capture JSON sidecars. The two profile indices below are the prior replay results for those specific files.

```sh
python verify_sensor_transport.py EVIDENCE_DIR OVERLAY_DIR REPLAY_INPUTS_ZIP VALIDATION_ZIP \
    --capture IMG_20261129_121521.dng 16 --capture IMG_20261129_121605.dng 67 --reference-crops
```
