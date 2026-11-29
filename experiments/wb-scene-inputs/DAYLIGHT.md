# Daylight white-balance replay

Two genuine Leica M10-R Auto WB photographs from the second reference body were brighter than the range used to fit the exposure model. Both have a source DNG with an as-shot neutral. Neither was used in the exposure fit. The test used the first Leica body's calibration anchors, the original pre-WB sample from each photograph and the previously fitted brightness equation. The other selector control stayed at 256.

| Leica sample | Exposure, EV100 | Camera R/G/B gains | Gains with extended estimate | Error with fixed input | Error at old ceiling | Error with extended estimate |
|---|---:|---|---|---:|---:|---:|
| 10 | 12.49 | 862 / 256 / 399 | 862 / 256 / 390 | 0.0441 | 0.0441 | 0.0329 |
| 04 | 14.97 | 885 / 256 / 412 | 862 / 256 / 412 | 0.1657 | 0.0978 | 0.0380 |

Error is the larger absolute red or blue gain difference, in stops relative to the camera's recorded white. The fixed input was 256, the old ceiling was 1477 and the extended estimates were 1829 and 2354. The extended results received 92 and 61 weight units, respectively, from classes using their measured means. The original brightness-control readings for these two files are unknown. These tests measure the resulting gains. Two files from the same body give limited coverage of bright scenes.

## Outdoor 15 Ultra comparison

The source was the main-camera tree photograph at EV100 12.64. Replaying the original DNG reproduced all 1,408 channel sums in its capture sidecar. In the selected solution, 256 of 352 regions passed the brightness gate. One region matched an included colour class, class 13, which received zero weight. Classes 2 and 3 received one and two weight units respectively, each with zero matching regions. The mix therefore used their stored colour coordinates. Both profile searches settled at index 16 of 128, yielding target gains of 862 / 256 / 381 and a target white of approximately 5,587 K. A blank grid gave a different fallback. Scene classification and exposure influenced the route even though the final colour coordinates came entirely from the stored references.

All 256 regions that passed the brightness gate reached valid coordinates inside the colour table. The table assigned 210 to class 1, 45 to class 7 and one to class 13. The two bright Leica reference photographs placed 293 and 97 regions, respectively, in classes 2 and 3 combined (sample 10 and sample 04). The immediate difference is in the colour classification of the inputs. Differences in scene content and the translation between the sensors remain possible explanations.

The phone's recorded sensor neutral was [0.37305, 1, 0.58398]. The comparison white mapped back to [0.53170, 1, 0.67811]. Passing it through the renderer reproduced the selected target gains exactly. The two renders used the same original DNG, exposure, demosaic, Standard tone and detail settings. The experimental white pushed the sky toward cyan and the grass toward green.

| Median 8-bit sRGB in the same area | Phone Auto WB | Experimental white |
|---|---|---|
| Upper sky | 78 / 139 / 186 | 0 / 144 / 173 |
| Lower sky | 161 / 211 / 235 | 72 / 213 / 224 |
| Sunlit grass | 133 / 135 / 42 | 87 / 140 / 20 |

At the higher brightness estimate, applying the DNG's full lens gain map, its colour component alone, or the spatial green-channel correction alone still produced zero measured colour weight at the starting profiles. The earlier outdoor convergence with lens shading occurred under a fixed brightness input of 256. The physical M10-R's white for this particular scene remains unknown.

## Android behaviour and verification

The new comparison appears within `m10rWbSelector3Y.targetCalibrationTrial.brightComparison` when a bound exposure falls between EV100 12.49185 and 14.96579. It records the profile paths, target gains, illustrative source neutral, gate count, tag histogram and each weighted class's occupancy. The support value identifies whether any selected class used a measured mean, had observations but used stored coordinates, or relied entirely on unoccupied classes. The existing strict candidate calculation and the JPEG and DNG white-balance paths keep their previous behaviour. The comparison can record an unavailable result if its inputs or solve fail.

On the host JVM, all 37 archived capture results reproduced their preceding outputs. Only the current bright outdoor shot received the additional comparison. The two current DNG captures included full physical-camera binding; the other 35 were historical sidecars replayed offline. The independent selector replay matched the new field's weights, classes, gains, both paths and source neutral. The earlier 18 replay comparisons and 117 stage checks also passed. The three patches applied cleanly in sequence. Android packaging and device tests are outstanding.

Run the reference check with Python 3.10+, NumPy and a JDK. The four arguments are the same artifacts listed in [the calibration report](CALIBRATION.md).

```sh
python verify_reference_calibration.py --bright EVIDENCE_DIR OVERLAY_DIR REPLAY_INPUTS_ZIP VALIDATION_ZIP
```
