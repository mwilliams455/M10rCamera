# Whole-frame M10-R daylight white balance

One genuine sky-dominated M10-R photograph exposed a bug in the Android diagnostic solver. The camera wrote 6,968 K in its MakerNote and gains equivalent to 949 / 256 / 346 in its DNG as-shot neutral. The port had treated the daylight calibration endpoint of 6,504 K as the highest allowable scene white. The fifth development patch lets a measured daylight white extend beyond that endpoint while keeping the Leica colour matrix at D65.

## Sky reference

L1001465.DNG shows a dark wire structure silhouetted against pale blue sky. The source is the existing MFMTAP2Q collection, firmware 10.20.27.20. EXIF WhiteBalance is Auto. The Kelvin value comes directly from MakerNote tag 0x035b, independently of the calculated white. The current renderer reconstructs 6,967.51 K from the recorded gains. The replay uses 352 pooled regions from the DNG's stored still-image statistics. The live AWB grid was unavailable. [MakerNote field definition](https://github.com/exiftool/exiftool/blob/master/lib/Image/ExifTool/Panasonic.pm)

| Replay using the same scene | IR input | Brightness input | Selected R / G / B | Worst channel error | Weight from measured means / total |
|---|---:|---:|---|---:|---:|
| Leica-recorded controls and camera calibration | 1167 | 881 | 949 / 256 / 346 | 0.0000 stop | 136 / 137 |
| Port exposure estimate and shared target calibration | 256 | 1047 | 949 / 256 / 344 | 0.0084 stop | 142 / 142 |
| Exposure fit with the sky scene removed from training | 256 | 1076 | 949 / 256 / 344 | 0.0084 stop | 142 / 142 |

The selector assigned 346 regions to daylight class 3 and rejected six at the brightness gate. With the delivered settings of f/2, ISO 160 and 1/180 s, the revised Android calculation returned a 7,028 K candidate on these native Leica statistics. Both profile searches converged. The previous Android code returned OUTSIDE_PROFILE_INTERVAL on the first pass. Feeding the sky case through the Android adapter used the Leica source profile to isolate the solver from cross-sensor conversion. It was a host replay.

The 15 Ultra tree had strong blue sky above bare branches and low sun. Under its own exposure estimate, only one region fell in any included class and that region had zero final weight. The two pictures depict different scenes, were taken under different light and had different exposures. The camera-recorded 6,968 K applies only to L1001465.DNG.

## Foliage and garden photographs

The six full frames below were selected by inspecting their image contents before scoring. Sample 01 contains flowers and a garden statue. Sample 04 contains branches and foliage. Samples 05 through 08 show foliage around a statue from different positions. They come from a single M10-R and several share a setting. Each original metadata record identifies the M10-R and Auto WB. The port used anchors from another M10-R, the exposure estimate and its fixed IR input of 256. Error is the larger red or blue absolute log2 gain ratio, relative to the original camera's white. [Original public sample collection](https://www.photographyblog.com/reviews/leica_m10_r_review)

| Photograph | Camera WB | Camera R / G / B | Port R / G / B | Worst channel error |
|---|---:|---|---|---:|
| 01 | 5,668 K | 897 / 256 / 390 | 840 / 256 / 422 | 0.114 stop |
| 04 | 5,325 K | 885 / 256 / 412 | 862 / 256 / 412 | 0.038 stop |
| 05 | 5,713 K | 897 / 256 / 387 | 780 / 256 / 464 | 0.262 stop |
| 06 | 5,792 K | 910 / 256 / 387 | 840 / 256 / 431 | 0.155 stop |
| 07 | 6,186 K | 949 / 256 / 378 | 829 / 256 / 442 | 0.226 stop |
| 08 | 6,105 K | 936 / 256 / 378 | 862 / 256 / 409 | 0.119 stop |

All six received weight from measured scene colours. The median error was 0.137 stop. No complete Auto WB scene in this seven-frame comparison reproduced the unoccupied-class behaviour seen on the phone tree. A separate RawDB garden frame from a third source had EXIF WhiteBalance=1 (manual) and was excluded from scoring.

**What still affects foliage.** Swapping only the shared target calibration for the photographed body's calibration changed the median from 0.137 to 0.140 stop. Changing only IR to 2898 changed it to 0.107 stop. Changing both reduced it to 0.051 stop, with a worst case of 0.149 stop. An IR input of 2955 produced the same results in this test. These two inputs were recorded on samples 01 and 03. The original private IR input for each of the other tested photographs is unknown. On sample 01, using both of its recorded controls and its own calibration reproduced all recorded gains exactly. These are sensitivity checks. They do not establish a shared phone IR constant.

## Android and compatibility

The 128-step A–D65 grid retains its spacing. An additional 14 steps in reciprocal temperature cover D65 to D75, 7,504 K. D75 is a diagnostic limit chosen for this revision. Above D65 the target matrix stays at its calibrated endpoint. A source with a farther daylight endpoint can still interpolate its own matrices. Source matrices also clamp to their own calibrated endpoints. The algorithm retains the measured-weight requirement for a candidate, dual-start agreement and bounded iteration. The separate illustrative bright-exposure comparison continues to identify prior-only results.

For an above-D65 candidate, the capture sidecar records the actual target Kelvin, targetMatrixEndpoint=D65, and the signed temperatureIndex. profileIndex128 remains zero at D65. Negative entries in profilePaths describe the extra daylight steps. Captures with an earlier in-range solution keep their previous indices.

Across 37 archived 15 Ultra sidecars, 35 retained their entire previous diagnostic output. Two timestamp-matched historical 11.5 mm telephoto sidecars, dated 18 October at 11:08:06 and 11:08:18, previously failed the temperature check. Both now return 936 / 256 / 352 at 6,704 K with 138 of 138 weight units from measured means. Their camera-selected sensor neutrals were within 0.054 stop of the diagnostic source neutral on either channel. There is no simultaneous M10-R reference for them. The November tree remains prior-only and the indoor comparison retains its earlier result.

The new endpoint and grid tests, previous host unit checks, 18 existing phone replay comparisons and 117 intermediate stage checks passed. All five experiment patches applied in order to the checkpoint sources. Android packaging, installation and live-device tests are outstanding. The patch changes capture diagnostics only. Phone Auto WB still supplies saved DNGs and JPEGs.

## Reproduction

The first four arguments to the verifier match [the existing calibration replay](CALIBRATION.md). The fifth is M10R_MFMTAP2Q_Ceiling_Corpus_And_Capture_Taps_20261018.zip. The optional manual check uses M10R_MFMGAIN2N_Gain_Metadata_Evidence_20261018.zip. The program checks the sky metadata, stored-statistics hashes, fixture hashes and camera-recorded as-shot gains before scoring. The optional sky packet contains the port inputs for the 352-cell sky replay.

```sh
python verify_whole_frame_wb.py EVIDENCE_DIR OVERLAY_DIR REPLAY_INPUTS_ZIP VALIDATION_ZIP \
    MFMTAP2Q_ZIP --manual-check MFMGAIN2N_ZIP --foliage-controls --sky-packet sky-port.bin
```
