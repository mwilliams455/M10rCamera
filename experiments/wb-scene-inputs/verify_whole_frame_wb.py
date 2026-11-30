"""Compare archived whole-frame Leica Auto WB with recorded and phone-port selector inputs."""
import argparse
import csv
import hashlib
import io
import json
import math
import statistics
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np

from replay_reference import cases, fit
from verify_reference_calibration import sample_grid, with_bank

SKY = "L1001465.DNG"
FOLIAGE = {"01", "04", "05", "06", "07", "08"}


def read_file(archive, member, expected_hash):
    payload = archive.read(member)
    if hashlib.sha256(payload).hexdigest() != expected_hash:
        raise ValueError(f"Unexpected {member}")
    return payload


def metadata(prefix, tail, directory, scalar):
    root = directory(prefix, struct.unpack_from("<I", prefix, 4)[0], True)
    exif_at = scalar(root, 0x8769)
    exif = directory(prefix, exif_at, True) if exif_at < len(prefix) else directory(tail, 0, True)
    note = directory(prefix, exif[0x927c]["value_or_offset"]+8, True)
    assert root[0x110]["raw"].rstrip(b"\0 ").decode() == "LEICA M10-R"
    ratios = np.frombuffer(root[50728]["raw"], "<u4").reshape(3, 2)
    neutral = ratios[:, 0] / ratios[:, 1]
    return scalar(exif, 0xa403, 3), (256*neutral[1]/neutral).tolist(), scalar(note, 0x35b, 3)


def estimate(ev, training):
    model, low, high, lo_bv, hi_bv = fit(training)
    value = model.intercept + model.slope * ev
    if low <= ev <= high:
        value = max(lo_bv, min(hi_bv, value))
    elif not 12.49185 <= ev <= 14.96579:
        raise ValueError(f"Unsupported EV100 {ev}")
    return math.floor(value+.5)


def main(args):
    sys.path.insert(0, str(args.evidence/"scripts"))
    from leica_camera import stats_to_cells
    from private_info import directory, scalar

    with Path(__file__).with_name("exposures.csv").open() as f:
        exposures = {r["capture"]:r for r in csv.DictReader(f)}
    training = list(cases(args.evidence, exposures))
    by_name = {r["capture"]:r for r in training}
    sky = by_name[SKY]
    anchors = struct.unpack_from("<8H", by_name["L1000755.DNG"]["data"], 0x4c)
    packets, labels = [], []
    def add(name, variant, packet, truth, cct):
        packets.append(packet)
        labels.append((name,variant,truth,cct))

    with zipfile.ZipFile(args.sky_archive) as z:
        cat = next(c for c in json.loads(z.read("evidence/capture_catalog.json")) if c["name"]==SKY)
        base = "evidence/frames/"+SKY
        prefix = read_file(z, base+".metadata.prefix", cat["prefix_sha256"])
        tail = read_file(z, base+".exif_tail.bin", cat["exif_tail_sha256"])
        mode, truth, kelvin = metadata(prefix, tail, directory, scalar)
        assert mode == 0 and np.allclose(truth, sky["truth"]) and kelvin == 6968
        stats = read_file(z, base+".statistics.bin", cat["stats_sha256"])
        grid = stats_to_cells(stats,"pooled").tobytes()
        assert grid == sky["data"][92:]
        add(SKY,"recorded",sky["data"],truth,kelvin)
        for name, controls in (("port",training),("leave_sky_out",[r for r in training if r["group"]!=sky["group"]])):
            h = with_bank(sky["data"][:92],anchors)
            struct.pack_into("<hh",h,0x34,256,estimate(sky["ev"],controls))
            add(SKY,name,h+grid,truth,kelvin)
        if args.sky_packet:
            args.sky_packet.write_bytes(packets[1])

    with zipfile.ZipFile(args.fixtures) as fx, zipfile.ZipFile(args.validation) as val:
        manifest = {r["file"]:r for r in json.loads(fx.read("fixtures/manifest.json"))}
        for rec in json.loads(val.read("results/original_metadata.json")):
            name = Path(rec["FileName"]).stem
            if not rec["FileName"].endswith(".dng") or name not in FOLIAGE:
                continue
            assert rec["WhiteBalance"] == 0 and rec["Model"] == "LEICA M10-R" and rec["WhiteLevel"] == 15000
            file = name+".npz"
            payload = read_file(fx,"fixtures/"+file,manifest[file]["sha256"])
            with np.load(io.BytesIO(payload),allow_pickle=False) as sample:
                assert json.loads(str(sample["metadata"]))["dng_sha256"] == manifest[file]["source_dng_sha256"]
                truth = sample["gains"].tolist()
                np.testing.assert_allclose(256/np.fromstring(rec["AsShotNeutral"],sep=" "),truth,rtol=0,atol=.001)
                grid = sample_grid(sample["sample"])
            ev = math.log2(rec["FNumber"]**2*100/(rec["ExposureTime"]*rec["ISO"]))
            h = with_bank(by_name["01"]["data"][:92], anchors)
            struct.pack_into("<hh", h, 0x34, 256, estimate(ev,training))
            add(name,"port",h+grid,truth,rec["CorrelatedColorTemp"])
            if args.foliage_controls:
                same_body = struct.unpack_from("<8H", by_name["01"]["data"], 0x4c)
                assert same_body == struct.unpack_from("<8H", by_name["03"]["data"], 0x4c)
                original_ir = [struct.unpack_from("<h", by_name[case]["data"], 0x34)[0] for case in ("01","03")]
                for source, bank in (("port_bank", anchors), ("same_body_bank", same_body)):
                    for ir in (256, *original_ir):
                        check = with_bank(h, bank)
                        struct.pack_into("<h", check, 0x34, ir)
                        add(name, f"{source}_ir{ir}", check+grid, truth, rec["CorrelatedColorTemp"])
            if name in by_name:
                assert grid == by_name[name]["data"][92:]
                add(name,"recorded",by_name[name]["data"],truth,rec["CorrelatedColorTemp"])

    if args.manual_check:
        with zipfile.ZipFile(args.manual_check) as z:
            record = json.loads(z.read("evidence/private_info_verification.json"))
            prefix = read_file(z,"evidence/public_dng_prefix.bin",record["prefix_sha256"])
            assert record["dng_sha256"]=="ba35d25d521c7ddbc4feca69c8cdbe071ac65dcd6cf2c93374391bf6f3662b8d"
            mode, _, _ = metadata(prefix,b"",directory,scalar)
            assert mode == 1
            print("RawDB garden excluded: EXIF WhiteBalance=1 (manual)")

    with tempfile.TemporaryDirectory() as out:
        subprocess.run(["java","-m","jdk.compiler/com.sun.tools.javac.Main","-d",out,
                        str(next(args.overlay.rglob("M10RWbSelector3Y.java"))),
                        str(args.evidence/"scripts/SelectorRun.java")],check=True)
        response = subprocess.run(["java","-cp",out,"SelectorRun",str(next(args.overlay.rglob("ca9_default_k3r.bin"))),
                                   str(next(args.overlay.rglob("classification_table3r.bin")))],
                                  input=struct.pack(">I",len(packets))+b"".join(packets),capture_output=True,check=True)
    results = {}
    for (name,variant,truth,kelvin),line in zip(labels,response.stdout.splitlines(),strict=True):
        selected = json.loads(line)
        error = max(abs(math.log2(g/t)) for g,t in zip(selected["rgb"],truth))
        signature = (name,variant)
        assert signature not in results
        results[signature] = (selected,error)
        print(name,variant,"recorded_K",kelvin,"recorded_RGB",np.rint(truth).astype(int).tolist(),
              "replay_RGB",selected["rgb"],"worst_gain_error_stops",round(error,4),
              "measured/total",selected["weightInClassesUsingMeasuredMean"],selected["totalFinalWeight"])
    native = results[SKY,"recorded"][0]
    assert native["rgb"] == [949,256,346] and native["counts"][3]==346 and native["counts"][20]==6
    for variant in ("port","leave_sky_out"):
        assert results[SKY,variant][0]["rgb"] == [949,256,344]
    if args.foliage_controls:
        for name in sorted({variant for _,variant in results if "_ir" in variant}):
            values = [results[capture,name][1] for capture in FOLIAGE]
            print(name, "median", round(statistics.median(values),4), "worst", round(max(values),4))
    errors = [results[name,"port"][1] for name in FOLIAGE]
    print("Six foliage frames: median and worst errors in stops",round(statistics.median(errors),4),round(max(errors),4))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("evidence","overlay","fixtures","validation","sky_archive"):
        p.add_argument(key,type=Path)
    p.add_argument("--manual-check",type=Path,help="MFMGAIN2N archive, to verify why the RawDB garden was excluded")
    p.add_argument("--sky-packet",type=Path,help="Optional output for replaying the data against the Android adapter")
    p.add_argument("--foliage-controls",action="store_true",help="Compare recorded body calibration and two IR settings from other exposures")
    main(p.parse_args())
