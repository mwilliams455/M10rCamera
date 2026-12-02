"""Compare every RGB16 component after OpenCV EA and real AMaZE on a host with OpenCV 4.13."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import cv2
import numpy as np

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("project", type=Path)
    ap.add_argument("jni_dir", type=Path, help="directory containing libm10ramaze.so built for the host")
    ap.add_argument("raw16", type=Path, help="4096 x 3072 little-endian RAW16 fixture")
    opt = ap.parse_args()
    if not cv2.__version__.startswith("4.13."):
        raise ValueError("OpenCV 4.13 required")
    src = opt.project / "app/src/main/java/com/particlesdevs/photoncamera/m10r/M10RAmazeBorders.java"
    codes = [cv2.COLOR_BayerRG2BGR_EA, cv2.COLOR_BayerGR2BGR_EA, cv2.COLOR_BayerGB2BGR_EA, cv2.COLOR_BayerBG2BGR_EA]
    cv2.setNumThreads(4)
    with TemporaryDirectory() as tmp:
        d = Path(tmp)
        subprocess.run(["javac", "-d", tmp, str(src), str(Path(__file__).with_name("TileParity.java"))], check=True)
        cli = ["java", "-Djava.library.path="+str(opt.jni_dir.resolve()), "-cp", tmp,
               "com.particlesdevs.photoncamera.m10r.TileParity"]
        fixture = np.fromfile(opt.raw16, dtype="<u2").reshape(3072, 4096)
        rng = np.random.default_rng(1692)
        for w, h in [(4096, 3072), (131, 641), (256, 785)]:
            raw = fixture if w == 4096 else rng.integers(0, 65536, (h, w), dtype=np.uint16)
            raw.tofile(d / "raw")
            for cfa, code in enumerate(codes):
                args = [tmp, str(w), str(h), str(cfa)]
                subprocess.run(cli + ["pack"] + args, check=True)
                with (d/"strips").open("rb") as strips, (d/"full").open("wb") as full, (d/"edges").open("wb") as edges:
                    for y in range(0, h, 256):
                        rows = min(256, h-y)
                        top, bottom = max(0, y-4), min(h, y+rows+4)
                        rgb = cv2.cvtColor(raw[top:bottom], code)[y-top:y-top+rows]
                        rgb.tofile(full)
                        if y >= 16 and y+rows <= h-16:
                            packed_w = 40 + w % 2
                            strip = np.fromfile(strips, dtype="<u2", count=(bottom-top)*packed_w).reshape(bottom-top, packed_w)
                            cv2.cvtColor(strip, code)[y-top:y-top+rows].tofile(edges)
                    if strips.read(1):
                        raise ValueError("unread strip")
                subprocess.run(cli + ["compare"] + args, check=True)

if __name__ == "__main__":
    main()
