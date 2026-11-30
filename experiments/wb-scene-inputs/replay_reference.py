"""Score the ExtBv trial against the existing 12 MP reference casebooks."""
import argparse
import csv
import gzip
import hashlib
import json
import math
import statistics
import struct
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path

RECORD_SIZE = 92 + 352 * 16


def cases(evidence, exposures):
    for name, result in (("leica_dng", "leica"), ("leica_second_body", "second_body")):
        primary = name == "leica_dng"
        source = (evidence / "casebooks" / name).with_suffix(".bin.gz")
        data = gzip.decompress(source.read_bytes())
        receipt = json.loads((evidence / "casebooks" / (name + ".json")).read_text())
        if hashlib.sha256(data).hexdigest() != receipt["input_sha256"]:
            raise ValueError(f"Input hash mismatch for {name}")
        meta = json.loads((evidence / "results" / (result + ".json")).read_text())
        if len(meta) != struct.unpack_from(">I", data)[0] or len(data) != 4 + len(meta) * RECORD_SIZE:
            raise ValueError(f"Invalid casebook length for {name}")
        for i, row in enumerate(meta):
            if row["reduction"] != "pooled":
                continue
            if primary:
                if row["mode"] != 1 or row["experiment"] != "flag_conditioned_image_black":
                    continue
                capture, gains = row["name"], row["gains"]
            else:
                if row["bank"] != "own":
                    continue
                capture, gains = row["sample"], row["asShotGains"]
            ex = exposures[capture]
            ev = math.log2(float(ex["aperture"])**2 * 100 / (float(ex["seconds"]) * int(ex["iso"])))
            start = 4 + i * RECORD_SIZE
            yield dict(capture=capture, group=ex["scene_group"], ev=ev, bv=row["extBv"],
                       truth=gains, oracle=row["rgb"], data=data[start:start + RECORD_SIZE])


def fit(training):
    groups = defaultdict(list)
    for row in training:
        groups[row["group"]].append(row)
    points = [(statistics.median(r["ev"] for r in rows), statistics.median(r["bv"] for r in rows))
              for rows in groups.values()]
    x, y = zip(*points)
    fit = statistics.linear_regression(x, y)
    return fit, min(x), max(x), min(y), max(y)


def evaluate(evidence, overlay):
    with Path(__file__).with_name("exposures.csv").open() as f:
        exposures = {r["capture"]: r for r in csv.DictReader(f)}
    rows = list(cases(evidence, exposures))
    if len(rows) != 14 or {r["capture"] for r in rows} != set(exposures):
        raise ValueError("Expected the 14 named exposures")
    chosen, requests = [], []
    for row in rows:
        model, low, high, min_bv, max_bv = fit([r for r in rows if r["group"] != row["group"]])
        estimate = math.floor(max(min_bv, min(max_bv, model.intercept + model.slope * row["ev"])) + 0.5)
        for label in ("fixed", "estimated", "recorded"):
            packet = bytearray(row["data"])
            if label != "recorded":
                struct.pack_into("<hh", packet, 0x34, 256, estimate if label == "estimated" else 256)
            chosen.append((row, label, low <= row["ev"] <= high))
            requests.append(packet)
    with tempfile.TemporaryDirectory() as out:
        selector = next(overlay.rglob("M10RWbSelector3Y.java"))
        config = next(overlay.rglob("ca9_default_k3r.bin"))
        table = next(overlay.rglob("classification_table3r.bin"))
        subprocess.run(["java", "-m", "jdk.compiler/com.sun.tools.javac.Main", "-d", out, str(selector),
                        str(evidence / "scripts" / "SelectorRun.java")], check=True)
        reply = subprocess.run(["java", "-cp", out, "SelectorRun", str(config), str(table)],
                               input=struct.pack(">I", len(requests)) + b"".join(requests),
                               capture_output=True, check=True)
    errors = defaultdict(list)
    for (row, label, in_range), line in zip(chosen, reply.stdout.splitlines(), strict=True):
        gains = json.loads(line)["rgb"]
        if label == "recorded" and gains != row["oracle"]:
            raise ValueError(f"Recorded-input output mismatch for {row['capture']}")
        error = max(abs(math.log2(x / y)) for x, y in zip(gains, row["truth"]))
        if in_range:
            errors[label].append(error)
    for label, values in errors.items():
        print(f"{label:10s} in-range captures {len(values):2d}, worst {max(values):.6f} stop")
    model, *limits = fit(rows)
    print(f"All-scene fit: intercept {model.intercept:.12f}, slope {model.slope:.12f}, limits {limits}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path, help="Extracted M10R_12MP_WB_Replay_Evidence_20261129.zip")
    parser.add_argument("overlay", type=Path, help="checkpoints/contrast4b/overlay")
    args = parser.parse_args()
    evaluate(args.evidence, args.overlay)
