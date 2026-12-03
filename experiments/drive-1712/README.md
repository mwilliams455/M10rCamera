# M10-R 1.71.2 continuous shutter release

In the 1.71.1 handset recording, the buffer reached 6/6 with one of seven requests saved. When the shutter was released, one request showed as cancelled. The remaining writes finished and the display read “Saved 6/7 · 1 cancelled.”

Continuous Low and High can reserve one repeat ahead. In 1.71.2, lifting the shutter returns an unused reservation and removes it from the photo total. Six successful saves in that sequence finish as **Saved 6/6**. This also applies when the repeat has started preparing but has yet to submit a still request to Camera2. The first shot from a quick tap and still requests already sent to the camera can finish normally. An interrupted gesture, camera change or failed write keeps its corresponding cancellation or failure count.

The regression suite exercises the full-buffer sequence at both speeds, a finger lift during preparation, duplicate cleanup, a write failure, and a camera change. [Build verification](verification.json)

To rebuild from source, use the input APK and Android toolchain from the [1.71.1 build](../drive-1711/README.md).

```sh
python3 experiments/drive-1712/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT" --ndk "$ANDROID_NDK_HOME"
```
