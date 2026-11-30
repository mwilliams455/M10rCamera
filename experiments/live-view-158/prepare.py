"""Reconstruct the signed 1.58 test build's sources and optional native payload."""

import argparse
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "checkpoints/contrast4b"))
from snapshot_policy import source_files

SOURCE_SHA256 = "ff659284221833639789481c37757b4e86497a4574afcc46e8aba5cd3d582991"
NATIVE_SHA256 = "985f874b7852629688c205bf72eab79ea7cfd5999f6716fa84b86ed76600b902"
WB_PATCHES = (
    "exposure-trial", "reference-calibration", "daylight-comparison", "source-profiles",
    "daylight-endpoint", "ir-range", "peer-stream", "photo-wb", "dim-wb", "portable-wb",
)
TEST_BUILDS = (
    "1.54-factory-matrices", "1.55-registered-stream", "1.56-iso-wb",
    "1.57-target-neutral", "1.58-live-view",
)


def verify(files, count, expected, label):
    """Fingerprint a sorted list of UTF-8 paths and their 32-byte SHA-256 digests."""
    inventory = sorted(files)
    digest = hashlib.sha256()
    for name, checksum in inventory:
        digest.update(name.encode() + b"\0" + checksum)
    if len(inventory) != count or digest.hexdigest() != expected:
        raise ValueError(f"{label} mismatch: {len(inventory)} files, SHA-256 {digest.hexdigest()}")
    print(f"Verified {count} {label} files")


def source_digests(app):
    for name, path in source_files(app):
        with path.open("rb") as stream:
            yield name, hashlib.file_digest(stream, "sha256").digest()


def copy_natives(apk, app):
    with zipfile.ZipFile(apk) as archive:
        names = [name for name in archive.namelist() if name.startswith("lib/") and not name.endswith("/")]
        if any(not re.fullmatch(r"lib/(?:arm64-v8a|armeabi-v7a)/lib[\w+.\-]+\.so", n) for n in names):
            raise ValueError("Unexpected path in APK native payload")
        verify(((n, hashlib.sha256(archive.read(n)).digest()) for n in names), 31, NATIVE_SHA256, "native")
        for name in names:
            target = app / "app/src/main/jniLibs" / name.removeprefix("lib/")
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(name) as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path, help="Clean PhotonCamera checkout at the pinned base commit")
    parser.add_argument("output", type=Path, help="New application directory")
    parser.add_argument("--native-apk", type=Path, help="A delivered APK with the verified 1.53–1.58 native libraries")
    args = parser.parse_args()
    output = args.output.absolute()
    if output.exists():
        parser.error(f"Output already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        stage = Path(temporary) / "PhotonCamera"
        assembler = REPO / "experiments/detail4a/build/assemble_from_git.py"
        subprocess.run([sys.executable, assembler, args.upstream.resolve(), stage], check=True)
        # Isolate git apply from any repository that contains the requested output.
        subprocess.run(["git", "init", "-q", str(stage)], check=True)
        experiments = REPO / "experiments"
        patches = [experiments / "wb-scene-inputs" / (name + ".patch") for name in WB_PATCHES]
        patches += [experiments / "detail4a/detail4a.patch", experiments / "source-calibration/source-calibration.patch"]
        patches += [HERE / "patches" / (name + ".patch") for name in TEST_BUILDS]
        for patch in patches:
            subprocess.run(["git", "apply", "--whitespace=nowarn", str(patch)], cwd=stage, check=True)
        verify(source_digests(stage), 1249, SOURCE_SHA256, "source")
        if args.native_apk:
            copy_natives(args.native_apk, stage)
        shutil.rmtree(stage / ".git")
        stage.rename(output)


if __name__ == "__main__":
    main()
