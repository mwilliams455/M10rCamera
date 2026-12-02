# M10-R 1.69.14 autofocus test

This Android build (29042) starts from the 1.69.13 merge on main. In a Xiaomi 15 Ultra 1× recording, continuous-picture AF briefly resumed scanning after initially finding focus. Around the shutter press, the phone reported passive focus at approximately 0.204 diopters. The reported AF region covered the frame with weight zero, which leaves target selection to the phone. The recording does not include the full-resolution photograph for that press, so the subject that was sharp at exposure is unverified.

## Photo autofocus

On a physical camera that supports AF regions, the default target is a square at the center of the current preview crop. Its side is 12.25% of the shorter crop dimension, the same size as the existing touch target. Tapping selects another area. Zoom updates the default region and a lens switch starts with the new camera’s own crop and capabilities. Focus selection uses the AF region independently of the exposure meter.

The ordinary still request uses the selected focus mode, region and any manual lens setting from the shutter action. A recent physical preview result reporting focus on that target can go directly to capture. Movement reported by the lens or a different reported focus area prevents that shortcut. When the shutter needs autofocus it sends a single start pulse. An active tap owns its own focus sequence. A 100 ms deadline bounds the app’s additional focus wait and the sidecar records when it expires. This deadline covers the focus decision. Sensor exposure, readout, rendering and saving have separate timings.

Opening ordinary photo preview leaves the AF trigger idle. Returning to preview sends a single cancel if the shutter acquired the lock. Single AF acquires on a tap or shutter press. Each saved sidecar places its requested regions, release decision, physical preview and photographic AF readings under `m10rExposure1C.shutterLatency.photoFocus`. A camera may omit optional readback fields.

## Handset check

1. On the 1× lens, center a nearby textured subject against a detailed background. Open the camera and take two photos without tapping. Check the subject detail in each saved JPEG.
2. Keep the composition and tap a clear edge on the background. Take a third photo and check which plane is sharp.
3. Compare each JPEG with its sidecar. Inspect the requested and reported AF regions, the lens distance before and during exposure, the release decision, and `actionToRequestMs`. The on-screen AF success state alone cannot establish optical sharpness.

## Rebuild

```sh
python3 experiments/focus-16914/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT" --ndk "$ANDROID_NDK_HOME"
```

The input APK and Android build environment follow the parent build. The incremental patch reproduces all 1,406 source, resource and build inputs. All 902 host tests passed. The APK uses the existing project test signer. Optical focus and shutter latency on this version await a new handset capture. [Parent build](../shutter-16913/README.md) · [APK verification](verification.json)
