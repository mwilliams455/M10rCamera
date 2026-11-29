"""Compare target-camera calibrations on 14 prior and eight further Leica Auto WB captures."""
import argparse
import csv
import hashlib
import io
import json
import math
import statistics
import struct
import subprocess
import tempfile
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np
from replay_reference import cases, fit


def with_bank(data, anchors):
    packet = bytearray(data)
    struct.pack_into("<8H", packet, 0x4c, *anchors)
    return packet


def sample_grid(image):
    height, width = image.shape[:2]
    grid = np.empty((16, 22, 4), dtype=">u4")
    grid[:, :, 0] = 1
    for row in range(16):
        for col in range(22):
            pixels = image[row*height//16:(row+1)*height//16, col*width//22:(col+1)*width//22]
            target_codes = pixels.astype(float) * (15000.0 / 65535)
            grid[row, col, 1:] = np.floor(target_codes.mean(axis=(0, 1)))
    return grid.tobytes()


def check(evidence, overlay, fixtures, validation, bright=False):
    with Path(__file__).with_name("exposures.csv").open() as f:
        exposures = {r["capture"]: r for r in csv.DictReader(f)}
    prior = {r["capture"]: r for r in cases(evidence, exposures)}
    model, low, high, min_bv, max_bv = fit(prior.values())
    banks = {
        "initializer": (9358,10446,10365,4887,5260,10533,10464,7385),
        "body_A": struct.unpack_from("<8H", prior["L1000755.DNG"]["data"], 0x4c),
        "body_B": struct.unpack_from("<8H", prior["01"]["data"], 0x4c),
    }
    assert banks["body_A"] == (8687,10331,10242,3437,4826,9848,9812,4962)
    packets, cases_to_score = [], []

    bright_results = {}

    def submit(packet, truth, control):
        for bank, anchors in banks.items():
            packets.append(with_bank(packet, anchors))
            cases_to_score.append((control, bank, truth))

    for r in prior.values():
        submit(r["data"], r["truth"], "recorded")
    with zipfile.ZipFile(fixtures) as src, zipfile.ZipFile(validation) as ref:
        manifest = {a["file"]: a for a in json.loads(src.read("fixtures/manifest.json"))}
        originals = [a for a in json.loads(ref.read("results/original_metadata.json"))
                     if a["FileName"].endswith(".dng")]
        assert len(originals) == 10 and len({a["SerialNumber"] for a in originals}) == 1
        for meta in originals:
            assert meta["WhiteBalance"] == 0 and meta["WhiteLevel"] == 15000
            name = Path(meta["FileName"]).stem
            m = manifest[name + ".npz"]
            payload = src.read("fixtures/" + m["file"])
            assert hashlib.sha256(payload).hexdigest() == m["sha256"]
            with np.load(io.BytesIO(payload), allow_pickle=False) as data:
                assert json.loads(str(data["metadata"]))["dng_sha256"] == m["source_dng_sha256"]
                grid = sample_grid(data["sample"])
                truth = data["gains"].tolist()
            assert np.allclose(256 / np.fromstring(meta["AsShotNeutral"], sep=" "), truth, rtol=0, atol=.001)
            if name in prior:
                assert grid == prior[name]["data"][92:]
                continue
            header = bytearray(prior["01"]["data"][:92])
            struct.pack_into("<hh", header, 0x34, 256, 256)
            submit(header + grid, truth, "fixed")
            ev = math.log2(meta["FNumber"]**2 * 100 / (meta["ExposureTime"] * meta["ISO"]))
            if low <= ev <= high:
                estimate = max(min_bv, min(max_bv, model.intercept + model.slope * ev))
                struct.pack_into("<h", header, 0x36, math.floor(estimate + .5))
                submit(header + grid, truth, "exposure")
            elif bright and name in {"04", "10"}:
                if ev <= high:
                    raise ValueError("Expected a held-out capture above the fit interval")
                linear = math.floor(model.intercept + model.slope * ev + 0.5)
                for label, value in (("fixed", 256), ("ceiling", int(max_bv)), ("linear", linear)):
                    struct.pack_into("<hh", header, 0x34, 256, value)
                    packet = with_bank(header + grid, banks["body_A"])
                    bright_results[len(packets)] = (name, label, ev, value)
                    packets.append(packet)
                    cases_to_score.append(("bright", "body_A", truth))

    with tempfile.TemporaryDirectory() as out:
        subprocess.run(["java", "-m", "jdk.compiler/com.sun.tools.javac.Main", "-d", out,
                        str(next(overlay.rglob("M10RWbSelector3Y.java"))),
                        str(evidence / "scripts/SelectorRun.java")], check=True)
        reply = subprocess.run(["java", "-cp", out, "SelectorRun",
                                str(next(overlay.rglob("ca9_default_k3r.bin"))),
                                str(next(overlay.rglob("classification_table3r.bin")))],
                               input=struct.pack(">I", len(packets)) + b"".join(packets),
                               capture_output=True, check=True)
    groups = defaultdict(list)
    observed = {}
    for i, ((controls, bank, truth), line) in enumerate(zip(cases_to_score, reply.stdout.splitlines(), strict=True)):
        selected = json.loads(line)
        rgb = selected["rgb"]
        error = max(abs(math.log2(g / t)) for g, t in zip(rgb, truth))
        if i in bright_results:
            name, label, ev, value = bright_results[i]
            measured = selected["weightInClassesUsingMeasuredMean"]
            observed[name, label] = (rgb, measured)
            print(f"{name} EV100={ev:.2f} {label:7} estimatedInput={value} target={rgb} "
                  f"asShot={truth} maxError={error:.4f} stop measuredWeight={measured}")
        else:
            groups[controls, bank].append(error)
    if bright:
        expected = {
            ("04", "fixed"): ([789, 256, 422], 26), ("04", "ceiling"): ([897, 256, 385], 39),
            ("04", "linear"): ([862, 256, 412], 61), ("10", "fixed"): ([851, 256, 387], 72),
            ("10", "ceiling"): ([862, 256, 387], 93), ("10", "linear"): ([862, 256, 390], 92),
        }
        if observed != expected:
            raise ValueError(f"Bright reference regression: {observed}")
    for (controls, bank), errors in groups.items():
        print(f"{controls:9} {bank:12} n={len(errors):2} median={statistics.median(errors):.4f} "
              f"worst={max(errors):.4f} stop")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("evidence", "overlay", "fixtures", "validation"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--bright", action="store_true", help="Also replay two held-out bright Auto WB files")
    args = cli.parse_args()
    check(args.evidence, args.overlay, args.fixtures, args.validation, args.bright)
