"""Assemble the tested 1.60 Android project from pinned source and verified native binaries."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
BASE = "4ee108e169496f429c0afa0cc33e57bb6b2ec724"
SATURATION = "aa1bd561a332e7def36d665f5f80f34bc0588605"
WB = "b8a60bd52b57a42366b20d985d326fe0ded90c8d"
CAMERA_REPO = "https://github.com/mwilliams455/M10rCamera.git"
UPSTREAM = "https://github.com/eszdman/PhotonCamera.git"
PATCH = "experiments/wb-guard-160/wb-guard-160.patch"


def checkout(url, commit, path):
    subprocess.run(["git", "init", "--quiet", path], check=True)
    subprocess.run(["git", "-C", path, "fetch", "--quiet", "--depth=1", url, commit], check=True)
    subprocess.run(["git", "-C", path, "checkout", "--quiet", "--detach", "FETCH_HEAD"], check=True)
    assert subprocess.check_output(["git", "-C", path, "rev-parse", "HEAD"], text=True).strip() == commit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path, help="The delivered 1.60 rebuild or the original 1.59 test APK")
    parser.add_argument("output", type=Path, help="New directory for the assembled Gradle project")
    parser.add_argument("--local-upstream", type=Path, help="Existing Git clone containing the pinned PhotonCamera commit")
    parser.add_argument("--local-project", type=Path, help="Existing Git clone containing both pinned M10rCamera commits")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.error("Choose a new output path to preserve existing source files.")
    output.parent.mkdir(parents=True, exist_ok=True)
    receipt = json.loads((HERE / "verification.json").read_text())
    native_manifest = receipt["nativeLibraries"]
    apk = args.apk.resolve()
    upstream = args.local_upstream.resolve() if args.local_upstream else UPSTREAM
    project = args.local_project.resolve() if args.local_project else CAMERA_REPO
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        staging = Path(tmp)
        photon, sat, wb = (staging / p for p in ["upstream", "saturation", "white-balance"])
        checkout(upstream, BASE, photon)
        checkout(project, SATURATION, sat)
        checkout(project, WB, wb)
        app = staging / "AndroidProject"
        subprocess.run([sys.executable, sat / "experiments/saturation-159/prepare.py", photon, app],check=True)
        patch = wb / PATCH
        if hashlib.sha256(patch.read_bytes()).hexdigest() != receipt["whiteBalancePatchSHA256"]:
            raise ValueError("White-balance patch digest differed")
        subprocess.run(["git", "init", "--quiet", app], check=True)
        subprocess.run(["git", "-C", app, "apply", "--check", patch], check=True)
        subprocess.run(["git", "-C", app, "apply", patch], check=True)
        shutil.rmtree(app / ".git")
        sys.path.insert(0, str(sat / "checkpoints/contrast4b"))
        from snapshot_policy import source_files
        tree = hashlib.sha256()
        paths = sorted(source_files(app))
        for name, path in paths:
            tree.update(name.encode() + b"\0" + hashlib.sha256(path.read_bytes()).digest())
        if (len(paths), tree.hexdigest()) != (receipt["sourceFiles"],receipt["sourceTreeSHA256"]):
            raise ValueError("Assembled source differs from the tested build")
        with zipfile.ZipFile(apk) as data:
            names = sorted(n for n in data.namelist() if n.startswith("lib/") and n.endswith(".so"))
            if names != sorted(native_manifest):
                raise ValueError("Supplied APK has a different native library inventory")
            for name in names:
                library = data.read(name)
                if hashlib.sha256(library).hexdigest() != native_manifest[name]:
                    raise ValueError("Native library differs from the tested build: " + name)
                target = app / "app/src/main/jniLibs" / name.removeprefix("lib/")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(library)
        config = app / "build-support"
        config.mkdir()
        for name, path in {
            "verified-natives.gradle": HERE / "verified-natives.gradle",
            "photo-build-compat.gradle": sat / "experiments/wb-scene-inputs/photo-build-compat.gradle",
            "maven-central-mirror.gradle": sat / "experiments/detail4a/build/maven-central-mirror.gradle",
            "test-agent.gradle": sat / "checkpoints/contrast4b/verification/test-agent.gradle",
            "shadow-tests.gradle": sat / "checkpoints/contrast4b/verification/shadow-tests.gradle",
        }.items():
            shutil.copy2(path, config / name)
        shutil.copytree(sat / "experiments/detail4a/verify/stub", config / "host-stub")
        app.rename(output)
    print("Verified and prepared", output)


if __name__ == "__main__":
    main()
