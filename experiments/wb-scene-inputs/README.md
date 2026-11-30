# M10-R white balance from the delivered RAW exposure

Version 1.51 uses the physical camera’s own Camera2 matrices for every eligible RAW stream. Model registration is optional. [Portable camera path and test build](PORTABLE_WB.md).

Version 1.50 fixes dim indoor captures that fell back to the phone’s white balance on 1.49. [Indoor RAW validation and 1.50 build](DIM_WB.md).

Version 1.49 first applied the M10-R Auto WB experiment to saved photographs. On the registered 15 Ultra main-camera RAW stream, a converged selection controls the JPEG and the physical-camera profile in its sibling DNG. The sidecar records the decision and any fallback. [Build, verification and phone test](PHOTO_WB.md).

The first seven patches developed and tested the selection as a diagnostic. The eighth patch connects it to the renderer. The ninth fixes the dim exposure and warm iteration boundary. The tenth enables the common Camera2 path for unregistered streams. [Source calibration](PEER_STREAM.md) · [Foliage and indoor results](IR_RANGE.md) · [Whole-frame daylight](WHOLE_FRAME_WB.md) · [Sensor transfer](SENSOR_TRANSFER.md) · [Daylight comparison](DAYLIGHT.md) · [Calibration](CALIBRATION.md)

## Apply to the app

Start with the assembled CONTRAST4B application at commit `08734318b6421a4f99dae1763e7a3c7e81fb1964`. Follow the assembly instructions in `checkpoints/contrast4b/README.md`. From that assembled PhotonCamera directory, use the following commands. Replace the path to the experiment with its absolute path in this repository.

```sh
git apply --check /path/to/M10rCamera/experiments/wb-scene-inputs/exposure-trial.patch
git apply /path/to/M10rCamera/experiments/wb-scene-inputs/exposure-trial.patch
git apply --check /path/to/M10rCamera/experiments/wb-scene-inputs/reference-calibration.patch
git apply /path/to/M10rCamera/experiments/wb-scene-inputs/reference-calibration.patch
git apply --check /path/to/M10rCamera/experiments/wb-scene-inputs/daylight-comparison.patch
git apply /path/to/M10rCamera/experiments/wb-scene-inputs/daylight-comparison.patch
git apply --check /path/to/M10rCamera/experiments/wb-scene-inputs/source-profiles.patch
git apply /path/to/M10rCamera/experiments/wb-scene-inputs/source-profiles.patch
git apply --check /path/to/M10rCamera/experiments/wb-scene-inputs/daylight-endpoint.patch
git apply /path/to/M10rCamera/experiments/wb-scene-inputs/daylight-endpoint.patch
git apply --check /path/to/M10rCamera/experiments/wb-scene-inputs/ir-range.patch
git apply /path/to/M10rCamera/experiments/wb-scene-inputs/ir-range.patch
git apply --check /path/to/M10rCamera/experiments/wb-scene-inputs/peer-stream.patch
git apply /path/to/M10rCamera/experiments/wb-scene-inputs/peer-stream.patch
git apply --check /path/to/M10rCamera/experiments/wb-scene-inputs/photo-wb.patch
git apply /path/to/M10rCamera/experiments/wb-scene-inputs/photo-wb.patch
git apply --check /path/to/M10rCamera/experiments/wb-scene-inputs/dim-wb.patch
git apply /path/to/M10rCamera/experiments/wb-scene-inputs/dim-wb.patch
git apply --check /path/to/M10rCamera/experiments/wb-scene-inputs/portable-wb.patch
git apply /path/to/M10rCamera/experiments/wb-scene-inputs/portable-wb.patch
./gradlew -Pm10rDetail3D=true -Pm10rPeerPhotoWb=true :app:assembleDebug
```

## Earlier diagnostic builds

With the photographic feature disabled, the app reads the result already bound to the physical stream and checks the frame number, timestamp and camera identity. Missing delivered settings and exposures outside the reference interval produce an explicit status in `m10rWbSelector3Y.exposureTrial`. Every in-range profile/scale trial records a second set of gains, the inverse source neutral, the weight in classes using measured coordinates, and total final weight. The fixed-input trials remain available in the same sidecar for comparison. Neither branch selects an illuminant, profile or scale for the photograph.

The diagnostic adapter omits cells with finite negative target components at the pinned configuration and zero input black. Those all-zero tuples are rejected by the existing gate. The sidecar records their positions. Nonfinite or overflowing input and an entirely omitted grid fail the affected trial. The original strict conversion remains available to callers.

## Reference check

Fourteen genuine M10-R frames represent nine scene groups across two bodies. The six-frame ISO series counts as one group. Each held-out group was excluded from the fit and the supported EV range for its prediction. Training used simple linear regression over group medians, with the prediction limited to the training controls' range. The as-shot gains were used only for scoring. The input grid substitutes for the original live Leica WB measurements. The score is the largest absolute red or blue gain error in stops after normalizing to green.

| Inputs on the same 12 in-range, held-out frames | Worst gain error |
|---|---:|
| Both controls fixed at 256 | 0.222 stop |
| Estimated ExtBv, IR fixed at 256 | 0.144 stop |
| Both controls as recorded by Leica | 0.109 stop |

Two held-out exposures lay outside their training range. The fitted development model covers EV100 from 2.696 through 11.551. Absolute exposure value is a proxy for the external brightness input. A separate exploratory red/blue RAW ratio fit for IR did not improve the worst error over the exposure-only model across the 14-frame sweep with clipped predictions. The series uses one camera's own calibration for each replay. This sample has no independent third body or matched phone/Leica scene.

To reproduce the table, extract `M10R_12MP_WB_Replay_Evidence_20261129.zip` from the project. Run the script with Python 3.10+ and a JDK with the compiler module.

```sh
python replay_reference.py /path/to/extracted/evidence /path/to/M10rCamera/checkpoints/contrast4b/overlay
```

## Xiaomi 15 Ultra main camera

The outdoor tree was EV100 12.64. The app-side code declined the estimate. Indoors the measured exposure was EV100 5.92, yielding ExtBv 433. Five red-toy regions transformed to negative blue in the daylight profile. Omitting just these five recovered three formerly unavailable trials. Nine previously valid trials retained all 117 saved intermediate hashes. The compiled adapter reproduced the reference gains in all 18 phone checks, comprising twelve fixed and six estimated results.

At the incandescent endpoint and scale 16 the indoor trial returned target gains [630, 256, 434]. Three of five final weight units came from classes using measured coordinates. The table shows median 8-bit sRGB in the same patches on three Standard-contrast re-renders of the original indoor DNG. Exposure, demosaic, tone and detail matched across the renders. The subject was lit by window and hallway light. None of these patches has a measured neutral.

| Patch | Phone Auto WB | Fixed-input candidate | Exposure candidate |
|---|---|---|---|
| Face in hall | 126, 87, 63 | 94, 92, 30 | 91, 92, 27 |
| Doorframe | 174, 185, 186 | 124, 190, 144 | 119, 191, 140 |
| Window-side arm | 190, 185, 199 | 148, 189, 168 | 144, 190, 164 |

A separate sweep held ExtBv at 433 and covered every distinct selector-control output reachable from the reference IR interval (−450 to 2955). The 101 distinct outputs across the two profile endpoints and three scales gave 606 trials. All 22 trials with measured colour weight were at incandescent, scale 16. Across those trials red gain was 0.42–0.50 stop below the phone and blue gain 0.45–0.59 stop below. The phone white is a comparison point. The evidence does not establish the Leica camera's white for this room.

I also tested the conversion from the selected target gains back to the phone white. The fixed-endpoint inverse returned [631, 256, 440] when passed back through the actual renderer, versus the selector’s intended [630, 256, 434]. A numerical inverse corrected the phone neutral to [0.70849, 1, 0.58557] and recovered all three intended gains after quantization. With that corrected neutral the doorframe measured [119, 191, 137] and the face [91, 92, 24]. The cast persisted when the renderer reproduced the exact selected gains. This narrows the next investigation to the RAW grid conversion and calibration anchors that determine which white the selector chooses. Existing captures support that work without a grey card or a reshoot.

The Java regression methods and the complete adapter replay ran on a host JVM with Android's JSON implementation and compile-time Camera2 stubs. The base, patch application, original stage hashes and replay outputs were checked. Android packaging and live-device tests are pending.

