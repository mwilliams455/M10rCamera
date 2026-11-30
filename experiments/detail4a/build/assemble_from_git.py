#!/usr/bin/env python3
"""Assemble CONTRAST4B from a git checkout of the pinned PhotonCamera commit.

Equivalent to checkpoints/contrast4b/prepare_project.py when the codeload tarball
is unavailable. The tarball's own SHA-256 cannot apply to a git checkout, so this
instead requires the checkout's HEAD to be the manifest's baseCommit and then runs
the same per-file checks: every removed and overlaid base file, the complete
assembled source inventory and every assembled file hash.

  python3 assemble_from_git.py /path/to/photoncamera-checkout /path/to/output
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

CHECKPOINT = Path(__file__).resolve().parents[3] / "checkpoints" / "contrast4b"
sys.path.insert(0, str(CHECKPOINT))
import prepare_project as pp  # noqa: E402
from snapshot_policy import relative, source_files  # noqa: E402


def main():
    base_checkout, output = Path(sys.argv[1]), Path(sys.argv[2])
    manifest = json.loads((CHECKPOINT / "manifest.json").read_text())
    head = subprocess.check_output(["git", "-C", str(base_checkout), "rev-parse", "HEAD"], text=True).strip()
    if head != manifest["baseCommit"]:
        raise ValueError("Checkout is not the pinned base commit: " + head)
    if output.exists():
        raise FileExistsError("Output exists; choose a new directory")
    overlays = pp.entries_by_path(manifest["overlay"], "overlay")
    removed = pp.entries_by_path(manifest.get("removedSourceFiles", []), "removed")
    assembled = pp.entries_by_path(manifest["assembledSourceFiles"], "assembled")
    for entry in overlays.values():
        pp.verify_file(CHECKPOINT / "overlay", entry, "Overlay")
    shutil.copytree(base_checkout, output, ignore=shutil.ignore_patterns(".git"))
    for entry in removed.values():
        target = output / relative(entry["path"])
        if not target.is_file() or pp.digest(target) != entry["baseSha256"]:
            raise ValueError("Removed base file mismatch: " + entry["path"])
        target.unlink()
    for entry in overlays.values():
        target = output / relative(entry["path"])
        expected = entry["baseSha256"]
        if expected is not None:
            if not target.is_file() or pp.digest(target) != expected:
                raise ValueError("Base source hash mismatch: " + entry["path"])
        elif target.exists():
            raise ValueError("New overlay file unexpectedly exists in base: " + entry["path"])
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(CHECKPOINT / "overlay" / relative(entry["path"]), target)
    actual = {name for name, _ in source_files(output)}
    if actual != set(assembled):
        raise ValueError("Assembled source inventory mismatch: " + json.dumps({
            "missing": sorted(set(assembled) - actual), "extra": sorted(actual - set(assembled))}))
    for entry in assembled.values():
        pp.verify_file(output, entry, "Assembled source")
    print(json.dumps({"status": "PASS", "baseCommit": head, "overlayFiles": len(overlays),
                      "assembledSourceFiles": len(assembled), "output": str(output)}, indent=2))


if __name__ == "__main__":
    main()
