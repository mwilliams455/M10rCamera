# M10-R 1.69.1 shutter test

Build 29029 combines the shutter latency work with the 1.69 live-view merge at `cdcd2c6c5acf83424d39ff00d0ba194537d4ec3d`. The 1.69 handset recording showed 1.8 seconds between the shutter press and the submitted shot. Device timing for 1.69.1 is pending. [1.69 handset record](../live-view-169/handset-recording-20261201-1716.json)

## Shutter and exposure

A fresh continuous-AF result can confirm that the lens already has focus. Otherwise the normal focus acquisition runs. Once a background meter has matched and released its RAW image, an eligible photograph can use the reader while that measurement finishes computing. A single flash-free still uses the shared Camera2 session directly.

| At the press | Exposure in the photograph |
| --- | --- |
| Steady live view | The 1.69 exposure program takes the level shown at the press. A queued, pre-press RAW can help when the original and new displays confirm the same scene and its measurements pass the freshness and stability checks. |
| Adjusting live view | A queued RAW whose sensor exposure began after the press can supply the fresh measurement on a comparable clock. Otherwise an older queued reading gives way to a shutter recheck. The 1.69 program keeps the target within one-third stop of the fresh measurement, subject to physical exposure limits. |

Early meter renewal requires recent, matched readings from a stationary view on the same camera session. While the view reports **adjusting**, or when that evidence is missing, ordinary preview metering uses the 1.69 interval of 1.5 seconds. The existing half-press lock has its own cadence.

## Handset check

With the timer off and the 1× camera on Auto, take one photo after the view settles, then another while **adjusting** is visible during a pan. For each photo, the matching capture JSON contains the following fields.

- `m10rExposure1C.shutterLatency.actionToRequestMs` measures release to photographic request submission.
- `actionToExposureMs` in the same timing block measures release to sensor exposure start when the camera provides a comparable clock. `actionToCaptureStartedCallbackMs` measures the time to callback delivery.
- `m10rExposure1C.meterLevel165` records the 1.69 exposure decision, including `viewfinderAdjusting`, `freshMeasurement`, `shotMinusDisplayedEv` and `shotMinusFreshEv`. `exposureDecision161` identifies the source of the metering decision.

## Rebuild

From the repository root, supply the verified native payload from the signed 1.60 handset APK or the original 1.59 APK.

```sh
python3 experiments/shutter-1691/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT"
```

[Gradle build setup](../live-view-162/README.md) · [Build verification](verification.json)
