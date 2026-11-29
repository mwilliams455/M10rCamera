# Source-camera calibration from lens-switch sequences

The seventh development patch adds a camera-specific input calibration to the existing M10-R white-balance experiment. An exact delivered-stream match selects the calibration. The same Leica classifier and external-IR range solver operate on each supported source. Only the 15 Ultra main camera's recorded 4096 × 3072 binned stream has a trial profile today. The Android capture path writes the alternative white to its sidecar. The photographs reported here were rendered offline.

## What changed in the two November photographs

| Same-RAW measurement | Phone Auto WB | Previous experimental white | New source profile |
|---|---|---|---|
| Upper sky, median sRGB | 78, 139, 186 | 0, 144, 173 | 84, 139, 185 |
| Sunlit grass | 133, 135, 42 | 87, 140, 20 | 138, 135, 39 |
| Indoor doorframe | 174, 185, 186 | 146, 188, 177 | 178, 185, 187 |
| Hallway face | 126, 87, 63 | 107, 90, 54 | 130, 86, 64 |

Each row uses the same Standard contrast, exposure, demosaic, tone and detail. The earlier outdoor comparison was an illustrative white based on stored class coordinates. The earlier indoor comparison was the 3,901 K fixed-IR candidate.

With the new source calibration, the tree frame placed 19 regions in Leica class 2 and 50 in class 3. Their measured colours supplied all 32 final weight units. The earlier outdoor comparison put zero regions in those classes. The indoor frame placed the six cells intersecting the doorframe patch in weighted classes 10 and 14. Previously all six fell in unweighted class 7. The indoor frame received 49 of 60 weight units from classes with measured means.

Both starting profiles agreed. The tree produced 897 / 256 / 368 at 6,050 K. The room produced 630 / 256 / 500 at 3,511 K. The outdoor exposure still uses the explicitly labelled brightness extrapolation. The solver reads the photographic RAW grid, delivered exposure and the fitted profile. It has no input for the November phone Auto WB. These are internal target-camera temperature estimates. Neither November frame has a simultaneous M10-R reference.

## Why examine the source calibration

In 26 archived 15 Ultra main-camera captures, the source neutrals reconstructed through their reported matrices had a signed green displacement of roughly +0.020 to +0.036 in CIE 1960 uv, measured against the app's temperature locus. Nine 11.5 mm telephoto captures ranged from −0.004 to +0.002. Across the 22 genuine Leica reference whites, the corresponding approximate range was −0.002 to +0.006. This separation prompted a cross-camera test. The band itself was not used to fit the shipped experimental profile. A tint difference can also reflect the illumination, framing or each physical camera's choice of white.

Three October 18 sequences had main-camera and 11.5 mm exposures taken seconds apart. There were six main-camera and five telephoto records. For each pairing, the telephoto's reported white was reconstructed in XYZ and projected through the main camera's source matrices. Dividing the projected RGB neutral by the main-camera neutral gives red and blue response ratios relative to green. The fit gives equal weight to each sequence and averages in log space. It uses the peer's reported white as the reference for that sequence. There was no measured illuminant or registered pair of views.

| Sequence (capture time) | Red scale | Blue scale | Held-out median uv distance, original → fitted |
|---|---:|---:|---:|
| 11:07–11:08 | 1.602 | 1.102 | 0.0367 → 0.0163 |
| 11:38–11:39 | 1.377 | 1.185 | 0.0318 → 0.0082 |
| 20:42 | 1.395 | 1.276 | 0.0341 → 0.0072 |

The fitted R / G / B scales were 1.454664 / 1 / 1.185466. At 11:07 the colour distance improved while the main-camera temperature moved farther from the telephoto. When each sequence was dropped in turn and the two November photos were processed, two fits still converged on both photos. Removing the 11:07 sequence made both searches cycle. This sensitivity and the small number of scenes limit the calibration to an experiment.

## Source basis and scope

The correction divides each row of the individual-camera calibration matrices by the fitted scale for its source channel. It leaves the nominal source colour matrices and Leica calibration unchanged. This is equivalent to scaling the RGB input before the existing source-to-Leica conversion. Inverting the resulting mapping returns a neutral in the original physical sensor coordinates.

The offline JPEGs use that physical neutral and the adjusted source calibration throughout the renderer. The actual target gains reconstructed by the renderer were 898 / 256 / 368 outdoors and 630 / 256 / 500 indoors. Retaining the old source calibration with the new physical neutrals would reconstruct 1,330 / 256 / 431 and 911 / 256 / 597 respectively. A future on-device image-producing path needs to carry both values together. Saved Android JPEGs and DNGs currently use their existing white-balance path.

The optional profile registry is keyed by the complete delivered-stream identity and checked against the RAW sampler's physical fingerprint. The caller verifies the photographic timestamp and source exposure binding. Cropped or different-sized RAW inputs cannot reuse the full-frame calibration. A missing entry leaves the baseline diagnostic intact. The 15 Ultra's telephoto, ultrawide and higher-resolution stream inherit no main-camera coefficients. The calibration tool accepts a source's own single or dual illuminant profile.

## Verification

Run the following from the experiment directory with Python and NumPy. The fixture contains eleven metadata extracts and their original SHA-256 hashes. The optional capture directory checks the extracts against original sidecars. The registry lives under `app/src/main/assets/m10r_wbselector3y` in the patched project.

```sh
python fit_peer_profile.py peer_sequences.json --capture-dir CAPTURE_DIR --check-registry PEER_STREAM_PROFILES_JSON
```

All seven patches applied in order to the checkpoint sources. The Java host ran the asset lookup, source binding, profile correction and both real candidate solves. Independently scaling the RAW inputs and inverting the scale reproduced both paths, gains and physical neutrals. The 37 previous sidecar comparisons matched, and the existing 22 native-camera replays retained their scores over 2,227 IR comparisons. The 18 phone regression checks and 117 intermediate stage checks passed. Android packaging, installation and on-device photo validation are outstanding.
