# M10-R 1.69.11 live-view shutter test

Build 29039 captures the current physical exposure time and ISO at the shutter action, before Camera2 admits the photo. The viewfinder exposure readout uses the same decision. Each queued press owns a separate exposure. A later pan or a wait behind the preceding RAW can no longer substitute a newer preview frame for that press.

## What the Xiaomi 15 Ultra showed in 1.69.10

The six accepted presses spanned 1.05 seconds. On the sixth photo the preview frame that determined exposure was acquired **3.40 seconds after the press**. Photos four and five each spent about 1.5 seconds waiting for a foreground RAW meter check that expired during processing. All six JPEG/DNG pairs saved.

| Photo | Press to sensor exposure | Press to RAW ready | Press to development start | Press to saved pair |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 0.15 s | 0.27 s | 0.27 s | 3.43 s |
| 2 | 0.18 s | 0.29 s | 0.56 s | 5.66 s |
| 3 | 0.34 s | 0.48 s | 3.10 s | 7.95 s |
| 4 | 1.91 s | 2.15 s | 5.38 s | 10.13 s |
| 5 | 3.63 s | 3.75 s | 7.64 s | 12.59 s |
| 6 | 3.82 s | 3.97 s | 9.90 s | 14.49 s |

## Live view and capture

A simulated preview draw publishes its sensor-frame timestamp, shutter, ISO and live-meter vote. This uses the same frame the app displays and adds no pixel readback. A direct exposure requires a recent physical pairing and agreement between the displayed level and the RAW meter. The allocation respects the physical camera's limits and selected ISO. A short metadata gap can reuse a verified, settled draw from the same camera, controls and scene if the latest physical shutter and ISO still agree and autoexposure is stable. The original ages continue to run. A draw expires after 300 ms and the underlying meter reading after 500 ms.

If the live reading is changing, clipped or unavailable, the established guarded capture paths still apply. With a verified exposure, the reader can keep one timestamp-identified photographic RAW outstanding while the next verified still is submitted. This requires a compatible reader with at least two image slots. Continuous AF that was already settled can keep running when the sensor starts exposure. For other focus states, the completed exposure result releases the camera. An uncertain press retains its position in the queue while the preceding RAW arrives.

The M10-R firmware trace shows the exposure calculator using the previously selected brightness value while a live-view update supplies new metering data. The Android implementation adapts that ordering. Camera2 supplies the frame timestamps, physical shutter and ISO, and RAW buffers. [Project firmware trace](https://github.com/mwilliams455/M10rCamera/blob/4b354032350b1f2bee095c030a5585089e1267ae/research/M10R_EXPOSURE_ENGINE_v0_17_LV_TRANSITION_AE_LOCK_PIPELINE.md)

## Testing on the 15 Ultra

1. Use the 1× camera in Photo with Auto exposure and JPEG + DNG. Hold the same scene for a second, then tap six times in quick succession.
2. After the buffer drains, repeat with a pan from a darker area toward a bright doorway. Include one press during the pan and another after the view settles. Compare the preview and saved exposures.
3. Keep the recording and matching capture JSONs. Compare press to sensor exposure, RAW readiness, development start and completion of both files against the table above. The sixth photo's previous times were 3.82 seconds to exposure and 14.49 seconds to a saved pair.

Each sidecar records the tap-time source and chosen physical pair in `m10rExposure1C.tapExposure16911`. The `shutterLatency` section records `previousRawInFlightAtRequest` and the time the camera callback released the acquisition slot in `actionToSensorReleasedMs`. The sensor's measured start of exposure is `actionToExposureMs` on devices with a comparable sensor clock.

## Build and verification

```sh
python3 experiments/shutter-16911/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT" --ndk "$ANDROID_NDK_HOME"
```

The host tests exercise normal shutter admission, the Camera2 callbacks, reverse RAW delivery, failed readout, exposure changes during queueing and per-photo DNG metadata. Package verification compares the signing certificate, native libraries and rendering assets with 1.69.10 and checks RAW normalization and metering against twelve reference results. Device timing for 1.69.11 requires the handset test above. [Verification and 1.69.10 baseline](verification.json)
