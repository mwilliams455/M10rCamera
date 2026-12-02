# M10-R 1.64.1 shutter test

Build 29024 starts from the 1.64 Live View release on main. The Xiaomi 15 Ultra recording showed continuous AF reporting a focused subject and the preview reporting that its last exposure reading needed a recheck.

| Event in the 1.64 recording | Video time |
| --- | ---: |
| Shutter button first brightens | 3.074 s |
| Camera overlay first shows preparing | 3.357 s |
| Camera overlay first shows submitted | 5.391 s |
| Camera overlay first shows saving | 5.706 s |
| Gallery thumbnail changes | 7.542 s |

The recorded preparation phase lasted 2.034 seconds. The overlay refreshes on preview frames. Sensor start time for this exposure is unavailable in the recording.

## Capture changes

A recent physical camera result can confirm that continuous AF already has focus. The still uses the same continuous AF mode. A scanning lens keeps its focus acquisition path. If another RAW is already being metered, focus acquisition can proceed while the meter works.

The background meter measures how long its last successful reading took and schedules the next reading ahead of the 1.2-second freshness deadline. After the temporary RAW image has been matched, copied, and closed, a photo with an already eligible exposure can use the reader while the worker finishes its calculation. A newly completed background RAW from the shutter interval can serve as the requested recheck. A pre-press handoff requires a guarded display at the press, a guarded draw of the new measurement, and continuous scene identity. An exposure that actually starts after the press can supply fresh evidence when its sensor clock is comparable. The existing physical stream, controls, age, and exposure stability checks still apply. A moving or uncertain scene can trigger a dedicated RAW recheck.

A single flash-free still on a shared Camera2 session is submitted alongside preview. Other session configurations use their existing submission sequence.

## Handset check

At 1× with Auto shutter and the timer off, take one photo of a stationary subject after focus settles. Then pan from a bright area to a dim one and take a second photo during the pan. Each capture JSON contains elapsed times under `m10rExposure1C.shutterLatency`. The origin is the capture action after any selected countdown.

- `actionToRequestMs` measures when the app submits the photographic request.
- `actionToExposureMs` measures the camera-reported exposure start on a comparable sensor clock.
- `actionToCaptureStartedCallbackMs` measures receipt of the camera callback, including delivery delay.
- `actionToForegroundMeterMs` is present as a number when the still needed a dedicated meter frame. `exposureDecision161` identifies how the app selected exposure.

## Rebuild

From the repository root, supply the verified native payload from the signed 1.64 or 1.60 handset APK.

```sh
python3 experiments/shutter-1641/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT"
```

[Gradle build setup](../live-view-162/README.md) · [Verification](verification.json)
