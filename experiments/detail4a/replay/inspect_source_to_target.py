"""Inspect the colour transform that prepareColour used for a saved capture."""
import argparse
import json
from pathlib import Path

import numpy as np

from m10r_replay import PCS, m10_cm, source_to_target_camera


def array(values, shape):
    result = np.asarray(values, dtype=float).reshape(shape)
    if not np.isfinite(result).all():
        raise ValueError("non-finite capture value")
    return result


def inverse_color_control(capture, neutral, scene_xy, kelvin, current):
    """Change the physical sensor calibration route, matching the current target white."""
    profile = capture["m10rWhiteBalanceProbe1D"]["sourceCalibration"]
    if profile["matrixConvention"] != "rows_from_Camera2_getElement_column_row":
        raise ValueError("unrecognised source matrix convention")
    scale = np.ones(3)
    decision = capture.get("m10rPhotoWhiteBalance", {})
    if decision.get("status") == "APPLIED" or decision.get("sourceCalibrationApplied") is True:
        scale = array(decision["sourceScaleRGB"], 3)
        if np.any(scale <= 0):
            raise ValueError("physical stream scale must be positive")

    def profile_at(index):
        calibration = array(profile[f"calibration{index}"], (3, 3))
        # M10RSourceWhite3N.adaptCalibration stores each scaled element as a Java float.
        calibration = (calibration / scale[:, None]).astype(np.float32).astype(float)
        return calibration @ array(profile[f"color{index}"], (3, 3))

    count = capture.get("sourceCalibrationIlluminantCount")
    if count is None:
        # Earlier sidecars recorded this in the source model name.
        count = {"Camera2_single_illuminant_native_XYZ_D50": 1,
                 "Camera2_dual_illuminant_native_XYZ_D50": 2}.get(capture.get("sourceModel"))
    if count not in (1, 2):
        raise ValueError("expected a single- or dual-illuminant capture profile")
    camera = profile_at(1)
    if count == 2:
        f = float(capture["sourceInterpolationFactor"])
        if not 0 <= f <= 1:
            raise ValueError("invalid source interpolation factor")
        camera = (1 - f) * camera + f * profile_at(2)
    xyz_white = np.linalg.solve(camera, neutral)
    if not np.allclose(xyz_white[:2] / xyz_white.sum(), scene_xy, rtol=0, atol=1e-5):
        raise ValueError("control profile does not reproduce the recorded scene white")
    alternate = m10_cm(kelvin) @ np.linalg.inv(camera)
    alt_white = alternate @ neutral
    if np.any(alt_white <= 0):
        raise ValueError("invalid target neutral from the control profile")
    return ((current @ neutral) / alt_white)[:, None] * alternate


def count_clipping(path, capture, matrix, ceiling):
    data = np.load(path, mmap_mode="r", allow_pickle=False)
    shape = (capture["height"], capture["width"], 3)
    if data.dtype != np.uint16 or data.shape != shape:
        raise ValueError(f"expected uint16 reconstructed RGB in sensor orientation, shape {shape}")
    scale = float(capture["amazeStorageScale"])
    if not np.isfinite(scale) or scale <= 0:
        raise ValueError("invalid AMaZE storage scale")
    upper = np.zeros(3, dtype=np.int64)
    lower = np.zeros(3, dtype=np.int64)
    upper_pixels = lower_pixels = 0
    for row in range(0, data.shape[0], 96):
        rgb = data[row:row + 96].astype(float) / 65535 / scale
        target = rgb @ matrix.T
        high, low = target > ceiling, target < 0
        upper += high.sum(axis=(0, 1))
        lower += low.sum(axis=(0, 1))
        upper_pixels += int(high.any(axis=2).sum())
        lower_pixels += int(low.any(axis=2).sum())
    return dict(upperRGB=upper.tolist(), lowerRGB=lower.tolist(), anyUpper=upper_pixels,
                anyLower=lower_pixels, upperMatchesSidecar=upper.tolist() == capture["neutralDomainClipCounts"])


def inspect(capture, rgb_samples=(), compare=False, rgb16=None):
    source = array(capture["sourceSensorToXYZD50"], (3, 3))
    xy = array([capture["sceneWhiteX"], capture["sceneWhiteY"]], 2)
    kelvin = float(capture["sceneCctKelvinLeicaLocus"])
    neutral = array(capture["sourceSensorNeutral"], 3)
    gains = array(capture["m10rCa9Gains"], 3)
    if np.any(xy <= 0) or xy.sum() >= 1 or not np.isfinite(kelvin) or kelvin <= 0:
        raise ValueError("invalid recorded scene white")
    if np.any(neutral <= 0) or np.any(gains <= 0):
        raise ValueError("expected positive recorded neutral and gains")
    matrix = source_to_target_camera(source, xy, kelvin)
    target_white = matrix @ neutral
    ceiling = 256 / gains
    result = dict(srcToTargetCamera=matrix.tolist(), ca9Ceiling=ceiling.tolist(),
                  mappedNeutral=(target_white / target_white[1]).tolist(),
                  recordedSyntheticNeutral=capture["m10rSyntheticAsShotNeutral"])
    working = capture.get("renderedColor1A", {}).get("targetToWorking")
    if working is not None:
        working = array(working, (3, 3))
        result["unclippedWorkingMinusDirectMatrix"] = (working @ matrix - PCS @ source).tolist()
    if compare:
        alternate = inverse_color_control(capture, neutral, xy, kelvin, matrix)
        result["neutralMatchedInverseColorMatrix"] = alternate.tolist()
    if rgb_samples:
        samples = array(rgb_samples, (-1, 3))
        target = samples @ matrix.T
        result["targetRaw"] = target.tolist()
        if working is not None:
            result["workingAfterCa9"] = (np.clip(target, 0, ceiling) @ working.T).tolist()
            result["directSourceWorking"] = (samples @ (PCS @ source).T).tolist()
        if compare:
            result["alternateTargetRaw"] = (samples @ alternate.T).tolist()
    if rgb16 is not None:
        result["clipping"] = count_clipping(rgb16, capture, matrix, ceiling)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sidecar", type=Path, help="M10R_CAPTURE1B JSON from the same exposure")
    parser.add_argument("--rgb", nargs=3, type=float, action="append", default=[],
                        metavar=("R", "G", "B"), help="demosaiced, linear source RGB in white-level units")
    parser.add_argument("--compare-color-matrix", action="store_true", help="compute a white-matched control")
    parser.add_argument("--rgb16", type=Path, help="exact reconstructed uint16 sensor RGB in .npy format")
    args = parser.parse_args()
    try:
        result = inspect(json.loads(args.sidecar.read_text()), args.rgb, args.compare_color_matrix, args.rgb16)
    except (KeyError, ValueError, OSError, np.linalg.LinAlgError) as error:
        parser.exit(2, f"unable to inspect capture: {error}\n")
    print(json.dumps(result, indent=2, allow_nan=False))
    if result.get("clipping", {}).get("upperMatchesSidecar") is False:
        raise SystemExit(1)
