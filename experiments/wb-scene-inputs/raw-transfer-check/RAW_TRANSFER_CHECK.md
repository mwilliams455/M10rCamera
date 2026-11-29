# What build 1.50 establishes about M10-R auto white balance

The app runs the recovered Leica selector. The conversion that supplies it with camera colours has two different sources of evidence. Genuine M10-R captures support the Leica side of the calculation. The 15 Ultra main-camera adjustment came from the phone’s own main and telephoto white estimates in three lens-switch sequences. The earlier ten-scene Leica round trip supplied simulated phone pixels. The research record still lacks a measured phone-to-M10-R comparison of the same colours under the same light.

## Cross-lens RAW check

The new check compares black-subtracted RAW measurements of the same objects. It reads no vendor white-balance estimates. It takes each pair’s nominal field-of-view ratio from the sensor width and focal length, then aligns alternate green-grid cells using translation and scale. It measures colour disagreement on the remaining cells. A pair must have at least six usable cells on either side of the split, log-green correlation of at least 0.75 on each side and a 10th-to-90th-percentile spread of at least 0.4 stop on each side. Near-clipped regions and regions below eight green codes are excluded. Sparse sampling, lens shading, optical distortion and motion remain possible sources of error.

Both variants use the recorded Camera2 matrices. The 1.50 variant additionally uses the shipped red and blue multipliers on the main stream. For each corresponding region the error is the larger absolute difference in log₂(R/G) or log₂(B/G) between the prediction and the comparison lens. The table reports the median region error per pair, then the median across eligible pairs. The 4,500 K matrix interpolation is a common evaluation point. The test also covers 2,856, 3,500, 5,500 and 6,504 K. Those are model inputs rather than measurements of the room lighting.

| Registration method | Pairs scored out of 14 | Camera2 alone | With the 1.50 adjustment |
| --- | ---: | ---: | ---: |
| Alternate cells held out | 10 | 0.490 stop | 0.152 stop |
| Opposite cells held out | 10 | 0.486 stop | 0.123 stop |
| Fixed nominal optical scale | 9 | 0.486 stop | 0.171 stop |

Every scored pair improved at each of the five interpolation settings. Most captures revisit the three scenes that supplied the original vendor-white estimates. They provide a new measurement of colour agreement on familiar scenes. The ultrawide camera did not supply any of the original fit. One evening main/ultrawide comparison passed the primary alignment check, with 44 held-out cells and error falling from 0.431 to 0.130 stop. The other evening main/ultrawide pairing missed the primary alignment threshold. Neither passed with scale fixed, and both passed on the opposite split with scale fitted. The evidence supports improved consistency among these phone lenses. A physical Leica reference is still required to evaluate the accuracy of the predicted Leica sensor colours.

## Indoor portrait from 1.50

The 17:05:42 capture reproduced the shipped target gains of 541/256/585 and a target white of 2,966 K. The replay fixed the exposure metadata, source profile, gain correction, selector and full-frame coordinates. It set RAW channel sums to zero in the excluded area and repeated the complete white-balance calculation, including its search for the profile interpolation point. The empty-frame control returned no candidate.

| Input removed in sensor coordinates | Results |
| --- | --- |
| One quarter at a time | All four settled between 2,944 and 3,038 K. |
| One sixteenth at a time | Fifteen settled between 2,941 and 2,991 K. One entered a repeating profile search and returned no candidate. |

A single quarter of this scene does not explain the warm illuminant estimate that produced the cool/pink result. The comparison render using the phone's recorded white corresponds to about 3,886 K. That is a comparison value. The true Leica Auto WB decision for this scene remains unknown.

## Evidence still needed

A usable external reference would contain physical 15 Ultra and M10-R RAW measurements of the same set of colours under the same illuminant, or independent measured profiles of both complete camera systems with enough data to predict those responses. A repeat shot of the portrait on the phone alone does not supply that reference. The next comparison should score predicted Leica RAW colours and then compare the selector’s gains against the camera’s recorded Auto WB, using scenes excluded from fitting. Each phone and physical RAW mode supplies its own source profile.

[Notebookcheck’s RAW comparison](https://www.notebookcheck.net/We-tested-the-best-smartphone-cameras-Our-verdict-and-RAW-files-for-photo-pros.1057598.0.html) provides stock phone DNGs for four smartphones. [Cobalt’s M10-R report](https://www.cobalt-image.com/spectre-measurements-leica-m10r/) publishes Leica spectral benchmark results. [A 15 Ultra owner’s studio calibration](https://community.adobe.com/questions-680/issue-with-managing-camera-profiles-907760) describes creating chart profiles for two phone apps and shows screenshots. None of these publications supplies a matched 15 Ultra and M10-R RAW pair.

## Replay files

Run `python check_patch_transfer.py DIRECTORY_WITH_CAPTURE_JSON result.json` with NumPy and SciPy. The results file includes the SHA-256 digests of the October 18 source sidecars and all scored and rejected pairings. The portrait probe uses the existing 1.50 Java replay classes, the host CalibrationReplay and Target helpers, the 17:05:42 capture sidecar and the same two selector assets as build 1.50. Its command-line arguments are the sidecar, selector configuration and classification table. The two published result files contain numeric diagnostics only. The Android build was not changed in this investigation.
