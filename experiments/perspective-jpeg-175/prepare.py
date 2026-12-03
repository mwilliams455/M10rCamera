"""Reconstruct M10RCam 1.75 on the handset-tested Perspective Control guide."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys


def install(project, ndk):
    here = Path(__file__).resolve().parent
    patch = str(here / "perspective-jpeg-175.patch")
    subprocess.run(["git", "apply", "--check", patch], cwd=project, check=True)
    subprocess.run(["git", "apply", patch], cwd=project, check=True)
    overlay = here / "overlay"
    for source in overlay.rglob("*"):
        if source.is_file():
            destination = project / source.relative_to(overlay)
            if destination.exists():
                raise FileExistsError(destination)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
    subprocess.run([here / "build_native.sh", project.resolve(), ndk.resolve()], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--local-project", type=Path)
    parser.add_argument("--local-upstream", type=Path)
    parser.add_argument("--ndk", type=Path, default=os.environ.get("ANDROID_NDK_HOME"))
    args = parser.parse_args()
    if args.ndk is None:
        parser.error("--ndk or ANDROID_NDK_HOME is required")
    previous = Path(__file__).resolve().parents[1] / "perspective-guide-174/prepare.py"
    command = [sys.executable, str(previous), str(args.apk.resolve()), str(args.output.resolve()),
               "--ndk", str(args.ndk.resolve())]
    for name in ("local_project", "local_upstream"):
        path = getattr(args, name)
        if path:
            command.extend(["--" + name.replace("_", "-"), str(path.resolve())])
    subprocess.run(command, check=True)
    install(args.output.resolve(), args.ndk)


if __name__ == "__main__":
    main()
