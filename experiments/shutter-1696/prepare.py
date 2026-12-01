"""Reconstruct M10RCam 1.69.6 on the signed 1.69.5 shutter and photographic processing build."""
import argparse
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path, help="1.60 handset rebuild or original 1.59 APK")
    parser.add_argument("output", type=Path, help="A new directory for the Android project")
    parser.add_argument("--local-upstream", type=Path)
    parser.add_argument("--local-project", type=Path)
    parser.add_argument("--ndk", type=Path, help="Android NDK r27c used by the 1.69.5 reconstruction")
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    command = [sys.executable, str(here.parent / "shutter-1695" / "prepare.py"),
               str(args.apk.resolve()), str(args.output.resolve())]
    for name in ("local_upstream", "local_project", "ndk"):
        path = getattr(args, name)
        if path:
            command.extend(["--" + name.replace("_", "-"), str(path.resolve())])
    subprocess.run(command, check=True)
    patch = str(here / "shutter-1696.patch")
    subprocess.run(["git", "apply", "--check", patch], cwd=args.output, check=True)
    subprocess.run(["git", "apply", patch], cwd=args.output, check=True)


if __name__ == "__main__":
    main()
