"""Verify Leica's Perspective Control metadata and its geometry on published M10-R files."""

import argparse
import hashlib
import json
import math
import struct
from pathlib import Path
from xml.etree import ElementTree as ET

import cv2
import numpy as np
import tifffile
from PIL import Image


DSA = "http://leica-camera.com/digital-shift-assistant/1.0/"
RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
FIELDS = (
    "Version", "CorrectionAlreadyApplied", "PitchAngle", "RollAngle",
    "FocalLength35mm", "TargetAspectRatio", "ScalingFactorHeight",
    "ValidCropCorners", "ApplyAutomatically",
)


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def firmware(path):
    data = path.read_bytes()
    needles = {
        "menu": "Perspective Control".encode("utf-16le") + b"\x00\x00",
        "geometryInputs": b"IMG: CORTEX_DSA;  Roll:",
        "cornerXs": b"IMG: CORTEX_DSA;  DSA Status:%d    P00x:",
        "cornerYs": b"IMG: CORTEX_DSA;  DSA Status:%d    P00y:",
        "guiTransfer": b"IMG: DSA transfer Coordinates to GUI",
        "guiFrame": b"gui_wrapper_SetDigitalShiftFrame",
        "namespace": DSA.encode(),
        "cornerSequence": b"<xmpDSA:NormalizedCropCorners> <rdf:Seq>",
    }
    for name in FIELDS:
        needles[name] = f"xmpDSA:{name}=".encode()
    offsets = {k: hex(data.index(v)) for k, v in needles.items()}

    # In both IMG-System builds seven Thumb ADR instructions and a literal load
    # pass the same list-item format to the serializer. The load follows its pool.
    item = data.index(b"<rdf:li>%.010f</rdf:li>")
    references = []
    for pos in range(item - 1024, item + 256, 2):
        instruction = struct.unpack_from("<H", data, pos)[0]
        target = ((pos + 4) & ~3) + (instruction & 0xff) * 4
        if instruction >> 8 == 0xa1 and target == item:  # ADR r1
            references.append(hex(pos))
        if instruction >> 8 == 0x49:  # LDR r1, [pc, #imm]
            address = struct.unpack_from("<I", data, target)[0]
            if address == 0x42000000 + item - 4:  # skip the IMG-System header
                references.append(hex(pos))
    if len(references) != 8:
        raise ValueError(f"{path.name}: expected eight references, got {len(references)}")
    return {"section": path.name, "sha256": file_hash(path), "offsets": offsets,
            "cornerItemInstructions": references}


def photograph(path):
    if path.suffix.lower() == ".dng":
        with tifffile.TiffFile(path) as dng:
            page = dng.pages[0]
            tags = page.tags
            model, software, orientation = (tags[n].value for n in (272, 305, 274))
            packet = tags[700].value  # the primary IFD, independent of any preview
            size = [page.imagewidth, page.imagelength]
    else:
        with Image.open(path) as jpg:
            exif = jpg.getexif()
            model, software, orientation = exif[272], exif[305], exif.get(274, 1)
            packet = jpg.info["xmp"]
            size = list(jpg.size)
    root = ET.fromstring(packet.rstrip(b"\x00"))
    description = next(
        (el for el in root.iter(f"{{{RDF}}}Description") if f"{{{DSA}}}Version" in el.attrib),
        None,
    )
    if description is None:
        raise ValueError(f"{path.name}: Leica DSA packet missing")
    attributes = {name: description.attrib[f"{{{DSA}}}{name}"] for name in FIELDS}
    elements = description.findall(f"{{{DSA}}}NormalizedCropCorners/{{{RDF}}}Seq/{{{RDF}}}li")
    corners = np.array([float(el.text) for el in elements], dtype=float)
    if model != "LEICA M10-R" or orientation != 1 or attributes["ValidCropCorners"] != "True":
        raise ValueError(f"{path.name}: this replay requires valid upright M10-R crop coordinates")
    if corners.size != 8 or not np.all(np.isfinite(corners)):
        raise ValueError(f"{path.name}: expected eight finite corner coordinates")
    return {"file": path.name, "sha256": file_hash(path), "size": size, "model": model,
            "software": software, "xmpDSA": attributes, "corners": corners.reshape(4, 2).tolist()}


def angles(photo):
    # The two vertical edges of the crop meet at the vertical vanishing point.
    points = np.column_stack((photo["corners"], np.ones(4)))
    left = np.cross(points[0], points[3])
    right = np.cross(points[1], points[2])
    x, y, w = np.cross(left, right)
    fields = photo["xmpDSA"]
    if not math.isclose(float(fields["TargetAspectRatio"]), 1.5):
        raise ValueError("This angle check uses the landscape 36 × 24 mm reference geometry")
    dx = (x - 0.5 * w) * 36
    dy = (y - 0.5 * w) * 24
    sign = math.copysign(1, dy)
    pitch = -math.degrees(math.atan2(float(fields["FocalLength35mm"]) * w * sign,
                                     math.hypot(dx, dy)))
    roll = math.degrees(math.atan2(dx * sign, dy * sign))
    if max(abs(pitch - float(fields["PitchAngle"])), abs(roll - float(fields["RollAngle"]))) > 0.002:
        raise ValueError(f"{photo['file']}: geometry disagrees with the recorded angles")
    return {"pitchDegrees": round(pitch, 6), "rollDegrees": round(roll, 6)}


def feature_error(src, dst, transform):
    projected = cv2.perspectiveTransform(src[:, None, :], transform)[:, 0, :]
    distances = np.linalg.norm(projected - dst, axis=1)
    return [round(float(n), 3) for n in np.percentile(distances, [50, 90])]


def register_images(before, after, corners):
    first_image = cv2.imread(str(before), cv2.IMREAD_GRAYSCALE)
    second_image = cv2.imread(str(after), cv2.IMREAD_GRAYSCALE)
    if first_image is None or second_image is None:
        raise ValueError(f"Could not read image pair {before.name}, {after.name}")
    h, w = first_image.shape
    out_h, out_w = second_image.shape
    source_quad = np.float32(np.array(corners).reshape(4, 2) * [w - 1, h - 1])
    destination = np.float32([[0, 0], [out_w - 1, 0], [out_w - 1, out_h - 1], [0, out_h - 1]])
    predicted = cv2.getPerspectiveTransform(source_quad, destination)

    # Identify corresponding image features independently of the camera's corners.
    sift = cv2.SIFT_create(nfeatures=3500)
    first, desc1 = sift.detectAndCompute(first_image, None)
    second, desc2 = sift.detectAndCompute(second_image, None)
    if desc1 is None or desc2 is None or len(desc2) < 2:
        raise ValueError(f"{before.name}: insufficient image features")
    pairs = cv2.BFMatcher(cv2.NORM_L2).knnMatch(desc1, desc2, k=2)
    good = [a for a, b in pairs if a.distance < 0.7 * b.distance]
    src = np.float32([first[m.queryIdx].pt for m in good])
    dst = np.float32([second[m.trainIdx].pt for m in good])
    if len(good) < 4:
        raise ValueError(f"{before.name}: insufficient feature matches")
    cv2.setRNGSeed(7)
    fitted, mask = cv2.findHomography(src, dst, cv2.RANSAC, 2.0)
    if fitted is None or mask.sum() < 50:
        raise ValueError(f"{before.name}: insufficient registration inliers")
    src, dst = src[mask.ravel() != 0], dst[mask.ravel() != 0]
    errors = feature_error(src, dst, predicted)
    if errors[1] > 1:
        raise ValueError(f"{before.name}: 90th percentile corner prediction error {errors[1]} px")
    return len(src), errors, feature_error(src, dst, np.eye(3)), feature_error(src, dst, fitted)


def replay_pair(before, after):
    original, corrected = photograph(before), photograph(after)
    if (original["xmpDSA"], original["corners"]) != (corrected["xmpDSA"], corrected["corners"]):
        raise ValueError(f"{before.name} and {after.name} have different source metadata")
    inliers, errors, identity, fitted = register_images(before, after, original["corners"])
    return {"before": original, "after": {"file": after.name, "sha256": corrected["sha256"]},
            "anglesFromCorners": angles(original), "registrationInliers": inliers,
            "errorPxMedianAndP90": {"cameraCorners": errors, "identity": identity, "imageFit": fitted}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--section", type=Path, action="append", required=True, help="Extracted IMG-System section")
    parser.add_argument("--dng", type=Path, required=True, help="Camera-original M10R0324.DNG")
    parser.add_argument("--pair", nargs=2, type=Path, action="append", required=True, metavar=("BEFORE", "AFTER"))
    args = parser.parse_args()
    cv2.setNumThreads(2)
    original = photograph(args.dng)
    report = {"firmware": [firmware(path) for path in args.section], "originalDng": original,
              "originalAnglesFromCorners": angles(original), "pairs": [replay_pair(*pair) for pair in args.pair]}
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
