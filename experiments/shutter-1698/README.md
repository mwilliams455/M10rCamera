# M10-R 1.69.8 capture buffer and save progress

Build 29036 shows the progress of each group of photographs on the normal viewfinder. The Xiaomi 15 Ultra recording of 1.69.7 showed ten shutter activations and eight distinct capture tickets. Two presses occurred while the three slots were occupied. At 10.75 s the camera showed all three photographs in the saver. In the second group the last RAW handed off at about 48.75 s and the queue drained at about 61.25 s. Those visible transitions give approximately 12.5 s of remaining save work. The recording also showed some photographs spending over two seconds in preparation before request submission. Exact sensor start times require the shutter sidecars.

## What the viewfinder reports

The first accepted press opens a counter above the bottom of the viewfinder. “Buffer” shows occupied slots and available capacity. “In camera” counts accepted presses awaiting transfer of their RAW to the writer. “Saving” counts captured photographs in the writer or its queue. “Saved” counts completed JPEG/DNG pairs out of all accepted presses in the current group. A press at capacity leaves the accepted count intact and displays the full-buffer notice.

When the group drains, the result stays visible for 3.5 seconds. A partial pair counts as a failure. Camera closure and queued cancellation are counted separately. A camera change preserves progress for any photographs already owned by the writer. The next accepted press after the buffer drains starts a new group.

## Capacity and saving

A RAW_SENSOR stream of up to 16,777,216 pixels can reserve six photos when the device has sufficient available system and Java memory. A 4096 × 3072 RAW16 needs 24 MiB per tightly packed frame. At that size the admission policy requires 640 MiB above Android's system low-memory threshold and 128 MiB of Java headroom before expanding. It estimates padded rows and reserves room for reconstruction, encoding and preview. An unknown, packed or larger stream, low-RAM device or insufficient memory uses the three-slot limit. Only one full photographic rendering job runs at once.

The M10-R DNG writer transfers the native encoder’s direct buffer to a file channel and handles partial writes. It avoids copying the whole encoded image through a Java byte array in chunks. Android indexes both images of each successful pair and loads the gallery-button thumbnail from the JPEG. A surviving DNG can still supply the thumbnail if the JPEG fails.

The diagnostic writer first opens the sidecar by path. Where Android requires the storage grant, the standard external-storage provider can address the child document directly. This avoids enumerating the entire photo folder for each new sidecar. Capture metadata includes `m10rExposure1C.shutterLatency.actionToFilesSavedMs` for a successfully written pair, alongside the existing camera-available, exposure-start, RAW-ready and render-start timings.

## Verification and handset check

All 865 host tests passed. The blocked-writer tests filled both buffer sizes, rejected an additional press, injected a failing write and drained the remaining captures in order. Other cases cover replacement of a camera with live saves, a smaller stream budget, duplicate callbacks, partial DNG writes, and a JPEG failure with a surviving DNG. The twelve RAW normalization and metering comparisons matched their references. The Android package includes the counter in its normal viewfinder layout and passed v2 signature and 16 KiB alignment checks. All 33 native libraries and 280 assets match 1.69.7.

On the 15 Ultra, take six quick 1× photographs with the normal viewfinder visible. The denominator beside Buffer shows the capacity the phone selected. Check the final Saved total against the number of matching JPEG/DNG pairs. The capture JSONs give tap-to-exposure and tap-to-both-files times. Handset timings for this build are pending.

```sh
python3 experiments/shutter-1698/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT" --ndk "$ANDROID_NDK_HOME"
```

[Verification results](verification.json) · [Three-photo baseline](../shutter-1697/README.md)
