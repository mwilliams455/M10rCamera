# M10RCam 1.72 · Auto ISO

This Android test build adds Auto ISO setup to the M10-R port based on drive-mode build 1.71.2. Set ISO to **Auto** on the camera and open **Settings → M10-R photo settings**. Both settings use single-choice radio buttons.

| Setting | Default | Choices |
| --- | --- | --- |
| Maximum Auto ISO | 1600 | ISO 125 through 50,000 in nominal one-third stops |
| Auto ISO maximum exposure time | 1/f | 1/f, 1/(2f), 1/(4f), or a fixed threshold from 1/500 s through 1/2 s |

With automatic shutter, the meter raises ISO as the exposure approaches the selected shutter threshold. Once ISO reaches the effective ceiling, the shutter can slow further. The focal-length choices use the active physical camera’s 35 mm equivalent and the port’s existing half-stop calculation. The defaults and menu choices follow the camera manual. [Leica M10-R instructions, page 73](https://leica-camera.com/sites/default/files/pm-59231-EN_M10-R.pdf#page=73)

With a manually selected shutter, each exposure uses that shutter and meters ISO against the current scene. The viewfinder shows the attainable exposure if the scene exceeds the available ISO range. The physical sensor’s sensitivity range and the existing RAW gain checks can further limit the requested ceiling. Manually selecting an ISO gives that choice precedence over the Auto ISO setup.

The per-photo JSON records the configured ceiling, the effective ceiling, the selected shutter and ISO, and the exposure difference from the meter in `m10rExposure1C.autoIso172`. Camera2 delivery diagnostics report the sensor values for comparison. [Build verification](verification.json)

## Xiaomi 15 Ultra check

Set a manual shutter of **1/250 s**, ISO to **Auto**, and Maximum Auto ISO to **400**. Take one photo facing a window and one deeper in the room. In the darker area ISO should rise to at most 400 while the shutter stays at 1/250 s. Raise the ceiling to **1600** and repeat in the same spot. With enough light loss the second ceiling allows a brighter exposure. Switching the shutter back to Auto with a 1/250 s threshold should allow a slower exposure when ISO reaches the ceiling.

## Rebuild

Use the input APK and Android toolchain for the [1.71.2 drive build](../drive-1712/README.md).

```sh
python3 experiments/auto-iso-172/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT" --ndk "$ANDROID_NDK_HOME"
```
