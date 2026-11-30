"""Score both approaches against the as-shot white balance of 22 different Leica captures."""
import argparse
import csv
import io
import json
import math
import statistics
import struct
import subprocess
import tempfile
import zipfile
from pathlib import Path

import numpy as np

from replay_reference import cases
from verify_reference_calibration import sample_grid, with_bank
from verify_whole_frame_wb import estimate, FOLIAGE, read_file


def captures(evidence, fixtures, validation):
    with Path(__file__).with_name("exposures.csv").open() as f:
        exposures = {r["capture"]: r for r in csv.DictReader(f)}
    training = list(cases(evidence, exposures))
    frames = {r["capture"]: r for r in training}
    with zipfile.ZipFile(fixtures) as fx, zipfile.ZipFile(validation) as va:
        manifest = {r["file"]: r for r in json.loads(fx.read("fixtures/manifest.json"))}
        for rec in json.loads(va.read("results/original_metadata.json")):
            if not rec["FileName"].endswith(".dng"):
                continue
            name = Path(rec["FileName"]).stem
            assert rec["Model"] == "LEICA M10-R" and rec["WhiteBalance"] == 0 and rec["WhiteLevel"] == 15000
            m = manifest[name + ".npz"]
            with np.load(io.BytesIO(read_file(fx, "fixtures/" + m["file"], m["sha256"])), allow_pickle=False) as f:
                assert json.loads(str(f["metadata"]))["dng_sha256"] == m["source_dng_sha256"]
                grid, truth = sample_grid(f["sample"]), f["gains"].tolist()
            np.testing.assert_allclose(256 / np.fromstring(rec["AsShotNeutral"], sep=" "), truth, rtol=0, atol=.001)
            if name in frames:
                assert frames[name]["data"][92:] == grid
                continue
            ev = math.log2(rec["FNumber"]**2 * 100 / (rec["ISO"] * rec["ExposureTime"]))
            frames[name] = dict(data=frames["01"]["data"][:92] + grid, truth=truth, ev=ev)
    assert len(frames) == 22
    anchors = struct.unpack_from("<8H", frames["L1000755.DNG"]["data"], 0x4c)
    for name, row in frames.items():
        packet = with_bank(row["data"], anchors)
        struct.pack_into("<hh", packet, 0x34, 256, estimate(row["ev"], training))
        yield name, row["truth"], packet


def verify(args):
    frames = list(captures(args.evidence, args.fixtures, args.validation))
    with tempfile.TemporaryDirectory() as dst:
        subprocess.run(["java", "-m", "jdk.compiler/com.sun.tools.javac.Main", "-d", dst,
                        str(next(args.overlay.rglob("M10RWbSelector3Y.java"))),
                        str(Path(__file__).with_name("CheckIrRange.java"))], check=True)
        run = subprocess.run(["java", "-cp", dst, "com.particlesdevs.photoncamera.m10r.CheckIrRange",
                              str(next(args.overlay.rglob("ca9_default_k3r.bin"))),
                              str(next(args.overlay.rglob("classification_table3r.bin")))],
                             input=struct.pack(">I", len(frames)) + b"".join(row[2] for row in frames),
                             capture_output=True, check=True)
    stats = {True: [], False: []}
    total = 0
    for (name, truth, _), line in zip(frames, run.stdout.splitlines(), strict=True):
        row = json.loads(line)
        assert row["candidate"] and row["supported"] == row["states"]
        total += row["states"]
        errors = [max(abs(math.log2(a / b)) for a, b in zip(row[k], truth)) for k in ("fixed", "candidate")]
        stats[name in FOLIAGE].append(errors)
        print(name, row["fixed"], row["candidate"], *(round(v, 5) for v in errors), "span", round(row["span"], 5))
    for group, records in stats.items():
        print("foliage" if group else "remaining frames", len(records), "fixed / range median and worst",
              [(round(statistics.median(col), 5), round(max(col), 5)) for col in zip(*records)])
    print("Full-selector control comparisons passed:", total)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("evidence", "overlay", "fixtures", "validation"):
        p.add_argument(name, type=Path)
    verify(p.parse_args())
