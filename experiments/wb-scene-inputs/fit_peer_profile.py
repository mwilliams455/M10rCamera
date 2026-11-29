"""Fit a source-sensor scale from short sequences recorded with a second camera."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


def check_originals(data, directory):
    paths = {p.name: p for p in directory.rglob("*_M10R_CAPTURE1B.json")}
    for sequence in data["sequences"]:
        for role in ("source", "peer"):
            for entry in sequence[role]:
                payload = paths[entry["file"]].read_bytes()
                if hashlib.sha256(payload).hexdigest() != entry["sha256"]:
                    raise ValueError(f"Unexpected capture {entry['file']}")
                j = json.loads(payload)
                raw = j["photographicRawResponse2S"]
                assert raw["frameTimestampMatched"] and raw["imageTimestampNs"] == raw["resultTimestampNs"]
                assert [j["sceneWhiteX"], j["sceneWhiteY"]] == entry["xy"]
                assert j["sceneCctKelvinLeicaLocus"] == entry["kelvin"] and j["sourceSensorNeutral"] == entry["neutral"]
                if role == "source":
                    assert raw["physicalFingerprint"] == data["physicalFingerprint"]
                    c = j["m10rWhiteBalanceProbe1D"]["sourceCalibration"]
                    products = {c[f"referenceIlluminant{i}"]: np.array(c[f"calibration{i}"]) @ c[f"color{i}"]
                                for i in (1, 2) if c.get(f"referenceIlluminant{i}") is not None}
                    assert set(products) == {p["illuminantId"] for p in data["sourceEndpoints"]}
                    for endpoint in data["sourceEndpoints"]:
                        np.testing.assert_array_equal(products[endpoint["illuminantId"]], endpoint["xyzToCamera"])


def source_matrix(endpoints, kelvin):
    if len(endpoints) not in (1, 2) or not np.isfinite(kelvin) or kelvin <= 0:
        raise ValueError("Expected one or two source profiles and a positive peer temperature")
    ordered = sorted(endpoints, key=lambda p: p["kelvin"])
    warm, cool = ordered[0], ordered[-1]
    a, d = np.asarray(warm["xyzToCamera"]), np.asarray(cool["xyzToCamera"])
    if a.shape != (3, 3) or d.shape != (3, 3):
        raise ValueError("Expected 3 by 3 camera matrices")
    if len(ordered) == 1:
        return a
    ka, kd = warm["kelvin"], cool["kelvin"]
    if not 0 < ka <= kd:
        raise ValueError("Invalid calibration temperature")
    if ka == kd:
        if not np.array_equal(a, d):
            raise ValueError("Different source profiles at the same temperature")
        return a
    weight = np.clip((1/kelvin - 1/kd) / (1/ka - 1/kd), 0, 1)
    return d + weight * (a-d)


def fit(data):
    """Equal sequence weights prevent bursts dominating the fit."""
    if not data["sequences"]:
        raise ValueError("No calibration sequences")
    sequence_logs = []
    for sequence in data["sequences"]:
        values = []
        for source in sequence["source"]:
            white = np.array(source["neutral"])
            for peer in sequence["peer"]:
                x, y = peer["xy"]
                xyz = np.array([x/y, 1, (1-x-y)/y])
                expected = source_matrix(data["sourceEndpoints"], peer["kelvin"]) @ xyz
                ratio = (expected / expected[1]) / (white / white[1])
                if not np.all(np.isfinite(ratio) & (ratio > 0)):
                    raise ValueError("Nonpositive or nonfinite source ratio")
                values.append(np.log(ratio))
        if not values:
            raise ValueError("Each sequence requires source and peer measurements")
        sequence_logs.append(np.mean(values, axis=0))
    return np.exp(np.mean(sequence_logs, axis=0)), sequence_logs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sequences", type=Path)
    parser.add_argument("--capture-dir", type=Path, help="Validate the extracted metadata against original sidecars")
    parser.add_argument("--check-registry", type=Path, help="Compare with the profile bundled in the patched app")
    args = parser.parse_args()
    data = json.loads(args.sequences.read_text())
    if args.capture_dir:
        check_originals(data, args.capture_dir)
    scale, groups = fit(data)
    print("All sequences", scale)
    if len(groups) > 1:
        for i in range(len(groups)):
            print("Omitting sequence", i + 1, np.exp(np.mean(np.delete(groups, i, axis=0), axis=0)))
    if args.check_registry:
        item = json.loads(args.check_registry.read_text())[data["streamId"]]
        assert item["physicalFingerprint"] == data["physicalFingerprint"] and item["id"] == data["profileId"]
        np.testing.assert_allclose(item["sourceScaleRGB"], scale, atol=1e-12, rtol=0)
