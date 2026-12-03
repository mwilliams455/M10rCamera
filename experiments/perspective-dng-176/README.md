# M10RCam 1.76 · Perspective Control for DNG

The save-correction option now covers DNG and DNG + JPG. Its previous preference value carries forward from the handset-tested [1.75 JPG build](../perspective-jpeg-175/README.md). Off and guide-only continue to write the ordinary phone DNG. A missing or stale exposure pose, unavailable lens mapping, or crop outside the copied RAW also leaves an ordinary DNG.

The root CFA image keeps the original strip data, orientation, phone identity, white balance and calibration. TIFF tag 700 carries the Leica Digital Shift Assistant XMP fields. Its eight normalized coordinates run from top left clockwise in stored RAW orientation. The packet marks the crop valid, requests automatic application and records that the RAW pixels have not been corrected. This implementation uses the individual exposure’s readout, physical optics, distortion, crop, binning and padded frame dimensions. [Reference M10-R measurements](../../research/perspective-control/README.md)

A reduced JPEG in TIFF SubIFDs supplies the corrected in-app review. It is upright, has a maximum long edge of 960 pixels, and uses the shot’s colour, tone and monochrome settings. The DNG worker samples Bayer cells directly into that preview before the native encoder can pack the RAW buffer. DNG-only capture still uses the profile-only photographic path. The gallery thumbnail, grid and full-screen DNG viewer prefer this preview. If the colour preview cannot be generated, a valid crop can still be saved in XMP. The capture JSON reports the actual outcome under `perspectiveDng`.

## Verification

The desktop replay adds a known test pose to an earlier 4096 × 3072 Xiaomi capture. Both files decode to the same 12,582,912 sensor samples, with matching SHA-256. All 44 original TIFF fields retain their values. LibRaw opens and unpacks both files and extracts the new preview. The gallery reader returns the same JPEG bytes. An independent OpenCV reconstruction checks its framing and rotation from the eight stored corner coordinates. The desktop pixel check uses a simple gamma curve. The Android preview uses the app’s native M10-R colour pipeline. [Build and replay results](verification.json)

The handset test for 1.76 is to tilt up toward a doorway and take one DNG-only photograph, then take a DNG + JPG pair at the same tilt. Check the app’s DNG review against the JPG framing. In Lightroom or Camera Raw, check whether the phone DNG offers the stored correction and whether removing it restores the full field. Adobe recognition of the phone-generated edit is pending.

## Rebuild and replay

Reconstruct the Android source using the same inputs as 1.75. The build uses the project test signer and both existing ARM ABIs.

```sh
python3 experiments/perspective-dng-176/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT" --ndk "$ANDROID_NDK_HOME"
```

With JDK 17+, NumPy, OpenCV, tifffile, Pillow and LibRaw installed, run the replay on an original single-IFD, 16-bit M10RCam phone DNG. Build the Android project's debug Java classes first. The optional Leica DNG checks the field names and corner sequence against an original M10-R packet.

```sh
python3 experiments/perspective-dng-176/verify_dng.py "$PHONE_DNG" \
  "$NEW_ANDROID_PROJECT/app/build/intermediates/javac/debug/compileDebugJavaWithJavac/classes" \
  "$ANDROID_HOME/platforms/android-36/android.jar" --camera-reference "$LEICA_DNG"
```
