# M10-R 1.69.7 consecutive photographs

Build 29035 adds a three-photo buffer to Photo and Motion on the 1.69.6 shutter branch. In the Xiaomi 15 Ultra recording of the previous build, 19 visible shutter animations led to five capture tickets. The last eight animations occurred in 2.33 seconds and produced one ticket. The old admission check returned early during both camera preparation and file saving. The recording establishes which presses the app accepted. Sensor timing for those five photographs needs the capture sidecars.

## Capture and saving

Each accepted tap reserves one of three slots. The camera handles exposures in press order. A queued press keeps its original tap timestamp, rendering settings and explicit exposure lock. When the camera becomes available, it checks the lens and controls and reads the current view for automatic exposure. A full buffer displays a message, and the capture HUD shows queued and saving counts. Closing the camera cancels waiting presses and lets a photograph already handed to the writer finish.

A matching RAW timestamp, final capture result and completed Camera2 sequence release the camera for the next photograph. A single writer renders the M10-R JPEG and saves its sibling DNG. Each job owns its copied pixels and the matching request, calibration, rotation and file timestamp. Distinct output names protect captures within the same second. When a still uses already-settled continuous AF over the running preview, the preview keeps following the subject between shots. A capture that locked focus still restores it.

The buffer and capture-specific calibration follow the approach used in the M9 and Monochrom projects. DNG parameter construction uses captured physical characteristics, sensor configuration, black/white level overrides, colour settings and binning. Its worker can finish after a lens switch. The original native reconstruction and photographic colour pipeline serve every accepted frame.

## Verification

The host regression blocks the first writer while two subsequent camera acquisitions hand off. It then injects a second-save failure and verifies that the third job completes in order, releases its own RAW and restores capacity. Other cases cover queued presses while the camera is preparing, a full buffer, camera replacement during a save, mismatched timestamps, JPEG/DNG pairing after a mode change, a lens calibration change and same-millisecond filename collisions.

All 855 host tests passed. Twelve RAW normalization and metering comparisons matched their reference outputs. All 33 native libraries and 280 packaged assets matched build 29034. APK verification confirmed the project signing certificate, v2 signature and 16 KiB ZIP alignment.

The handset check is three quick presses at 1× on the Xiaomi 15 Ultra, followed by another group after a save finishes. Check for a separate JPEG, DNG and JSON per accepted press. The sidecar’s `m10rExposure1C.shutterLatency` values distinguish the wait for the camera, the start of the sensor exposure, RAW handoff and the start of rendering. `savePathTiming3E` records the subsequent write and render work. Handset timing for 1.69.7 is pending.

```sh
python3 experiments/shutter-1697/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT" --ndk "$ANDROID_NDK_HOME"
```

## Larger capture buffer

Use the three-shot handset run as the baseline. Six and eight outstanding photographs are candidates for the 12 MP path. Compare the time from each tap to its sensor exposure, the number of completed JPEG/DNG pairs, and peak memory while the writer drains a full buffer. This shows whether extra slots let the camera capture more moments promptly or just queue taps for later exposure.

One tightly packed 4096 × 3072 RAW16 frame occupies 24 MiB. Six copied frames would use 144 MiB and eight would use 192 MiB before preview, reconstruction and encoding. Use the delivered buffer size and measured memory headroom to choose a capacity for each stream and device.

[Verification results](verification.json) · [Previous repeat shutter build](../shutter-1696/README.md)
