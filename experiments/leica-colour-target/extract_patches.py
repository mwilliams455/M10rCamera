"""Measure SpyderCHECKR 48 patches from the Camera Raw screenshot (Adobe RGB tagged).

  python3 extract_patches.py SCREENSHOT.jpg out.json
Patch centres are given for the 2000-px-wide view of that screenshot and scaled to its size.
"""
import json, sys
import numpy as np
from PIL import Image

XS = {'A': 282, 'B': 426, 'C': 571, 'D': 715, 'E': 1041, 'F': 1185, 'G': 1329, 'H': 1474}
YS = {1: 196, 2: 341, 3: 486, 4: 630, 5: 774, 6: 918}
M_ADOBE = np.array([[0.5767309, 0.1855540, 0.1881852], [0.2973769, 0.6273491, 0.0752741], [0.0270343, 0.0706872, 0.9911085]])
BRAD = np.array([[0.8951, 0.2664, -0.1614], [-0.7502, 1.7135, 0.0367], [0.0389, -0.0685, 1.0296]])
W65, W50 = np.array([0.95047, 1, 1.08883]), np.array([0.96422, 1, 0.82521])
D65_TO_D50 = np.linalg.inv(BRAD) @ np.diag((BRAD @ W50) / (BRAD @ W65)) @ BRAD
XYZ50_TO_ROMM = np.array([[1.3460, -0.2556, -0.0511], [-0.5446, 1.5082, 0.0205], [0, 0, 1.2123]])


def lab(xyz):
    f = lambda t: np.where(t > 216 / 24389, np.cbrt(t), (24389 / 27 * t + 16) / 116)
    fx, fy, fz = f(xyz / W50)
    return np.array([116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)])


def main():
    img = np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(float)
    k = img.shape[1] / 2000
    half = int(55 * k)
    rows = []
    for c, x in XS.items():
        for r, y in YS.items():
            cx, cy = int(x * k), int(y * k)
            p = img[cy - half:cy + half, cx - half:cx + half].reshape(-1, 3)
            med = np.median(p, 0)
            xyz = D65_TO_D50 @ (M_ADOBE @ ((med / 255) ** (563 / 256)))
            rows.append(dict(patch=f'{c}{r}', adobeRGB8=med.round(2).tolist(), spread=np.std(p, 0).round(2).tolist(),
                             XYZ_D50_display=xyz.round(5).tolist(),
                             prophoto_linear_display=(XYZ50_TO_ROMM @ xyz).round(5).tolist(),
                             Lab_D50_display=lab(xyz).round(2).tolist()))
    json.dump(rows, open(sys.argv[2], 'w'), indent=1)


if __name__ == '__main__':
    main()
