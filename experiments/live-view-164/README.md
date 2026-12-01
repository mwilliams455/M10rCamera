# M10RCam 1.64 · Exposure stability during a pan

**1.64-m10r-pan-meter-test (29023)** follows the Xiaomi 15 Ultra comparison of the M9 app and M10-R 1.63. The handset check for 1.64 is pending.

## What the recording shows

Both apps pan from a doorway to a bright window and back at 1×. On the held window, the M10-R overlay stays between 0.89× and 0.91× from about 50 to 53 seconds. The largest difference between the two apps is on the return pan. The same patch of paint above a door handle briefly becomes much brighter on the M10-R.

| Door-handle position in the frame | M9 time | M9 gray code | M10-R time | M10-R gray code |
| --- | ---: | ---: | ---: | ---: |
| Near 45% of frame width | 27.00 s | 59 | 63.00 s | 64 |
| Near 62% | 28.00 s | 57 | 64.25 s | 147 |
| Near 75% | 29.00 s | 94 | 65.50 s | 62 |

To reproduce, decode the portrait recording with FFmpeg using `fps=30,scale=180:400,format=gray`. At the nearest decoded sample to each time, take the median of a 9 × 9 pixel patch. The three M9 upper-left pixel coordinates are (71,142), (100,143) and (125,144). The three M10-R coordinates are (69,150), (101,151) and (124,152). The patch follows the same part of the door using the handle as a landmark. The two pans differ slightly in framing and speed. The numbers measure the recorded display. The clip supplies no saved still or physical sensor trace.

## What changed

In 1.63 the moving preview gain had to stay within one-third stop of a learned gain relative to the phone's current physical exposure. If phone AE added two stops to a steady subject, that rule could force a substantial part of the lift onto the display. A freshly arrived RAW could also appear settled because its timestamp coincided with the newest live meter reading during a pan.

The 1.64 moving preview uses changes in normalized scene brightness. It divides the resulting photographic energy by the current physical shutter × ISO for each frame. When the scene and the phone agree on a change, their common movement guides the display and the prediction can lead by up to one-third stop. A steady scene can retain its exposure throughout a larger phone AE correction. In Multi-Field, the provisional motion estimate uses the middle half of ranked sensor-green samples so a small bright area entering the edge has less influence. The full RAW metering calculation continues to set the photographic exposure.

After movement, two independent readings can confirm that the scene has settled. Those readings are normally 250 ms apart. Each newly displayed, confirmed RAW can provide the reference for the next pan. A single tap during a provisional reading requests a fresh RAW exposure measurement. The debug overlay adds **M10R_INPUT** with the sensor exposure, ISO and meter source for the sampled viewfinder frame.

## Verification

A host replay exercised both actual meter implementations with the same steady scene. At a fixed 10 ms shutter the physical ISO followed 200 → 400 → 800 → 400 → 100 → 200, and reconstructed green varied in proportion to physical exposure. The 1.63 displayed exposure reached +1.67 EV from its initial level. The 1.64 displayed exposure held within 0.0001 EV throughout. A separate test confirms that a genuine three-stop scene and sensor change in either direction still reaches its target within one 250 ms meter interval. The handset video and this controlled replay are independent measurements.

To check the candidate on the phone, use 1×, Auto shutter, Auto ISO and **Stabilize live exposure**. Repeat the window-to-door pan with the same framing and watch the paint above the handle as it crosses the frame. A single tap at the held door supplies a JPEG and matching JSON for comparison with the final viewfinder frame.

Reconstruct the Android project from the repository root using the 1.60 handset rebuild or original 1.59 APK as the verified native payload.

```sh
python3 experiments/live-view-164/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT"
```

[Host build setup](../live-view-162/README.md) · [Verification receipt](verification.json)
