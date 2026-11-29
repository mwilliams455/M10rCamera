"""Score predicted sensor chromaticities against independently measured RAW patches."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from inspect_source_to_target import inspect


def ratio_error(predicted, measured):
    """Exposure-independent R/G and B/G error in stops, before clipping or white balance."""
    valid = np.isfinite(measured).all(axis=1) & (measured > 0).all(axis=1)
    positive = np.isfinite(predicted).all(axis=1) & (predicted > 0).all(axis=1)
    scored = valid & positive
    result = dict(measuredPatches=len(measured), scored=int(scored.sum()),
                  invalidMeasurements=int((~valid).sum()),
                  invalidPredictions=int((valid & ~positive).sum()),
                  medianWorstChannelStops=None, signedMedianRedGreenStops=None,
                  signedMedianBlueGreenStops=None)
    if scored.any():
        p, m = predicted[scored], measured[scored]
        difference = np.log2(p[:, [0, 2]] / p[:, [1]]) - np.log2(m[:, [0, 2]] / m[:, [1]])
        result["medianWorstChannelStops"] = float(np.median(np.abs(difference).max(axis=1)))
        result["signedMedianRedGreenStops"], result["signedMedianBlueGreenStops"] = np.median(difference, axis=0).tolist()
    return result


def as_triplets(chromaticities):
    return np.column_stack((chromaticities[:, 0], np.ones(len(chromaticities)), chromaticities[:, 1]))


def benchmark(path):
    data = json.loads(path.read_text())
    output = {}
    for check, pairs in data["checks"].items():
        variants = {}
        for name in ("current", "calibrated"):
            rows = []
            for pair in pairs:
                main, peer = (data["frames"][pair[k]] for k in ("main", "peer"))
                # Only the tested physical source has a fitted calibration.
                source_matrix = np.asarray(main[name])
                peer_matrix = np.asarray(peer["current"])
                ratios = np.asarray(pair["ratios"])
                source, observed = as_triplets(ratios[:, :2]), as_triplets(ratios[:, 2:])
                predicted_target, peer_target = source @ source_matrix.T, observed @ peer_matrix.T
                source_white = source_matrix @ main["neutral"]
                peer_white = peer_matrix @ peer["neutral"]
                # Project into the actual peer sensor's coordinates to score its recorded RAW.
                peer_prediction = source @ np.linalg.solve(peer_matrix, source_matrix).T
                tests = (ratio_error(predicted_target, peer_target),
                         ratio_error(peer_prediction, observed),
                         ratio_error(predicted_target / source_white, peer_target / peer_white))
                if any(t["scored"] != len(source) for t in tests):
                    raise ValueError(f"unscorable archived patch in {pair['main']} / {pair['peer']}")
                rows.append([t["medianWorstChannelStops"] for t in tests])
            medians = np.median(rows, axis=0).tolist()
            variants[name] = dict(zip(("targetDisagreementStops", "measuredPeerErrorStops",
                                       "neutralRelativeTargetDisagreementStops"), medians))
            variants[name]["targetDisagreementByPair"] = [row[0] for row in rows]
        output[check] = dict(acceptedPairs=len(pairs), patchComparisons=sum(len(p["ratios"]) for p in pairs),
                             **variants)
    return output


def score_paired_raw(sidecar, patches, reference_sidecar=None):
    diagnostics = json.loads(sidecar.read_text())
    transform = np.asarray(inspect(diagnostics)["srcToTargetCamera"])
    if reference_sidecar is not None:
        reference = np.asarray(inspect(json.loads(reference_sidecar.read_text()))["srcToTargetCamera"])
        transform = np.linalg.solve(reference, transform)
    fields = [f"{camera}_{color}" for camera in ("source", "reference") for color in ("r", "g", "b")]
    with patches.open(newline="") as stream:
        reader = csv.DictReader(stream)
        if any(k not in (reader.fieldnames or []) for k in fields):
            raise ValueError(f"CSV needs columns {', '.join(fields)}")
        values = np.asarray([[float(row[k]) for k in fields] for row in reader])
    if values.size == 0:
        raise ValueError("empty patch file")
    source, measured = values[:, :3], values[:, 3:]
    usable = np.isfinite(source).all(axis=1) & (source > 0).all(axis=1)
    result = ratio_error(source[usable] @ transform.T, measured[usable])
    result.update(totalRows=len(values), invalidSourceMeasurements=int((~usable).sum()))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    archive = commands.add_parser("benchmark", help="repeat the registered lens-switch comparisons")
    archive.add_argument("fixture", type=Path)
    paired = commands.add_parser("paired", help="predict the measured RAW from matching, unclipped patches")
    paired.add_argument("sidecar", type=Path, help="phone capture JSON")
    paired.add_argument("patches", type=Path, help="CSV with source and reference linear RAW patch means")
    paired.add_argument("--reference-sidecar", type=Path, help="supply only if the measured reference is another phone")
    args = parser.parse_args()
    try:
        result = (benchmark(args.fixture) if args.command == "benchmark"
                  else score_paired_raw(args.sidecar, args.patches, args.reference_sidecar))
    except (KeyError, ValueError, OSError, np.linalg.LinAlgError) as error:
        parser.exit(2, f"unable to score measurements: {error}\n")
    print(json.dumps(result, indent=2, allow_nan=False))
    if args.command == "paired" and result["scored"] == 0:
        raise SystemExit(1)
