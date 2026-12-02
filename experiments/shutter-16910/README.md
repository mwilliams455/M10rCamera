# M10-R 1.69.10 burst processing

Build 29038 lets the next captured RAW start development while the preceding photograph is still finishing. The normal viewfinder now counts photos in the camera, waiting to start development, and already processing. The existing Saved counter advances after both files of a pair succeed.

## Xiaomi 15 Ultra baseline in 1.69.9

The 27.3-second screen recording contains seven shutter activations. Six produced capture tickets. The seventh occurred while the six-slot buffer was full. The counter first showed a RAW handed to the saver at about 3.88 seconds in the recording. At 9.75 seconds it showed **In camera 0 · Saving 5**. The final **Saved 6/6** appeared at 22.13 seconds. Counter times were read at 8 Hz and shutter activations at 30 Hz.

The six matching sidecars provide the times below from each accepted press on the 4096 × 3072 stream. The RAW waiting column is the interval from verified RAW handoff until the development worker began that photo.

| Photo | Press to sensor exposure | Press to RAW ready | RAW waiting for development | Press to development start | Press to both files saved |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0.13 s | 0.24 s | 0.01 s | 0.25 s | 3.49 s |
| 2 | 0.13 s | 0.24 s | 3.00 s | 3.24 s | 5.95 s |
| 3 | 0.15 s | 0.27 s | 5.42 s | 5.69 s | 8.61 s |
| 4 | 1.53 s | 1.65 s | 6.73 s | 8.38 s | 11.34 s |
| 5 | 3.05 s | 3.17 s | 8.02 s | 11.18 s | 14.13 s |
| 6 | 4.50 s | 4.61 s | 9.32 s | 13.93 s | 16.92 s |

The first photo used the physical result paired after the draw. The next two used their original paired draws. All three exposed within 146 ms. The last three requested a foreground exposure check, and two checks expired. Compared with the six-shot run on 1.69.8, the sixth exposure moved from 7.97 to 4.50 seconds after its press and the final pair moved from 18.65 to 16.92 seconds.

The serial save worker spent a median 2.96 seconds per photo. Its median photographic render took 2.64 seconds. Reconstruction alone took 0.92 seconds, colour and tone took 0.68 seconds, and detail took 0.61 seconds. DNG encoding and writing already overlapped detail and JPEG encoding, with a median final DNG wait of 18 ms. A captured photo nevertheless waited for its predecessor’s whole worker job to end before starting its own normalization.

## Overlapping two photographs

On an eligible stream, photo B can begin its source calibration and RAW normalization once photo A finishes preparing its input for reconstruction. B enters AMaZE and colour rendering once A has released its demosaic buffers and entered finishing. A can apply detail and write its JPEG/DNG during B’s reconstruction. A shared two-worker limit bounds simultaneous photos. Each stage preserves capture order, including publication, gallery notifications, and release of each photo’s RAW. A filename reservation handles identical capture times even before the first file exists.

The memory check runs for each handoff using the captured physical stream's dimensions and Android's available memory. For 4096 × 3072 RAW16, overlapping development requires at least 928 MiB above the system low-memory threshold and 176 MiB of available Java heap. If either adjacent photo lacks the extra budget the boundary runs serially. Higher-resolution RAWs and low-RAM devices also use the serial path.

**In camera** counts accepted presses awaiting RAW handoff. **Queued** counts acquired RAWs waiting for their first processing step. **Processing** counts photos whose development has started, including finishing and file writing. The sidecar records time from the press to preparation, heavy reconstruction, file finishing and pair completion. It records whether overlap was eligible and whether the preceding photo was still active at processing start.

## Verification

All 880 Gradle host tests passed. In a blocked-writer test the second RAW started preparing during the first reconstruction, then started its own reconstruction while the earlier file writer remained blocked. A capture-controller test reported two photos processing and zero saved before releasing the first write. Other checks cover six jobs completing in order, a failed preparation, a rejected submission, a JPEG failure with a surviving DNG, a lower-memory neighbor, actual overlap telemetry, and simultaneous requests for the same filename.

The signed APK passed v2 signature and 16 KiB alignment checks. All 33 native libraries and 280 assets are byte-identical to 1.69.9. Twelve normalized RAW and photographic metering comparisons matched the reference. On-device speed for 1.69.10 awaits a new six-photo run. The sixth photo's prior 9.32-second RAW queue time and 16.92-second press-to-pair time are the comparison points.

```sh
python3 experiments/shutter-16910/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT" --ndk "$ANDROID_NDK_HOME"
```

[Build verification and six-shot timings](verification.json) · [1.69.9 reconstruction changes](../shutter-1699/README.md)
