"""Reconstruct the M10RCam 1.74 physical-lens perspective guide on the 1.73 handset baseline."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path, help="1.60 handset rebuild or original 1.59 APK")
    parser.add_argument("output", type=Path, help="A new directory for the Android project")
    parser.add_argument("--local-upstream", type=Path)
    parser.add_argument("--local-project", type=Path)
    parser.add_argument("--ndk", type=Path, help="Android NDK r27c used by the native reconstruction")
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    command = [sys.executable, str(here.parent / "file-format-173" / "prepare.py"),
               str(args.apk.resolve()), str(args.output.resolve())]
    for name in ("local_upstream", "local_project", "ndk"):
        path = getattr(args, name)
        if path:
            command.extend(["--" + name.replace("_", "-"), str(path.resolve())])
    subprocess.run(command, check=True)
    patch = str(here / "perspective-guide-174.patch")
    subprocess.run(["git", "apply", "--check", patch], cwd=args.output, check=True)
    subprocess.run(["git", "apply", patch], cwd=args.output, check=True)

    overlay = here / "overlay"
    additions = {p: p.relative_to(overlay) for p in overlay.rglob("*") if p.is_file()}
    research = here.parents[1] / "research/perspective-control"
    package = Path("app/src/main/java/com/particlesdevs/photoncamera/m10r")
    for solver in ("M10RPerspectiveGeometry.java", "M10RPhonePerspective.java"):
        additions[research / solver] = package / solver
    for source, relative in additions.items():
        destination = args.output / relative
        if destination.exists():
            raise FileExistsError(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)


if __name__ == "__main__":
    main()
