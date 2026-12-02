# M10-R preview and shutter test · 1.69.12 (29040)

This test build keeps a photographic still out of the viewfinder and corrects the initial display gain while the phone is establishing exposure. It is based on [the 1.69.11 merge](https://github.com/mwilliams455/M10rCamera/commit/cee171a78bd34fe4b77cb8454e024b4a04fc09f1).

## Six-shot daylight recording on 1.69.11

The Xiaomi 15 Ultra accepted six presses in 2.19 seconds and saved all six JPEG/DNG pairs. At press six, the viewfinder texture timestamp was **1109875870658070 ns**, the exact sensor timestamp of **photograph three**. The still was exposed at 379472 ns, ISO 100. GL drew it using preview metadata from 33.77 ms earlier at 876911 ns, ISO 50. The M10-R shutter correctly required separate metering for that unpaired frame. The probe expired after spending 950 ms in AMaZE reconstruction. Press six reached sensor exposure at 1.90 s, development at 8.04 s and both files saved at 11.85 s. Press one was already adjusting and took 1.56 s to reach exposure. Presses two through five used their tap-time exposure.

The opening seconds of the recording also show the lawn, building and sky washing out before the burst. The sidecars begin at shutter presses. They cannot apportion that opening change between the camera's AE and the app's displayed gain. In a controlled code replay at zero compensation, the camera's exposure fell by one stop every 33 ms across five frames. The display multipliers in 1.69.11 were 1×, 2×, 4×, 8× and 16×. Build 1.69.12 gave 1× throughout. [Per-shot measurements and replay](verification.json)

## Implementation

- Ordinary M10-R single-frame stills on the shared Camera2 session target the photographic RAW reader. Repeating preview requests supply the viewfinder. Background RAW metering can also supply a preview frame together with its own matching preview result. This prevents the still callback and the live-meter callback from claiming different exposures for the same displayed frame.
- While the live meter has only the phone's opening reference, the display follows that frame's current exposure and selected compensation. The first photographic meter target then interpolates from the last level actually shown. Once RAW calibration is available, the normal metering, highlight guards and transition behavior apply.
- The capture JSON includes up to six seconds of opening preview measurements under `m10rExposure1C.tapExposure16911.openingPreview16912`. It samples at most once per 250 ms from the existing centre readback. Rows contain physical shutter and ISO, texture and metadata timestamps, display gain, centre luminance and clipping, and meter source when available. Times start at the first sampled frame. Each press includes only measurements that preceded it.

## Handset acceptance

1. Open the 1× camera facing the same bright outdoor scene, hold the phone still for six seconds, then tap six times. Keep the screen recording and the six capture JSONs. The opening trace should show user compensation alone while the source is `camera_reference` before RAW calibration.
2. Compare every `tapExposure16911.meterTextureTimestampNs` with every photographic `m10rExposureDelivery1K.sensorTimestampNs`. A still appearing as another tap's viewfinder frame reproduces the original fault. Check that all six file pairs save. Compare time to sensor exposure and time to development separately, especially for shots one and six.
3. Keep a JPEG/DNG pair for any brightness jump on fixed framing. Use the same neutral area to check whether the difference first appears on screen, in sensor exposure, or in the JPEG. Burst development throughput and the guarded first shot during a pan remain open.

## Rebuild

```sh
python3 experiments/shutter-16912/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT" --ndk "$ANDROID_NDK_HOME"
```

Use the same signed 1.60 input and Android build setup as [1.69.11](../shutter-16911/README.md). The 1.69.12 verification covers 889 passing host tests, 12 RAW normalization and metering comparisons, the APK signer, and the 33 native libraries and 280 packaged assets compared with 1.69.11. Handset performance and saved brightness on 1.69.12 await measurement.
