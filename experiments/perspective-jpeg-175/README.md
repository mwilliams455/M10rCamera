# M10RCam 1.75 · Perspective Control for saved JPGs

In Photo or Motion, open **Settings → M10-R photo settings → Perspective Control → Show guide and correct saved JPG**. Each JPG uses the framing measured at its own exposure. The setting also applies to the JPG in a DNG + JPG pair. Off is the default. An existing 1.74 guide-only selection continues to show the outline.

## Framing and saving

The camera maps the exposure's four ideal sensor corners through the physical lens calibration into the RAW image that actually arrived. It accounts for the RAW readout, app crop, Bayer binning, row padding and the rotation already applied to the rendered bitmap. The JPG uses the resolution of the selected 3:2 window at the current digital zoom. Tilt changes the composition within that window. With an uncorrected preview and calibrated distortion, the outline follows the lens along each edge.

The save path applies the perspective transform and optional lens distortion in a single bilinear sampling pass after colour, detail and monochrome processing. Each queued saver uses its own image and capture result. The DNG continues through the single-frame RAW writer. Editable DNG correction metadata and its corrected review thumbnail are the next stage.

If the exposure has no valid guide, the camera cannot establish the RAW field of view, or the crop extends beyond the delivered pixels, it saves the ordinary JPG. The JSON sidecar records the reason in `perspectiveJpeg.status`. For a corrected photo it records `applied`, the RAW timestamp, output dimensions and warp time. The displayed and exposure-time guide corners remain available under `perspectiveGuide`. The mapping follows the per-frame RAW crop and distortion definitions in Camera2. [RAW crop region](https://developer.android.com/reference/android/hardware/camera2/CaptureResult#SCALER_RAW_CROP_REGION) · [Lens distortion](https://developer.android.com/reference/android/hardware/camera2/CameraCharacteristics#LENS_DISTORTION)

## Verification

The native resampler corrected three published M10-R example photos from their recorded corners. The median displacement of matched features against the corresponding corrected exports was 0.10–0.15 px at about 2,000 pixels wide. Host checks cover portrait in both directions, upside-down framing, fractional focal lengths, calibrated distortion inside the image, and crops with binning and row padding. Save-queue tests change Perspective Control and file format after capture and verify which bitmap reaches the JPG encoder. The live guide in 1.74 was confirmed on a phone. The 1.75 saved-image checks here ran on the host. [Verification results](verification.json) · [Reference photos and provenance](../../research/perspective-control/README.md#checks-against-photographs)

On a phone, frame a doorway, tilt up until the guide moves, and take a DNG + JPG pair. Compare the JPG edges to the guide and the framing to the DNG. Repeat in portrait at a fractional zoom. For Continuous High, vary the tilt between frames and check the JPGs against their own sidecars.

## Rebuild

Use the input APK and toolchain from the [1.74 build](../perspective-guide-174/README.md). The command reconstructs that version and builds the JPG sampler for the app's two ARM ABIs.

```sh
python3 experiments/perspective-jpeg-175/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT" --ndk "$ANDROID_NDK_HOME"
```

The host replay uses a C++17 compiler, JDK 17, OpenCV, NumPy and the reference replay's Python dependencies. Run the synthetic checks by themselves or supply the six JPGs listed in the [reference measurements](../../research/perspective-control/README.md#reproduce-the-measurements).

```sh
python3 experiments/perspective-jpeg-175/verify_warp.py --photos "$PHOTO_DIR"
```
