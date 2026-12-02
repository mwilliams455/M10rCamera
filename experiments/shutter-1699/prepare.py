"""Reconstruct M10RCam 1.69.9 and build the photographic and meter AMaZE JNI library for both Android ABIs."""
import argparse
import os
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path, help="1.60 handset rebuild or original 1.59 APK")
    parser.add_argument("output", type=Path, help="A new directory for the Android project")
    parser.add_argument("--local-upstream", type=Path)
    parser.add_argument("--local-project", type=Path)
    parser.add_argument("--ndk", type=Path, help="Android NDK r27c directory (or set ANDROID_NDK_HOME)")
    args = parser.parse_args()
    default_ndk = Path(os.environ.get("ANDROID_HOME", os.environ.get("ANDROID_SDK_ROOT", ""))) / "ndk/27.2.12479018"
    ndk = (args.ndk or Path(os.environ.get("ANDROID_NDK_HOME", default_ndk))).resolve()
    properties = ndk / "source.properties"
    if not properties.is_file() or "Pkg.Revision = 27.2.12479018" not in properties.read_text().splitlines():
        parser.error("the native build requires Android NDK r27c (27.2.12479018)")
    here = Path(__file__).resolve().parent
    command = [sys.executable, str(here.parent / "shutter-1698" / "prepare.py"),
               str(args.apk.resolve()), str(args.output.resolve())]
    for name in ("local_upstream", "local_project"):
        path = getattr(args, name)
        if path:
            command.extend(["--" + name.replace("_", "-"), str(path.resolve())])
    command.extend(["--ndk", str(ndk)])
    subprocess.run(command, check=True)
    patch = str(here / "shutter-1699.patch")
    subprocess.run(["git", "apply", "--check", patch], cwd=args.output, check=True)
    subprocess.run(["git", "apply", patch], cwd=args.output, check=True)
    subprocess.run(["bash", str(here / "build_native.sh"), str(args.output.resolve()), str(ndk)], check=True)


if __name__ == "__main__":
    main()
