"""Audit DNG colour transforms and selector support on the two 12 MP field captures."""
import argparse
import csv
import hashlib
import io
import json
import math
import struct
import subprocess
import tempfile
import zipfile
from pathlib import Path

import numpy as np
from PIL.TiffImagePlugin import ImageFileDirectory_v2

from replay_reference import cases, fit
from verify_reference_calibration import sample_grid, with_bank

BRADFORD = np.array([[.8951, .2664, -.1614], [-.7502, 1.7135, .0367], [.0389, -.0685, 1.0296]])


def xyz(x, y):
    return np.array([x / y, 1., (1 - x - y) / y])


def uv(x, y):
    return np.array([4 * x, 6 * y]) / (-2 * x + 12 * y + 3)


def mix(first, second, fraction):
    return (1 - fraction) * first + fraction * second


def unit(rgb):
    return rgb / rgb[1]


def transform(rgb, matrix):
    return np.stack([r * rgb[:, 0] + g * rgb[:, 1] + b * rgb[:, 2] for r, g, b in matrix], axis=1)


def transforms(sidecar, index):
    fraction = index / 128
    c = sidecar["m10rWhiteBalanceProbe1D"]["sourceCalibration"]
    target = {x["reportedIlluminantId"]: np.array(x["targetColorMatrix"]).reshape(3, 3)
              for x in sidecar["m10rWbSelector3Y"]["profiles"]}
    def endpoint(field, illuminant):
        i = next(i for i in ("1", "2") if c["referenceIlluminant" + i] == illuminant)
        return np.array(c[field + i])
    def blend(field):
        return mix(endpoint(field, 21), endpoint(field, 17), fraction)
    cal, color, forward = [blend(key) for key in ("calibration", "color", "forward")]
    source = mix(endpoint("calibration", 21) @ endpoint("color", 21),
                 endpoint("calibration", 17) @ endpoint("color", 17), fraction)
    np.testing.assert_allclose(source, cal @ color, rtol=0, atol=1e-12)
    target = mix(target[21], target[17], fraction)
    d50 = xyz(.3457, .3585)
    forward = np.diag(d50 / (forward @ np.ones(3))) @ forward
    # A-D65 interpolation in 1960 uv is an explicit comparison assumption.
    u, v = mix(uv(.31270, .32900), uv(.44757, .40745), fraction)
    denom = 2 * u - 8 * v + 4
    nominal = xyz(3 * u / denom, 2 * v / denom)
    vendor = unit(np.linalg.solve(source, sidecar["sourceSensorNeutral"]))
    out = {"colour": target @ np.linalg.inv(source)}
    for label, white in (("forward_nominal", nominal), ("forward_phone_white", vendor)):
        adaptation = np.linalg.solve(BRADFORD, np.diag((BRADFORD @ white) / (BRADFORD @ d50)) @ BRADFORD)
        out[label] = target @ adaptation @ forward @ np.diag(1 / (color @ white)) @ np.linalg.inv(cal)
        np.testing.assert_allclose(out[label] @ (source @ white), target @ white, rtol=0, atol=1e-10)
    return out


def records(rgb):
    flags = (rgb >= 0).all(axis=1) & (np.floor(rgb) <= 32767).all(axis=1)
    cells = np.zeros((352, 4), dtype=">u4")
    cells[flags, 0] = 1
    cells[flags, 1:] = np.floor(rgb[flags])
    return cells.tobytes()


def capture_grid(path, sidecar):
    # The two supplied 12 MP captures are uncompressed, single-plane, 16-bit RGGB TIFF strips.
    raw = sidecar["photographicRawResponse2S"]
    profile = sidecar["m10rWhiteBalanceProbe1D"]["sourceCalibration"]
    with path.open("rb") as f:
        hdr = f.read(8)
        endian = {b"II": "<", b"MM": ">"}[hdr[:2]]
        f.seek(struct.unpack(endian + "I", hdr[4:])[0])
        tags = ImageFileDirectory_v2(hdr)
        tags.load(f)
        assert tags[259] == 1 and tuple(tags[258]) == (16,) and bytes(tags[33422]) == bytes([0, 1, 1, 2])
        assert tags[256] == raw["rawWidth"] and tags[257] == raw["rawHeight"] and raw["cfa"] == 0
        for i in (1, 2):
            for key, base in (("color", 50720), ("calibration", 50722), ("forward", 50963)):
                np.testing.assert_array_equal(np.array(tags[base+i], float), np.ravel(profile[key+str(i)]))
            assert tags[50777+i] == profile["referenceIlluminant"+str(i)]
        np.testing.assert_array_equal(np.array(tags[50728], float), sidecar["sourceSensorNeutral"])
        np.testing.assert_array_equal(np.array(tags.get(50727, [1,1,1]), float), [1,1,1])
        np.testing.assert_array_equal(np.array(tags[50714], float), raw["blackByCfaPhase"])
        assert np.asarray(tags[50717]).item() == raw["white"]
        strips = []
        for offset, size in zip(tags[273], tags[279], strict=True):
            f.seek(offset)
            strips.append(f.read(size))
        bayer = np.frombuffer(b"".join(strips), endian+"u2").reshape(raw["rawHeight"], raw["rawWidth"])
    black = np.array(raw["blackByCfaPhase"])
    scale = 15000 / (raw["white"] - black)
    height, width = bayer.shape
    def sampled_coords(n, length):
        return 16 + (2*np.arange(n)+1)*(length-32)//(2*n)
    px, py = np.meshgrid(sampled_coords(176, width), sampled_coords(128, height))
    cell = (np.floor((py+.5-16)*16/(height-32)).astype(int)*22
            + np.floor((px+.5-16)*22/(width-32)).astype(int)).ravel()
    counts = np.bincount(cell)
    np.testing.assert_array_equal(counts, raw["sampleCounts"])
    def quad_rgb(sums):
        return np.stack((sums[0], (sums[1]+sums[2])/2, sums[3]), axis=-1)
    sums = []
    for phase in range(4):
        codes = bayer[(py & ~1)+phase//2, (px & ~1)+phase%2]
        sums.append(np.bincount(cell, np.maximum(0, codes.astype(float)-black[phase]).ravel()))
    np.testing.assert_array_equal(np.stack(sums, axis=1).ravel(), raw["blackSubtractedSumsCellMajor"])
    yield "app", 1, [quad_rgb([v*scale[i]/counts for i,v in enumerate(sums)])]
    for sub in (1, 2, 4, 8):
        rows, cols = 16*sub, 22*sub
        yy = (np.arange(0, height-32, 2)+1)*rows//(height-32)
        xx = (np.arange(0, width-32, 2)+1)*cols//(width-32)
        cell = (yy[:,None]*cols+xx[None,:]).ravel()
        counts = np.bincount(cell)
        means = []
        for phase in range(4):
            codes = bayer[16+phase//2:height-16:2, 16+phase%2:width-16:2]
            values = np.maximum(0, codes.astype(float)-black[phase])*scale[phase]
            means.append(np.bincount(cell, values.ravel())/counts)
        all_rgb = quad_rgb(means).reshape(rows, cols, 3)
        yield "dense", sub, [all_rgb[y::sub,x::sub].reshape(352,3) for y in range(sub) for x in range(sub)]


def audit(args):
    with (Path(__file__).with_name("exposures.csv")).open() as f:
        inputs = list(cases(args.evidence, {r["capture"]: r for r in csv.DictReader(f)}))
    model, low, high, lo_bv, hi_bv = fit(inputs)
    anchors = struct.unpack_from("<8H", next(x["data"] for x in inputs if x["capture"]=="L1000755.DNG"), 0x4c)
    def header(base, ev):
        p = with_bank(base[:92], anchors)
        value = model.intercept + model.slope*ev
        if low <= ev <= high:
            value = max(lo_bv, min(hi_bv, value))
        elif not 12.49185 <= ev <= 14.96579:
            raise ValueError(f"Outside both exposure intervals: {ev}")
        struct.pack_into("<hh", p, 0x34, 256, math.floor(value+.5))
        return p
    with tempfile.TemporaryDirectory() as out:
        subprocess.run(["java","-m","jdk.compiler/com.sun.tools.javac.Main","-d",out,
                        str(next(args.overlay.rglob("M10RWbSelector3Y.java"))),
                        str(args.evidence/"scripts/SelectorRun.java")], check=True)
        cmd = ["java","-cp",out,"SelectorRun",str(next(args.overlay.rglob("ca9_default_k3r.bin"))),
               str(next(args.overlay.rglob("classification_table3r.bin")))]
        def select(payloads):
            reply = subprocess.run(cmd, input=struct.pack(">I",len(payloads))+b"".join(payloads),
                                   capture_output=True, check=True)
            return [json.loads(line) for line in reply.stdout.splitlines()]
        profiles = []
        comparison_bv = comparison_rgb = None
        for path, index in args.capture:
            path = Path(path)
            j = json.loads(path.with_name(path.stem+"_M10R_CAPTURE1B.json").read_text())
            profiles.append(j)
            matrix = transforms(j, int(index))
            r = j["photographicRawResponse2S"]
            ev = math.log2(r["phoneAperture"]**2*1e11/(r["iso"]*r["exposureNs"]))
            h = header(bytes.fromhex(j["m10rWbSelector3Y"]["experiment"]["packetHex"]), ev)
            for label, sub, grids in capture_grid(path, j):
                for method,m in matrix.items():
                    if label == "dense" and method != "colour":
                        continue
                    results = select([h+records(transform(g,m)) for g in grids])
                    if comparison_bv is None and 12.49185 <= ev <= 14.96579 and label == "app" and method == "colour":
                        comparison_bv = struct.unpack_from("<h", h, 0x36)[0]
                        comparison_rgb = results[0]["rgb"]
                        ir_values = sorted({struct.unpack_from("<h", x["data"], 0x34)[0] for x in inputs})
                        ir_packets = []
                        for ir in ir_values:
                            trial_header = bytearray(h)
                            struct.pack_into("<h", trial_header, 0x34, ir)
                            ir_packets.append(trial_header+records(transform(grids[0], m)))
                        ir_replays = select(ir_packets)
                        print("Reference IR values", ir_values, "distinct gains",
                              sorted({tuple(v["rgb"]) for v in ir_replays}), "max measured weight",
                              max(v["weightInClassesUsingMeasuredMean"] for v in ir_replays))
                    print(path.stem,label,sub,method,"cells",352*len(results),
                          "eligible",sum(v["eligibleCells"] for v in results),
                          "classes_2_3",sum(v["counts"][2]+v["counts"][3] for v in results),
                          "groups_with_measured_weight",sum(v["weightInClassesUsingMeasuredMean"]>0 for v in results))
        # Six illuminant assumptions per genuine Leica grid, each scored against identical scene content.
        errors, supported = [], 0
        crop_counts = {}
        with zipfile.ZipFile(args.fixtures) as fx, zipfile.ZipFile(args.validation) as ref:
            manifest = {m["file"]:m for m in json.loads(fx.read("fixtures/manifest.json"))}
            captures = [x for x in json.loads(ref.read("results/original_metadata.json")) if x["FileName"].endswith(".dng")]
            assert len(captures) == 10
            p = profiles[0]
            for rec in captures:
                name = Path(rec["FileName"]).stem
                file = name+".npz"
                data = fx.read("fixtures/"+file)
                assert hashlib.sha256(data).hexdigest() == manifest[file]["sha256"]
                with np.load(io.BytesIO(data), allow_pickle=False) as sample:
                    assert json.loads(str(sample["metadata"]))["dng_sha256"] == manifest[file]["source_dng_sha256"]
                    np.testing.assert_allclose(sample["gains"],256/np.fromstring(rec["AsShotNeutral"],sep=" "),rtol=0,atol=.001)
                    image = sample["sample"]
                    grid = np.frombuffer(sample_grid(image), ">u4").reshape(352,4)[:,1:].astype(float)
                ev = math.log2(rec["FNumber"]**2*100/(rec["ExposureTime"]*rec["ISO"]))
                h = header(inputs[-1]["data"], ev)
                if args.reference_crops:
                    if comparison_bv is None:
                        raise ValueError("The crop control requires a bright field capture")
                    twin_header = bytearray(h)
                    struct.pack_into("<h", twin_header, 0x36, comparison_bv)
                    height, width = image.shape[:2]
                    tiles = [sample_grid(image[y*height//8:(y+1)*height//8, x*width//8:(x+1)*width//8])
                             for y in range(8) for x in range(8)]
                    native_tiles = select([h+tile for tile in tiles])
                    twin_tiles = select([twin_header+tile for tile in tiles])
                    def prior_only(row):
                        return row["route"] == "unsigned_weighted_mix" and row["weightInOccupiedClasses"] == 0
                    crop_counts[name] = np.array([
                        len(tiles), sum(row["weightInClassesUsingMeasuredMean"] == 0 for row in native_tiles),
                        sum(prior_only(row) for row in native_tiles), sum(prior_only(row) for row in twin_tiles),
                        sum(prior_only(row) and row["rgb"] == comparison_rgb for row in twin_tiles)])
                packets = []
                for ix in (0,16,32,64,96,128):
                    m = transforms(p, ix)
                    simulated = transform(grid,np.linalg.inv(m["forward_nominal"]))
                    np.testing.assert_allclose(transform(simulated,m["forward_nominal"]), grid, rtol=0, atol=1e-7)
                    # The published experiment required every synthesized cell to fit the phone headroom.
                    if simulated.min()<0 or simulated.max()>15000:
                        raise ValueError(f"Unrepresentable synthesized cell in {name}, index {ix}")
                    packets += [h+records(grid),h+records(transform(simulated,m["colour"]))]
                results = select(packets)
                for ix, native, back in zip((0,16,32,64,96,128),results[::2],results[1::2],strict=True):
                    error = float(np.max(np.abs(np.log2(np.array(back["rgb"])/native["rgb"]))))
                    errors.append(error)
                    supported += back["weightInClassesUsingMeasuredMean"]>0
                    if name in ("04","10") and ix==16:
                        print(name,"native and transported gains",native["rgb"],back["rgb"])
        if crop_counts:
            print("Leica crop counts: tiles, zero measured, prior only, prior only at field brightness, exact field gains")
            for key in ("04", "10"):
                print(key, crop_counts[key].tolist())
            print("all", sum(crop_counts.values()).tolist())
        print("Leica scene/profile combinations",len(errors),"with measured weight",supported,
              "median gain difference",float(np.median(errors)),"worst",max(errors),"stops")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("evidence","overlay","fixtures","validation"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--capture",nargs=2,action="append",required=True,metavar=("DNG","PROFILE_INDEX_128"))
    parser.add_argument("--reference-crops",action="store_true")
    audit(parser.parse_args())
