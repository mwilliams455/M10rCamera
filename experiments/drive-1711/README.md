# M10-R 1.71.1 continuous capture

In 1.71, each repeat waited for the preceding photographic RAW to reach the file writer. On a held shutter, 1.71.1 starts the next interval when the current shot reaches the front of the existing camera queue. Low uses 334 ms and High uses 223 ms. One repeat can wait behind the active capture. The queue can overlap a verified exposure with readout of the preceding RAW when the camera, metering and reader are ready. After a delay, the next interval starts from the newly available camera slot.

Releasing the shutter withdraws waiting repeats and returns their buffer reservations. A quick tap can finish focusing and take its first photo. An exposure already submitted to the camera finishes through the usual JPEG and DNG writer. When all buffer slots are occupied, either speed waits for capacity.

## Handset timing

Use consecutive JSON sidecars from the same hold on the same lens. Under `m10rExposure1C.shutterLatency`:

| Field | Meaning |
| --- | --- |
| `driveMode.series` and `driveMode.frame` | Identify and order the frames within one hold. |
| `driveMode.targetIntervalMs` | Selected interval for requesting another frame. |
| `driveMode.sensorIntervalMs` | Measured time between the starts of consecutive sensor exposures. The first frame or a missing timestamp gives null. |
| `driveMode.bufferFullRetries` | Number of attempts refused because all photo-buffer slots were occupied before this frame was accepted. |
| `actionToCameraAvailableMs` | Time from the accepted shutter attempt until that frame obtained the camera slot. |
| `previousRawInFlightAtRequest` | Whether the preceding RAW was still in readout when an eligible still request was submitted. |

## Verification

The host regressions exercise both rates with a simulated 400 ms RAW handoff, a delayed camera slot, a full photo buffer, release while the first shot is focusing, late and duplicate callbacks, and missing sensor timestamps. The suite also covers single shots, interval shooting, timers and exposure bracketing. Xiaomi 15 Ultra burst timings await handset measurements. [Verification results](verification.json)

Reconstruct the Android source with the same input APK and Android NDK used for 1.71. [Parent build](../drive-171/README.md)

```sh
python3 experiments/drive-1711/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT" --ndk "$ANDROID_NDK_HOME"
```
