# M10-R Perspective Control

Leica stores the four corners of the intended crop in the photograph. Mapping those points to the output rectangle reproduced three published M10-R corrections with median errors of 0.12–0.20 pixels at 2,000 pixels wide. A portable Java implementation now also predicts those corners from the lens, pitch, roll, orientation and frame aspect. It reproduced all 36 stored corner and scale values from four photographs to their ten recorded decimal places. [Forward calculation, lens limits and phone integration](FORWARD.md)

## What the photographer sees

Perspective Control defaults to Off. When enabled, Live View draws the expected crop over the scene. The JPG contains the corrected image. The DNG retains the full sensor recording, carries instructions for the raw editor and shows a corrected thumbnail in camera review. Leica uses camera attitude and the lens focal length. At extreme angles it may reduce or skip the correction. Leica also documents that the camera's histogram is unavailable while the feature is active. [Leica firmware supplement, pp. 4–6](https://leica-camera.com/sites/default/files/EN_Installation%20Instructions%20M%20FW-UPD%20LPC_0.pdf#page=4)

## Firmware trace

The introduction release (20.20.47.37) and the project's reference release (30.22.23.34) both call the feature Digital Shift Assistant. The following offsets are bytes from the start of the extracted IMG-System section. The evidence file includes section hashes, all field locations and the eight serializer instruction locations. [Evidence](evidence.json)

| Evidence | 20.20.47.37 · section 91 | 30.22.23.34 · section 92 |
| --- | --- | --- |
| Geometry request naming roll, pitch, focal length, orientation and aspect ratio numerator/denominator | 0x83807c | 0x83c58c |
| Result giving status and four X / four Y coordinates | 0x838280 / 0x8382c8 | 0x83c790 / 0x83c7d8 |
| Callable that calculates the crop | 0x1539e8 | 0x1568f0 |
| Focal-length selection and angle limits | 0x110f64 | 0x113974 |
| Asynchronous transfer of coordinates to the GUI | 0x154d68 | 0x157c70 |
| Opening of the ordered XMP crop-corner sequence | 0x1a71a0 | 0x1aa184 |

The writer uses Leica's XMP namespace `http://leica-camera.com/digital-shift-assistant/1.0/`. It writes pitch, roll, 35 mm focal length, target aspect ratio and a height scaling factor. Three flags record whether the corners are valid, whether to apply the correction automatically and whether the pixels already contain the correction. Seven PC-relative address instructions and one literal load reference the same decimal formatter for the eight corner coordinates in each release.

In 30.22.23.34, the routine associated with `sys_global_if_CheckForEnableDSA` (section offset 0x1bf4c0) logs the angles and returns 1. The crop routine applies the effective limits. Both releases accept up to 45° of pitch and 15° of roll for a recognized lens, with a lower pitch correction cap on wide-angle lenses. [Lens table and boundary measurements](FORWARD.md#lens-and-angle-limits)

## Checks against photographs

A camera-original DNG from release 30.22.23.34 contains the Leica packet in primary TIFF tag 700. At 50 mm it records −13.608° pitch, −0.363° roll and a height scale of 0.950383. Its eight valid coordinates coexist with `ApplyAutomatically=False` and `CorrectionAlreadyApplied=False`. A reader that activates correction just because the corners exist would change the intended default. [Original M10R0324.DNG, raw.pixls.us](https://raw.pixls.us/getfile.php/7853/nice/Leica%20-%20M10-R%20-%2016bit%20compressed%20%283%3A2%29.DNG)

Red Dot Forum published three before/after pairs from the M10-R. The files identify Lightroom Classic 10.1.1 as their exporter and retain the Leica metadata. All three request automatic application. In these landscape frames the coordinates are normalized source-image (x, y) pairs in top-left, top-right, bottom-right, bottom-left order. The replay fits a projective transform from those four points to the output bounds. It then measures the difference from independently matched image features. [Published comparisons](https://www.reddotforum.com/content/2021/01/leica-perspective-control-for-m10-r-m10-p-and-m10m/)

| Frame · 21 mm | Recorded pitch / roll | Matched inliers | Median error | 90th percentile | Median without correction |
| --- | --- | ---: | ---: | ---: | ---: |
| R1007840 | +10.338° / +0.875° | 299 | 0.118 px | 0.221 px | 118.0 px |
| R1007888 | −10.144° / +3.016° | 1,795 | 0.195 px | 0.386 px | 144.8 px |
| R1007901 | +11.931° / +1.356° | 1,728 | 0.187 px | 0.444 px | 166.5 px |

A second check intersected the left and right crop edges and recovered the pitch and roll from their vanishing point, using a centered 36 × 24 mm frame and the recorded focal length. Both angles agree with the stored values to within 0.00001° across the four photographs. This checks the coordinate interpretation for these upright landscape samples. A portrait original, a camera-written corrected JPG paired with its DNG, and steep-angle examples would extend coverage.

## Where this fits in the phone app

In the [tested 1.73 source](../../experiments/file-format-173/README.md), `HorizonIndicatorView` uses `Gyro.getPitch()` and `getRoll()`. These are ten-sample averages. The orientation history lacks timestamps, and an empty history reads as zero. `CaptureController.onCaptureStarted` already receives the exposure timestamp, freezes inputs for the selected physical camera and checks the camera clock source when recording shutter timing. The native DNG writer adds a single RAW image IFD. It has no path for the Leica XMP packet or a corrected review preview.

For the shared M9 and Monochrome app, draw the four-sided guide over the existing viewfinder. The tracker and metering can continue using the full source image. Capture one pose and physical-lens crop per accepted exposure so moving the phone while a Continuous High burst drains cannot change an earlier frame. Use the same corners for JPG rendering and DNG review. The DNG sensor samples stay in their original coordinates. A phone-generated DNG still needs an import check in Lightroom to establish how Adobe treats the metadata under the phone's own camera identity.

The [1.74 handset build](../../experiments/perspective-guide-174/README.md) implements the 3:2 viewfinder guide for continuous phone focal lengths and records the four corners at exposure time. The [1.75 handset build](../../experiments/perspective-jpeg-175/README.md) can apply those corners to the saved JPG.

## Reproduce the measurements

From the repository root, place the two firmware files, the original DNG named `M10R0324.DNG`, and the six full-size JPGs in an `inputs` directory. Red Dot Forum's example filenames end in `_ohne.jpg` (before) and `_mit.jpg` (after). File hashes for the inspected section and photograph bytes are in the [machine-readable results](evidence.json). [Introduction firmware](https://www.reddotforum.com/content/2021/01/leica-perspective-control-for-m10-r-m10-p-and-m10m/) · [Reference firmware](https://www.reddotforum.com/content/2022/11/leica-firmware-update-for-m10-generation-cameras/)

```sh
mkdir -p work
for version in 20.20.47.37 30.22.23.34; do
  python3 tools/m10r_unpack.py "inputs/M10-R-$version-Customer.FW" "work/$version.bin"
  python3 tools/m10r_sections.py "work/$version.bin" "work/$version"
done

python3 -m pip install numpy opencv-python-headless Pillow tifffile
python3 research/perspective-control/replay.py \
  --section work/20.20.47.37/091_IMG-System.bin \
  --section work/30.22.23.34/092_IMG-System.bin \
  --dng inputs/M10R0324.DNG \
  --pair inputs/R1007840_ohne.jpg inputs/R1007840_mit.jpg \
  --pair inputs/R1007888_ohne.jpg inputs/R1007888_mit.jpg \
  --pair inputs/R1007901_ohne.jpg inputs/R1007901_mit.jpg
```

Recorded with Python 3.12, OpenCV 5.1.0, NumPy 2.3.5, Pillow 13.0.0 and tifffile 2026.11.26. Feature-match counts can vary by OpenCV build. This replay uses Leica's stored corners. The [forward verification](FORWARD.md#reproduce) repeats the image comparison using the independently predicted corners.
