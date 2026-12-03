# M10RCam 1.74 · Perspective Control guide

In Photo or Motion, open **Settings → M10-R photo settings → Perspective Control → Show 3:2 crop guide**. A white outline shows the composition after levelling the current lens. The default is Off. At shutter time the app saves the exposure guide and the last guide actually drawn for that lens in the photograph’s JSON sidecar. JPG and DNG output in this build use the 1.73 framing. The guide is a passive overlay inside the preview frame and touch input continues through it to the existing camera controls.

## Focal length and framing

The phone solver accepts a calibrated rectilinear field of view at any positive focal length. It traces rays through the active 3:2 window using two focal scales, the optical center and skew. It uses the full fractional values throughout. The 35 mm equivalent of the window selects how much vertical correction to apply. Between the measured Leica lens settings, the pitch limit varies linearly. Below 16 mm it tapers with the tangent of the angle to keep ultrawide corners in front of the projection. From 75 mm upward it uses Leica's 45° ceiling. The existing 45° pitch and 15° roll limits apply across the range. [Phone solver](../../research/perspective-control/M10RPhonePerspective.java) · [Measured Leica limits](../../research/perspective-control/FORWARD.md#lens-and-angle-limits)

The Camera2 adapter prefers calibration for the reported physical frame. It can also use the member's factory intrinsics or calculate focal scale from the reported optical focal length, physical sensor dimensions and pixel array. It accounts for the actual preview buffer, reported zoom crop, sensor mount and front-camera mirroring. When Android exposes the active physical sensor crop, the app uses that rectangle directly. On older logical cameras, diagnostics identify when the app reconstructed the crop from the logical field of view or an explicitly bound member. Where available, lens distortion coefficients map the guide back into uncorrected sensor coordinates. A camera that supplies insufficient lens or attitude information shows a waiting message. [Android camera calibration](https://developer.android.com/reference/android/hardware/camera2/CameraCharacteristics#LENS_INTRINSIC_CALIBRATION) · [Reported physical crop](https://developer.android.com/reference/android/hardware/camera2/CaptureResult#LOGICAL_MULTI_CAMERA_ACTIVE_PHYSICAL_SENSOR_CROP_REGION)

The guide takes timestamped gravity samples, with rotation-vector and accelerometer fallbacks on phones without a gravity sensor. With a shared camera and sensor clock it samples the pose at the exposure timestamp. With an independent camera clock it uses the pose at the capture-start callback and labels that estimate. Samples older than 120 ms are rejected. Each accepted photograph owns its guide through the save queue.

## Verification

The phone solver matched the verified Leica implementation for 1,920 combinations of supported lens, orientation, pitch and roll. A logarithmic sweep tested 401 focal lengths from 0.5 to 5,000 mm equivalent, each in four orientations with an adjacent fractional zoom step. The tests check crop continuity, corner order and area. Additional cases cover off-center intrinsics, skew, front sensors, unequal pixel focal scales, cropped and zoomed streams, and missing metadata. The firmware and published-photo replay also ran against the shared crop code. [Build checks](verification.json) · [Geometry tests](overlay/app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RPhonePerspectiveTest.java)

Four earlier Xiaomi 15 Ultra sidecars supplied physical focal length and sensor width. With a full-width 3:2 window, square pixels and centered optics, all four produced valid guides at 12° of pitch and 4° of roll in each orientation. The old captures do not contain this build's shutter-time guide.

| Recorded lens | Physical focal length | Full-width 35 mm equivalent |
| --- | ---: | ---: |
| Ultrawide | 2.13 mm | 14.63 mm |
| Main | 8.72 mm | 23.95 mm |
| Short telephoto | 11.50 mm | 72.20 mm |
| Long telephoto | 25.10 mm | 98.87 mm |

## Handset check

Frame a doorway at 1×, tilt up slightly, then try ultrawide, telephoto and a zoom setting between lens buttons. Look for the guide to move smoothly as the phone tilts and to follow the newly selected lens. Repeat in both portrait orientations. For a burst, hold Continuous High and change the tilt between frames. In each JSON, compare `perspectiveGuide.displayedAtShutter` with `perspectiveGuide.exposure`, especially `physicalId`, `workingEquivalent35mm`, `poseClock` and the four corners. A null displayed guide means the app had no fresh same-lens guide drawn at shutter time.

## Rebuild

Use the input APK and toolchain for the [tested 1.73 baseline](../file-format-173/README.md). The preparation script reconstructs that source, applies the Android changes and installs both geometry sources used in the host comparison.

```sh
python3 experiments/perspective-guide-174/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT" --ndk "$ANDROID_NDK_HOME"
```
