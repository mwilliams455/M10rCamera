# M10RCam 1.73 · File format

Built on 1.72, the Auto ISO build the handset tester confirmed. In Photo or Motion, choose **Settings → M10-R photo settings → File format** or use the camera’s quick settings. Both controls use the same selection.

| Choice | Photographic files | Processing |
| --- | --- | --- |
| JPG | One JPG | Develops the single RAW through the M10-R renderer. |
| DNG | One DNG | Saves the original sensor samples with the exposure’s white balance and physical-camera calibration. |
| DNG + JPG | One DNG and one JPG with the same filename stem | Develops the pair from the same exposure. |

The port starts with **DNG + JPG** to preserve the output of earlier builds. The three choices follow the M10-R file-format menu. [Leica M10-R instructions, page 62](https://leica-camera.com/sites/default/files/pm-59231-EN_M10-R.pdf#page=62)

Each accepted shutter action retains its format through the save queue. DNG-only prepares the same source profile as a paired DNG and skips RGB reconstruction and JPEG encoding. JPG-only skips DNG calibration capture and disk writing. The JSON sidecar records the requested format, paths and save results. Each completed photograph counts once in drive mode. A partial pair keeps the successfully written file and reports the photograph as failed.

## Handset check

At 1× on the 12 MP stream, take one frame in each format. Check the photographic extensions for each filename stem and open the DNG-only frame from the gallery. Then hold Continuous High for a short JPG-only sequence. Switch to DNG after releasing the shutter and take one more frame while the earlier photos are saving. The earlier frames should produce JPGs and the last frame should produce a DNG. [Build verification](verification.json)

## Rebuild

Use the input APK and Android toolchain for the [1.72 Auto ISO build](../auto-iso-172/README.md).

```sh
python3 experiments/file-format-173/prepare.py "$INPUT_APK" "$NEW_ANDROID_PROJECT" --ndk "$ANDROID_NDK_HOME"
```
