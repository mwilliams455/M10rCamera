# White balance with an unknown external light-sensor reading

The sixth Android experiment computes a white balance when the phone has no calibrated equivalent of the M10-R external IR reading. It preserves the five earlier comparisons and stores its own result in `irRangeTrial` in the capture sidecar. Saved DNGs and JPEGs still use phone Auto WB. All results below are host replays.

## Selection

The Leica selector uses signed brightness minus IR to adjust its class weights. For the recovered configuration, every possible 16-bit IR input maps to one of 106 integer effects at nonnegative brightness. Below zero brightness the recovered integer expression yields one effect. These are possible effects, without any assumption about how frequently a camera encounters them.

At each step of the colour-profile search, the new calculation classifies that physical camera's transformed RAW grid once. It reuses the resulting class statistics and evaluates the final weights, coordinates and gains for every distinct effect. A profile qualifies only when all effects produce positive gains with weight from measured class means. Among the attainable outputs the solver chooses the one whose worst channel-wise gain ratio to any other output is smallest. The fixed-input selection wins an exact tie if it is one of the minimizers. Otherwise the first minimizing effect in numerical order wins. Both existing starting profiles must converge to the same index under this rule. This gives one reproducible diagnostic with no additional camera-model constants.

The sidecar reports the number of control states. For a qualified white it includes the chosen effect and the largest channel gain span in stops at the converged profile. For a support failure it records the failed profile index and how many effects produced a measured white there. The span describes that one profile. Other failures such as a profile cycle keep their original distinction. A bright-exposure diagnostic carries an explicit extrapolation label. The original sidecar fields remain available for A/B replay.

## Camera-recorded white balance

The reference is the Auto WB as-shot neutral from each original M10-R photograph. The metric is the larger absolute red or blue gain error in stops. This test uses the same shared target-camera calibration, estimated exposure input and stored grid for both methods. The six foliage photographs are from one body and several views of the same garden. The remaining 16 photographs include an ISO series of the same scene. These figures describe this collection.

| Garden frame | Fixed IR | Across IR |
|---|---:|---:|
| 01 | 0.114 | 0.095 |
| 04 | 0.038 | 0.038 |
| 05 | 0.262 | 0.221 |
| 06 | 0.155 | 0.097 |
| 07 | 0.226 | 0.176 |
| 08 | 0.119 | 0.101 |
| Median | 0.137 | 0.099 |

Five improved and one was unchanged. Median and worst error on the other 16 frames remained 0.015 and 0.109 stop. The genuine 6,968 K sky still returned 949 / 256 / 344 against the camera's 949 / 256 / 346. On garden frame 05 even selecting the most accurate IR effect with knowledge of the recorded white left 0.221 stop of error at this brightness and calibration. Fixing the IR input alone cannot explain the remaining mismatch there.

## Xiaomi 15 Ultra

Of the 37 timestamp-matched historical sidecars, 28 had an exposure eligible for one of the two trials. Ten produced a candidate, nine had no measured white at any IR effect at the failed search step, seven depended on IR for measured support, one exceeded the target temperature interval and one cycled. The other nine had no applicable exposure trial. Removing the additional diagnostic reproduced the full previous JSON for all 37. There was no corresponding Leica exposure of these phone scenes.

The outdoor tree had no measured white at the first profile for any of the 106 effects. On the mixed-light indoor photograph, 32 effects supplied a measured white at the first profile. A separate replay holding each effect constant throughout both profile searches found 74 with missing support, four cycles and 28 converged whites. Of those 28, 26 returned 3,901 K, one 3,796 K and one 3,811 K. These counts enumerate discrete effects and have no probability interpretation.

Rendering the three distinct candidates on the same indoor DNG with identical exposure, tone and detail retained a green shift in the doorframe patch. Its median sRGB was (146, 188, 177) at 3,901 K, (138, 188, 173) at 3,796 K and (140, 188, 175) at 3,811 K. The phone's original WB in the same renderer gave (174, 185, 186). The paint and mixed light make this a relative comparison. At the converged 3,901 K profile, measured colour weight came from classes 12 and 13 (24 and 13 regions respectively). The six grid cells intersecting the sampled doorframe belonged to class 7, which had zero final weight. The new diagnostic declines an indoor candidate under the full-range requirement.

The remaining work centres on how mixed-light phone RAW colours map into weighted Leica classes and why the shared calibration leaves a garden gain error. Live Android runtime, timing and appearance remain unverified.

## Reproduce the target-camera comparison

Apply all six patches from the experiment README to the assembled project. The command takes the same evidence and fixture inputs as the prior calibration verifier.

```sh
python verify_ir_range.py EVIDENCE_DIR PATCHED_APP_DIR REPLAY_INPUTS_ZIP VALIDATION_ZIP
```

The verifier checks fixture hashes and reference gains. For each reachable effect, it reruns the entire selector and compares the gained output and weights to the cached suffix. It independently checks the minimax choice against every pair of outputs. All 2,227 per-effect comparisons passed on the 22 captures. The existing regression suite retained its 18 phone replay comparisons and 117 stage checks.
