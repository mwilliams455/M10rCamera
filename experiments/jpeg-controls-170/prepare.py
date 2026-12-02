"""Reconstruct M10RCam 1.70.1 from the 1.69.13 standalone main release."""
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
    parser.add_argument("--ndk", type=Path, help="Android NDK r27c (or ANDROID_NDK_HOME)")
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    sdk = Path(os.environ.get("ANDROID_HOME", os.environ.get("ANDROID_SDK_ROOT", "")))
    ndk = args.ndk or Path(os.environ.get("ANDROID_NDK_HOME", sdk / "ndk/27.2.12479018"))
    output = args.output.resolve()
    command = [sys.executable, str(here.parent / "shutter-16913" / "prepare.py"),
               str(args.apk.resolve()), str(output), "--ndk", str(ndk.resolve())]
    for name in ("local_upstream", "local_project"):
        path = getattr(args, name)
        if path:
            command.extend(["--" + name.replace("_", "-"), str(path.resolve())])
    subprocess.run(command, check=True)
    patch = str(here / "jpeg-controls-170.patch")
    subprocess.run(["git", "apply", "--check", patch], cwd=output, check=True)
    subprocess.run(["git", "apply", patch], cwd=output, check=True)
    subprocess.run(["bash", str(here / "build_native.sh"), str(output), str(ndk.resolve())], check=True)


if __name__ == "__main__":
    main()
