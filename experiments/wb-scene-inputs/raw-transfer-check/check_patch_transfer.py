"""Check the October Xiaomi main-camera profile against measured RAW from other lenses.

Usage: python check_patch_transfer.py DIRECTORY_WITH_CAPTURE_JSON result.json
Requires NumPy and SciPy. Raw green alone determines registration. Alternate cells
are reserved for evaluation. The four lenses need not have the same exposure.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

import numpy as np
from scipy.optimize import differential_evolution

MAIN_GAIN = np.array([1.4546635714157108, 1.0, 1.18546551184976])
# Pairs are fixed by capture time, before comparing colour. The six
# wide/ultrawide/supertele evening combinations share one scene.
GROUPS = [
    (["110737", "110749"], ["110806", "110818"]),
    (["113853", "113905"], ["113925", "113938"]),
    (["204224", "204256"], ["204241", "204322", "204336"]),
]
TEMPERATURES = (2856, 3500, 4500, 5500, 6504)


def load_source(root, time):
    files = list(root.rglob("IMG_20261018_" + time + "_M10R_CAPTURE1B.json"))
    by_hash = {hashlib.sha256(p.read_bytes()).hexdigest(): p for p in files}
    if len(by_hash) != 1:
        raise ValueError(f"Expected one unambiguous capture for {time}")
    digest, file = next(iter(by_hash.items()))
    capture = json.loads(file.read_text())
    raw = capture["photographicRawResponse2S"]
    assert raw["channelOrder"] == "R,Gr,Gb,B" and raw["frameTimestampMatched"]
    height, width = raw["gridRows"], raw["gridColumns"]
    shape = (height, width, 4)
    pixels = np.asarray(raw["blackSubtractedSumsCellMajor"]).reshape(shape)
    pixels = pixels / np.asarray(raw["sampleCounts"]).reshape(height, width, 1)
    rgb = np.stack((pixels[:, :, 0], pixels[:, :, 1:3].mean(axis=2), pixels[:, :, 3]), axis=2)
    clipped = np.asarray(raw["nearWhite98PercentCellMajor"]).reshape(shape).any(axis=2)
    sensor_width = float(re.search(r"swum=(\d+)", raw["physicalDescriptor"])[1]) / 1000
    fov = sensor_width / raw["phoneFocalLengthMm"]
    cal = capture["m10rWhiteBalanceProbe1D"]["sourceCalibration"]
    matrices = {cal["referenceIlluminant" + str(i)]: (np.asarray(cal["calibration" + str(i)]),
                                                      np.asarray(cal["color" + str(i)])) for i in (1, 2)}
    return dict(time=time, digest=digest, rgb=rgb, clipped=clipped, fov=fov, matrices=matrices)


def axis_overlap(n, scale, offset):
    # Each row contains the fractional overlaps of a wide-grid cell with all
    # narrow-grid cells. Both cell boundaries are in narrow-grid coordinates.
    boundaries = (np.arange(n + 1) - n / 2 - offset) / scale + n / 2
    idx = np.arange(n)
    return np.maximum(0, np.minimum(boundaries[1:, None], idx + 1)
                      - np.maximum(boundaries[:-1, None], idx)) * scale


def comparison_area(wide, narrow, params):
    dx, dy, relative_scale = params
    height, width = wide["rgb"].shape[:2]
    scale = narrow["fov"] / wide["fov"] * relative_scale
    ax, ay = axis_overlap(width, scale, dx), axis_overlap(height, scale, dy)
    weighted = np.stack([ay @ channel @ ax.T for channel in narrow["rgb"].transpose(2, 0, 1)], axis=2)
    mask = (ay.sum(axis=1)[:, None] * ax.sum(axis=1) >= 0.999) & ~wide["clipped"]
    mask &= ay @ narrow["clipped"].astype(float) @ ax.T < 1e-8
    mask &= (wide["rgb"][:, :, 1] >= 8) & (weighted[:, :, 1] >= 8)
    return weighted, mask


def green_check(a, b, mask):
    x, y = np.log2(a[:, :, 1][mask]), np.log2(b[:, :, 1][mask])
    if len(x) < 5 or min(np.std(x), np.std(y)) < 0.02:
        return len(x), 0.0, 0.0
    corr = float(np.corrcoef(x, y)[0, 1])
    spread = min(np.ptp(np.percentile(x, [10, 90])), np.ptp(np.percentile(y, [10, 90])))
    return len(x), corr, float(spread)


def camera_matrix(frame, k):
    warm = (1 / k - 1 / 6504) / (1 / 2856 - 1 / 6504)
    a, d = frame["matrices"][17], frame["matrices"][21]
    return (1 - warm) * (d[0] @ d[1]) + warm * (a[0] @ a[1])


def score(source, reference, transform, gain):
    predicted = (source * gain) @ transform.T
    if not np.all(predicted > 0) or not np.all(reference > 0):
        return None
    chroma = np.log2(predicted / predicted[:, 1:2]) - np.log2(reference / reference[:, 1:2])
    return round(float(np.median(np.abs(chroma[:, [0, 2]]).max(axis=1))), 4)


def evaluate(main, peer, training_parity=0, fixed_optical_scale=False):
    wide, narrow = sorted((main, peer), key=lambda f: -f["fov"])
    positions = np.indices(wide["rgb"].shape[:2]).sum(axis=0)
    training = positions % 2 == training_parity

    def loss(params):
        patch, mask = comparison_area(wide, narrow, params)
        count, corr, spread = green_check(wide["rgb"], patch, mask & training)
        if count < 6 or spread < 0.4:
            return 2.0
        # A modest penalty avoids fragile fits with tiny overlap.
        return 1 - corr + 0.1 / np.sqrt(count)

    scale_range = (1, 1) if fixed_optical_scale else (0.86, 1.14)
    best = differential_evolution(loss, [(-3.5, 3.5), (-2.5, 2.5), scale_range],
                                  seed=42, popsize=10, maxiter=45, tol=0.001)
    patch, mask = comparison_area(wide, narrow, best.x)
    held = mask & ~training
    count, corr, spread = green_check(wide["rgb"], patch, held)
    tr_count, tr_corr, tr_spread = green_check(wide["rgb"], patch, mask & training)
    passed = min(tr_count, count) >= 6 and min(corr, tr_corr) >= 0.75 and min(spread, tr_spread) >= 0.4
    row = dict(main=main["time"], peer=peer["time"], registration_pass=bool(passed),
               training_cells=tr_count, check_cells=count, training_green_correlation=round(tr_corr, 4),
               check_green_correlation=round(corr, 4), check_green_spread_stops=round(spread, 4),
               geometry=np.round(best.x, 4).tolist())
    if passed:
        source, reference = (wide["rgb"][held], patch[held]) if wide is main else (patch[held], wide["rgb"][held])
        errors = {}
        for kelvin in TEMPERATURES:
            transform = camera_matrix(peer, kelvin) @ np.linalg.inv(camera_matrix(main, kelvin))
            errors[kelvin] = [score(source, reference, transform, gain) for gain in (np.ones(3), MAIN_GAIN)]
        row["median_worst_channel_error_stops_baseline_then_150"] = errors
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_dir", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    times = {time for pair in GROUPS for side in pair for time in side}
    captures = {time: load_source(args.source_dir, time) for time in sorted(times)}
    rows = [evaluate(captures[m], captures[p]) for left, right in GROUPS for m in left for p in right]
    sensitivity = {}
    for label, parity, fixed_scale in (("opposite_cells", 1, False), ("fixed_optical_scale", 0, True)):
        sensitivity[label] = [evaluate(captures[m], captures[p], parity, fixed_scale)
                              for left, right in GROUPS for m in left for p in right]
    values = dict(input_sha256={k: v["digest"] for k, v in captures.items()}, pairs=rows,
                  sensitivity=sensitivity)
    args.output.write_text(json.dumps(values, indent=2) + "\n")


if __name__ == "__main__":
    main()
