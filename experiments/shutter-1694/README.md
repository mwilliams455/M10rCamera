# M10RCam 1.69.4 first-shot metering

Version code 29032 extends the 1.69.3 shutter build on main 1.69.

## Xiaomi 15 Ultra handset evidence

Each row describes a single 12 MP shot on the 1× camera. The 1.69.3 recording begins at app launch. In that shot the viewfinder had two physical preview readings and had yet to receive its first calibrated M10-R RAW plan.

| Measured interval | 1.69.2 | 1.69.3 |
| --- | ---: | ---: |
| Shutter action to focus ready | 0.3 ms | 80 ms |
| Shutter action to photographic request | 933 ms | 1,602 ms |
| Shutter action to sensor exposure | 1,055 ms | 1,720 ms |
| Photographic RAW through JPEG and DNG writes | 2,257 ms | 2,285 ms |

On 1.69.3, the foreground RAW meter started at 536 ms and its request took 994 ms. Its AMaZE reconstruction took 615 ms. The camera delivered the requested 36.34 ms exposure at ISO 160. The video shows the shutter animation at approximately 2.98 s and the new thumbnail at 7.25 s. The 1.69.3 sidecar records the foreground meter. The earlier meter’s outcome is unknown.

## Opening RAW and shutter priority

When a user presses the shutter before the first guarded plan has reached the viewfinder, the controller checks the pending meter from that same session, stream and control state. The completed RAW plan supplies the shutter speed and ISO. To use a pre-press reading, the exact drawn preview must have two timestamped physical meter votes around the RAW. Both the phone exposure and the scene reading must span less than one-sixth stop, and the peak clipped fraction across that window must stay below 4%. The RAW reference exposure must agree with the frozen preview and the current reported reference. Sensor-to-action comparisons use a realtime sensor clock.

If the opening meter is unsuitable, the controller can submit the shutter's foreground meter once the original tagged RAW has been matched and copied. A single analysis worker with one waiting slot allows the camera to acquire the new RAW while the old computation exits. The old computation cannot publish its result into the replacement. A meter exposure taken after the press still follows the existing fresh-measurement rules. The photograph uses the project's single-frame M10-R colour pipeline.

## Handset check

Launch the app in 1× Auto with the countdown off. Take a shot as soon as the first live image appears, then take another in the same scene once the thumbnail updates. Compare the two sidecars.

| Field | Reading |
| --- | --- |
| `m10rExposure1C.exposureDecision161` | `cold_start_guarded_raw` identifies a completed opening RAW used directly for exposure. |
| `m10rExposure1C.shutterLatency.openingMeter1694` | The opening meter ID, its sensor time relative to the shutter when comparable, and its outcome. `replaced_at_raw_release` indicates early submission of a fresh shutter meter. |
| `shutterLatency.actionToForegroundMeterMs`, `actionToRequestMs`, `actionToExposureMs` | Timings relative to the shutter action. A null foreground-meter time means the shutter reused available evidence. |
| `savePathTiming3E.elapsedMs` | Processing from photographic RAW acquisition through both writes, before sidecar publication. |

## Rebuild

```sh
python3 experiments/shutter-1694/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT"
```

[Build verification](verification.json) · [1.69.3 baseline](../shutter-1693/README.md)
