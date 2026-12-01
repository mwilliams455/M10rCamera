"""Reconstruct the 1.61 Android source on the verified 1.60 handset baseline."""
import argparse
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("apk", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--local-upstream", type=Path)
    cli.add_argument("--local-project", type=Path)
    args = cli.parse_args()
    base = HERE.parent / "wb-guard-160" / "handset-build" / "prepare.py"
    command = [sys.executable, str(base), str(args.apk.resolve()), str(args.output.resolve())]
    for name in ("local_upstream", "local_project"):
        path = getattr(args, name)
        if path:
            command.extend(["--" + name.replace("_", "-"), str(path.resolve())])
    subprocess.run(command, check=True)
    for patch in (base.parent / "wb-160-integration-tests.patch", HERE / "live-view-161.patch"):
        subprocess.run(["git", "apply", "--check", str(patch)], cwd=args.output, check=True)
        subprocess.run(["git", "apply", str(patch)], cwd=args.output, check=True)


if __name__ == "__main__":
    main()
