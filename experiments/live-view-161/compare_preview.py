"""Compare a shutter-bound M10-R Live View centre sample with its own JPEG. Requires Pillow."""
import argparse
import json
import math
from pathlib import Path
from PIL import Image, ImageOps

LINEAR = [
    (value / 255 / 12.92 if value / 255 <= 0.04045 else ((value / 255 + .055) / 1.055) ** 2.4)
    for value in range(256)
]


def compare(sidecar, jpeg):
    diagnostics = json.loads(Path(sidecar).read_text())
    report = diagnostics.get("m10rExposure1C", {})
    delivery = diagnostics.get("m10rExposureDelivery1K", {})
    view = report.get("liveView161", {})
    result = {
        "jpeg": Path(jpeg).name,
        "exposureDecision": report.get("exposureDecision161"),
        "delivery": {key: delivery[key] for key in (
            "requestedExposureNs", "requestedIso", "exposureTimeNs", "iso", "deliveredMinusRequestedEv"
        ) if key in delivery},
        "sampleStatus": view.get("status", "no_shutter_bound_sample"),
    }
    if view.get("status") != "measured":
        return result
    frame = view["frame"]
    result.update(sampleAgeMs=view["ageMs"], displayStatus=frame["status"],
                  displayedPlanId=frame["displayedPlanId"], colourSource=frame["colourSource"])
    if "displayStatusAtShutter" in view:
        result["displayStatusAtShutter"] = view["displayStatusAtShutter"]
        result["displayedPlanAtShutter"] = view.get("displayedPlanAtShutter")
        if "meterTiming162" in frame:
            result["meterTiming162"] = frame["meterTiming162"]
        if (view["displayStatusAtShutter"] != frame["status"]
                or result["displayedPlanAtShutter"] != frame["displayedPlanId"]):
            return dict(result, comparison="viewfinder exposure changed between the centre sample and the shutter tap")
    target_time, target_iso = frame.get("targetShutterNs"), frame.get("targetIso")
    delivered_time, delivered_iso = delivery.get("exposureTimeNs"), delivery.get("iso")
    if all(isinstance(v, (int, float)) and v > 0 for v in (target_time, target_iso, delivered_time, delivered_iso)):
        result["deliveredMinusPreviewTargetEv"] = math.log2((delivered_time * delivered_iso) / (target_time * target_iso))
    if frame["modeDrawn"] != "exposure_simulation" or not frame["settled"] or frame["focusPeaking"]:
        return dict(result, comparison="framing, transition, fallback, or focus peaking")
    if frame["status"] not in {"E1H_plan_displayed", "half_press_memory_lock", "manual_exposure_displayed"}:
        return dict(result, comparison="the sharp frame lacked a confirmed exposure target")
    width, height = frame["sharpWidth"], frame["sharpHeight"]
    with Image.open(jpeg) as original:
        image = ImageOps.exif_transpose(original).convert("RGB")
    expected = max(width, height) / min(width, height)
    observed = max(image.size) / min(image.size)
    if abs(observed / expected - 1) > .03:
        return dict(result, comparison="viewfinder and JPEG aspect ratios differ")
    side = max(1, round(frame["sampleSide"] * min(image.size) / min(width, height)))
    left, top = (image.width - side) // 2, (image.height - side) // 2
    crop = image.crop((left, top, left + side, top + side))
    histogram = crop.histogram()
    channel_means = [sum(LINEAR[i] * histogram[channel*256+i] for i in range(256))/side**2
                     for channel in range(3)]
    jpeg_y = sum(v*w for v, w in zip(channel_means, (.2126, .7152, .0722)))
    view_y = frame["meanLinearY"]
    result.update(previewLinearY=view_y, jpegLinearY=jpeg_y, jpegSampleSide=side)
    if min(view_y, jpeg_y) <= .001 or frame["anyClippedFraction"] > .05 or frame["blackFraction"] > .05:
        return dict(result, comparison="central patch is too dark or clipped")
    return dict(result, comparison="central patch", jpegMinusPreviewStops=math.log2(jpeg_y/view_y))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sidecar", type=Path, help="IMG_…_M10R_CAPTURE1B.json")
    parser.add_argument("jpeg", nargs="?", type=Path, help="Defaults to the JPEG with the same capture stem")
    args = parser.parse_args()
    jpeg = args.jpeg or args.sidecar.with_name(args.sidecar.stem.removesuffix("_M10R_CAPTURE1B") + ".jpg")
    print(json.dumps(compare(args.sidecar, jpeg), indent=2))


if __name__ == "__main__":
    main()
