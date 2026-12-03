"""Check the forward solver against two Leica geometry routines and recorded XMP."""
import argparse
from collections import Counter
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
import math
from pathlib import Path
import random
import struct
import subprocess
import tempfile

import unicorn
from unicorn import arm_const as arm


HERE = Path(__file__).resolve().parent
SECTIONS = {
    "20.20.47.37": ("11c60e9aad359a0fe8a66be23dfd64d6737aa11fc18772cb74a77b20b12620b9", 0x1539e8),
    "30.22.23.34": ("53e307ad2b241e4684f5f9974c1b9780bcbc9e37ac580d8dcaf45cf72aae80d4", 0x1568f0),
}
PITCH_LIMITS = {16: 24, 18: 24, 21: 27, 24: 29, 28: 32, 35: 36, 50: 42, 75: 45, 90: 45, 135: 45}
ORIENTATIONS = (0, 90, -90, 180)
FULL = (0, 0, 1, 0, 1, 1, 0, 1)
BASE, WORK = 0x42000000, 0x10000000
OUT, STACK, RETURN = WORK + 0x1000, WORK + 0x30000, WORK + 0x40000


def float32(value):
    return struct.unpack("<f", struct.pack("<f", value))[0]


@dataclass(frozen=True, order=True)
class Case:
    pitch: float
    roll: float
    focal: int
    orientation: int = 0
    width: int = 3
    height: int = 2

    def sensor_roll(self):
        if self.orientation == 180:
            return float32(math.copysign(180, self.roll) - self.roll)
        offset = self.orientation if abs(self.orientation) == 90 else 0
        return float32(-offset - self.roll)

    def upright_roll(self):
        # Account for the single-precision sensor input at quarter- and half-turns.
        raw = self.sensor_roll()
        if self.orientation == 180:
            return float32(math.copysign(180, raw) - raw)
        offset = self.orientation if abs(self.orientation) == 90 else 0
        return float32(-offset - raw)


@dataclass(frozen=True)
class Result:
    status: int
    valid: bool
    scale: float
    corners: tuple

    def identity(self):
        return self.scale == 1 and self.corners == FULL


class FirmwareCrop:
    def __init__(self, path, version):
        section = path.read_bytes()
        digest, entry = SECTIONS[version]
        if sha256(section).hexdigest() != digest:
            raise ValueError(f"{path} is not the IMG-System section from {version}")
        self.entry = BASE + entry - 4
        self.heap_slot = struct.unpack_from("<I", section, 0x4f890)[0]
        self.vm = vm = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
        rw = unicorn.UC_PROT_READ | unicorn.UC_PROT_WRITE
        rx = unicorn.UC_PROT_READ | unicorn.UC_PROT_EXEC
        code = section[4:]
        vm.mem_map(BASE, (len(code) + 4095) & ~4095, rx)
        vm.mem_write(BASE, code)
        vm.mem_map(0x40800000, 0x340000, rw)
        vm.mem_map(WORK, RETURN - WORK, rw)
        vm.mem_map(RETURN, 4096, rx)
        self.clean_work = bytes(RETURN - WORK)

    def solve(self, case):
        vm = self.vm
        vm.mem_write(WORK, self.clean_work)
        # Root and initial free block for the routine's own matrix allocator.
        vm.mem_write(self.heap_slot, struct.pack("<I", WORK + 0x6000))
        vm.mem_write(WORK + 0x6000, struct.pack("<2I", 0, WORK + 0x7004))
        vm.mem_write(WORK + 0x7004, struct.pack("<2I", 0x12000, 0))
        sensor_bits, pitch_bits = struct.unpack("<2I", struct.pack("<2f", case.sensor_roll(), case.pitch))
        for reg, value in (
            (arm.UC_ARM_REG_SP, STACK), (arm.UC_ARM_REG_LR, RETURN | 1),
            (arm.UC_ARM_REG_R0, case.focal), (arm.UC_ARM_REG_R1, case.orientation & 0xffffffff),
            (arm.UC_ARM_REG_R2, sensor_bits), (arm.UC_ARM_REG_R3, pitch_bits),
        ):
            vm.reg_write(reg, value)
        vm.mem_write(STACK, struct.pack("<4I", case.width, case.height, OUT, WORK + 0x2000))
        vm.emu_start(self.entry | 1, RETURN, count=3000000)
        if vm.reg_read(arm.UC_ARM_REG_PC) != RETURN:
            raise RuntimeError(f"Geometry call did not return for {case}")
        data = vm.mem_read(OUT, 0x59)
        if data[:6] != b"1.0.0\0":
            raise ValueError(f"Unexpected crop packet for {case}")
        values = struct.unpack_from("<10f", data, 0x30)
        return Result(vm.reg_read(arm.UC_ARM_REG_R0), bool(data[0x58]), values[9], values[:8])


def java_results(cases):
    lines = [f"{float32(c.pitch)} {c.upright_roll()} {c.focal} {c.orientation} {c.width} {c.height}" for c in cases]
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(["javac", "--release", "17", "-d", folder, HERE / "M10RPerspectiveGeometry.java",
                        HERE / "ForwardReplay.java"], check=True)
        output = subprocess.run(["java", "-cp", folder, "com.particlesdevs.photoncamera.m10r.ForwardReplay"],
                                input="\n".join(lines) + "\n", text=True, stdout=subprocess.PIPE, check=True)
    results = {}
    for case, line in zip(cases, output.stdout.splitlines(), strict=True):
        status, valid, scale, *corners = line.split()
        results[case] = Result(int(status), bool(int(valid)), float(scale), tuple(map(float, corners)))
    return results


def sample_cases():
    cases = set()

    rng = random.Random(173)
    poses = [(0, 0), (0, 14), (0, -15), (0.0009, -0.0009), (0.001, 0), (-0.001, 15),
             (0.0001, 12), (0, 0.001), (0.25, -10), (-0.25, 14),
             (-6, -12), (8, 1), (19, -7), (-37, 5), (35, 0), (44.999, 3.5),
             (45, 0), (-45, 0.25),
             (45, 15), (-45, -15), (45.001, 0), (-45.001, 0),
             (2, 15.001), (-2, -15.001), (45.001, 15.001)]
    for focal, limit in PITCH_LIMITS.items():
        for orientation in ORIENTATIONS:
            for pitch, roll in poses:
                cases.add(Case(pitch, roll, focal, orientation))
            for sign in (-1, 1):
                for delta in (-0.25, 0, 0.25):
                    cases.add(Case(sign * (limit + delta), 3, focal, orientation))
            for _ in range(12):
                cases.add(Case(rng.uniform(-45, 45), rng.uniform(-15, 15), focal, orientation))
    for focal in range(151):
        cases.add(Case(17, 5, focal))
    for focal in (12, 15, 17, 20, 22, 23, 25, 26, 49, 100, 136):
        for orientation in ORIENTATIONS:
            for pitch, roll in [(10, 3), (46, 20)]:
                cases.add(Case(pitch, roll, focal, orientation))
    for orientation in ORIENTATIONS:
        for w, h in [(4, 3), (2, 3), (1498, 1000), (1499, 1000),
                     (1501, 1000), (1502, 1000), (6000, 4000)]:
            cases.add(Case(13, -4, 35, orientation, w, h))
    cases.add(Case(10, 0, 50, 45))
    return cases


def observed_photos(evidence):
    photos = {}
    for photo in [evidence["originalDng"]] + [pair["before"] for pair in evidence["pairs"]]:
        xmp = photo["xmpDSA"]
        case = Case(float(xmp["PitchAngle"]), float(xmp["RollAngle"]), int(float(xmp["FocalLength35mm"])))
        values = tuple(v for corner in photo["corners"] for v in corner)
        photos[case] = (photo["file"], values + (float(xmp["ScalingFactorHeight"]),))
    return photos


def max_error(a, b):
    return max(abs(x - y) for x, y in zip(a, b, strict=True))


def verify(first, second, image_dir):
    evidence = json.loads((HERE / "evidence.json").read_text())
    photos = observed_photos(evidence)
    grid = sample_cases()
    cases = list(dict.fromkeys([*sorted(grid), *photos]))
    portable = java_results(cases)
    observed = {c: first.solve(c) for c in cases}
    # Reverse call order in the other release to catch dependence on the last pose.
    other = {c: second.solve(c) for c in reversed(cases)}
    counts = Counter()
    worst = {"corner": (0.0, None), "scale": (0.0, None)}
    for case in cases:
        a, b = observed[case], portable[case]
        if a != other[case]:
            raise ValueError(f"Firmware releases disagree at {case}: {a} vs {other[case]}")
        if (a.status, a.valid) != (b.status, b.valid):
            raise ValueError(f"Status/validity mismatch at {case}: {a} vs {b}")
        if a.status != 1 and not a.identity():
            raise ValueError(f"Unexpected invalid geometry at {case}: {a}")
        if not all(math.isfinite(x) and 0 <= x <= 1 for x in (*b.corners, b.scale)):
            raise ValueError(f"Invalid portable geometry at {case}: {b}")
        if case in grid:
            counts[a.status] += 1
            for name, diff in (("corner", max_error(a.corners, b.corners)), ("scale", abs(a.scale - b.scale))):
                if diff > worst[name][0]:
                    worst[name] = (diff, asdict(case))
    for kind, (diff, case) in worst.items():
        if diff > 1.2e-7:
            raise ValueError(f"Maximum {kind} difference {diff} exceeds tolerance at {case}")

    for focal in range(151):
        camera = observed[Case(17, 5, focal)]
        if camera.valid != (focal >= 16) or camera.identity() != (focal not in PITCH_LIMITS):
            raise ValueError(f"Unexpected correction at {focal} mm: {camera}")

    # Directly verify the lens-specific saturation using equality on native output.
    for focal, limit in PITCH_LIMITS.items():
        for sign in (-1, 1):
            for orientation in ORIENTATIONS:
                below, at, above = (observed[Case(sign * (limit + delta), 3, focal, orientation)]
                                    for delta in (-0.25, 0, 0.25))
                if not at.valid or below == at or (limit < 45 and at != above) or (limit == 45 and above.status != 3):
                    raise ValueError(f"Pitch limit mismatch: {focal} mm, sign {sign}, orientation {orientation}")

    examples = [
        (Case(45, 15, 35), 1, False), (Case(45.001, 0, 35), 3, True),
        (Case(2, 15.001, 35), 4, True), (Case(45.001, 15.001, 35), 4, True),
        (Case(10, 3, 15), 5, True), (Case(10, 3, 23), 1, True),
        (Case(46, 20, 23), 1, True), (Case(13, -4, 35, 0, 4, 3), 6, True),
        (Case(13, -4, 35, 0, 1499, 1000), 1, False), (Case(13, -4, 35, 0, 1502, 1000), 6, True),
        (Case(10, 0, 50, 45), 2, True), (Case(0.0009, -0.0009, 50), 1, True),
    ]
    results = []
    for case, status, identity in examples:
        a = observed[case]
        if (a.status, a.identity()) != (status, identity):
            raise ValueError(f"Boundary mismatch at {case}: {a}")
        results.append({**asdict(case), "status": a.status, "validCorners": a.valid, "fullFrame": a.identity()})

    photo_results = []
    for case, (filename, recorded) in photos.items():
        a, b = observed[case], portable[case]
        native = a.corners + (a.scale,)
        java = b.corners + (b.scale,)
        if not a.valid or any(format(x, ".10f") != format(y, ".10f") for x, y in zip(native, recorded, strict=True)):
            raise ValueError(f"Camera output differs at the recorded precision in {filename}")
        if any(format(x, ".10f") != format(y, ".10f") for x, y in zip(java, recorded, strict=True)):
            raise ValueError(f"Portable output differs at the recorded precision in {filename}")
        photo_results.append({"file": filename, "pitch": case.pitch, "roll": case.roll, "focal": case.focal,
                             "fieldsMatchingAtTenDecimals": len(native), "firmwareMaxAbsoluteError": max_error(native, recorded),
                             "javaMaxCoordinateError": max_error(b.corners, recorded[:8]),
                             "javaHeightScaleError": abs(b.scale - recorded[8])})

    report = {
        "firmware": {v: {"sectionSha256": h, "geometryEntrySectionOffset": hex(e)} for v, (h, e) in SECTIONS.items()},
        "syntheticCases": len(grid), "crossReleaseIdenticalGeometryAndStatusCases": len(cases),
        "statusCountsSynthetic": dict(sorted(counts.items())), "orientationsDegrees": list(ORIENTATIONS),
        "integerFocalSweepMmInclusive": [0, 150],
        "verifiedEffectivePitchCapsDegreesByFocalMm": PITCH_LIMITS,
        "worstJavaVsFirmware": {k: {"absoluteNormalized": v, "input": c} for k, (v, c) in worst.items()},
        "photographs": photo_results, "boundaryExamples": results,
    }

    if image_dir is not None:
        import cv2
        from replay import file_hash, register_images

        cv2.setNumThreads(2)
        predicted = {name: portable[c].corners for c, (name, _) in photos.items()}
        measurements = []
        for pair in evidence["pairs"]:
            before = image_dir / pair["before"]["file"]
            after = image_dir / pair["after"]["file"]
            if file_hash(before) != pair["before"]["sha256"] or file_hash(after) != pair["after"]["sha256"]:
                raise ValueError(f"Photo bytes differ in pair {before.name}, {after.name}")
            inliers, error, identity, _ = register_images(before, after, predicted[before.name])
            measurements.append({"before": before.name, "after": after.name, "inliers": inliers,
                                 "medianPx": error[0], "p90Px": error[1], "fullFrameMedianPx": identity[0]})
        report["javaPredictionAgainstExportPixels"] = measurements
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--introduction", type=Path, required=True, help="091_IMG-System.bin from 20.20.47.37")
    parser.add_argument("--reference", type=Path, required=True, help="092_IMG-System.bin from 30.22.23.34")
    parser.add_argument("--images", type=Path, help="Directory with the six published JPEGs for pixel registration")
    parser.add_argument("--output", type=Path, help="Write the JSON report to a file instead of stdout")
    args = parser.parse_args()
    result = verify(FirmwareCrop(args.introduction, "20.20.47.37"),
                    FirmwareCrop(args.reference, "30.22.23.34"), args.images)
    report = json.dumps(result, indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(report)
    else:
        print(report, end="")


if __name__ == "__main__":
    main()
