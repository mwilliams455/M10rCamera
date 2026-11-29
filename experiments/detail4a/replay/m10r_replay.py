"""Host replay of the 1.51 photographic colour path from a saved phone DNG.

Replicates, in numpy:
  * M10RNativeRenderer.buildSourceModel / prepareColour  (source model, scene white,
    M10-R synthetic neutral, CA9 gains, srcToTargetCamera)
  * M10RRenderedColor1A.reconstruct                        (CC0 from the gains)
  * m10rRender.cpp nativeProcessTile                       (CA9 clip, CC0, Ya tone gain,
    CC1/DG order, 8-bit publication) and m10rToneCal1A.h  (TONECAL1A)

It needs the CONTRAST4B contrast assets (tone_*_q15.u32le, dg_expanded_u16le.bin).
Demosaic is Malvar-He-Cutler (full res) or 2x2 superpixel (half res), a stand-in
for AMaZE. On the 2026-11-29 17:53 capture the half-res replay matches the saved
1.51 JPEG to a blurred mean absolute error of 0.4-1.9 codes per channel.
"""
import os
import sys

import numpy as np
from scipy.ndimage import convolve

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

INPUT_MAX = 0x3FFF
M10_CM_A = np.array([0.71240234, -0.25, -0.04345703, -0.57373047, 1.55224609, 0.35961914,
                     -0.10961914, 0.29223633, 0.77441406]).reshape(3, 3)
M10_CM_D65 = np.array([0.48779297, -0.12866211, -0.04858398, -0.58398438, 1.37011719, 0.22070313,
                       -0.18041992, 0.33691406, 0.52514648]).reshape(3, 3)
BRAD = np.array([0.8951, 0.2664, -0.1614, -0.7502, 1.7135, 0.0367, 0.0389, -0.0685, 1.0296]).reshape(3, 3)
BRAD_INV_FW = np.array([.9869929, -.1470543, .1599627, .4323053, .5183603, .0492912,
                        -.0085287, .0400428, .9684867]).reshape(3, 3)
PCS = np.array([1.346, -.2556, -.0511, -.5446, 1.5082, .0205, 0, 0, 1.2123]).reshape(3, 3)
D50_XY = np.array([0.3457, 0.3585])
D50_XYZ = np.array([0.9642, 1.0, 0.8249])
ILLUMINANT_K = {17: 2856, 20: 5503, 21: 6504, 23: 5003, 24: 3200}
LOCUS = [(0, .18006, .26352, -.24341, 1.029197954), (10, .18066, .26589, -.25479, 1.031948615),
         (20, .18133, .26846, -.26876, 1.035486329), (30, .18208, .27119, -.28539, 1.039926657),
         (40, .18293, .27407, -.30470, 1.045390879), (50, .18388, .27709, -.32675, 1.052029259),
         (60, .18494, .28021, -.35156, 1.059997374), (70, .18611, .28342, -.37915, 1.069464690),
         (80, .18740, .28668, -.40955, 1.080616122), (90, .18880, .28997, -.44278, 1.093642596),
         (100, .19032, .29326, -.47888, 1.108749771), (125, .19462, .30141, -.58204, 1.157052532),
         (150, .19962, .30921, -.70471, 1.223362654), (175, .20525, .31647, -.84901, 1.311799520),
         (200, .21142, .32312, -1.01820, 1.427140932), (225, .21807, .32909, -1.21680, 1.574992775),
         (250, .22511, .33439, -1.45120, 1.762379482), (275, .23247, .33904, -1.72980, 1.998051060),
         (300, .24010, .34308, -2.06370, 2.293219939), (325, .24792, .34655, -2.46810, 2.662990350),
         (350, .25591, .34951, -2.96410, 3.128240529), (375, .26400, .35200, -3.58140, 3.718390238),
         (400, .27218, .35407, -4.36330, 4.476425682), (425, .28039, .35577, -5.37620, 5.468411693),
         (450, .28863, .35714, -6.72620, 6.800129884), (475, .29685, .35823, -8.59550, 8.653474461),
         (500, .30505, .35907, -11.3240, 11.368068260), (525, .31320, .35968, -15.6280, 15.659961170),
         (550, .32129, .36011, -23.3250, 23.346426390), (575, .32931, .36038, -40.7700, 40.782262080),
         (600, .33724, .36051, -116.450, 116.454293600)]


# ------------------------------------------------------------------ camera input
def linear_camera(d, full_res=True):
    """Black-subtracted, white-normalised, lens-shading-corrected camera RGB (sensor orientation)."""
    import dngread

    raw = (d['raw'] - d['black'][0]) / (d['white'] - d['black'][0])
    raw = dngread.apply_gainmaps(raw, d['gainmaps'])
    return mhc(raw, d['cfa']) if full_res else superpixel(raw, d['cfa'])


def superpixel(raw, cfa):
    q = [raw[0::2, 0::2], raw[0::2, 1::2], raw[1::2, 0::2], raw[1::2, 1::2]]
    r = sum(q[i] for i in range(4) if cfa[i] == 0)
    b = sum(q[i] for i in range(4) if cfa[i] == 2)
    g = sum(q[i] for i in range(4) if cfa[i] == 1) / 2
    return np.stack([r, g, b], -1)


def mhc(raw, cfa):
    """Malvar-He-Cutler 5x5 demosaic."""
    h, w = raw.shape
    pos = [(0, 0), (0, 1), (1, 0), (1, 1)]
    rm = np.zeros((h, w), bool); bm = np.zeros((h, w), bool)
    rrow = np.zeros((h, w), bool); brow = np.zeros((h, w), bool)
    for i, (y, x) in enumerate(pos):
        if cfa[i] == 0: rm[y::2, x::2] = True; rrow[y::2, :] = True
        if cfa[i] == 2: bm[y::2, x::2] = True; brow[y::2, :] = True
    gm = ~(rm | bm)
    k_g = np.array([[0, 0, -1, 0, 0], [0, 0, 2, 0, 0], [-1, 2, 4, 2, -1], [0, 0, 2, 0, 0], [0, 0, -1, 0, 0]]) / 8
    k_row = np.array([[0, 0, .5, 0, 0], [0, -1, 0, -1, 0], [-1, 4, 5, 4, -1], [0, -1, 0, -1, 0], [0, 0, .5, 0, 0]]) / 8
    k_diag = np.array([[0, 0, -1.5, 0, 0], [0, 2, 0, 2, 0], [-1.5, 0, 6, 0, -1.5], [0, 2, 0, 2, 0], [0, 0, -1.5, 0, 0]]) / 8
    c = lambda k: convolve(raw, k, mode='mirror')
    g_at, row, col, dia = c(k_g), c(k_row), c(k_row.T), c(k_diag)
    out = np.zeros((h, w, 3))
    out[..., 1] = np.where(gm, raw, g_at)
    r = np.where(rm, raw, 0.0); b = np.where(bm, raw, 0.0)
    r = np.where(gm & rrow, row, r); r = np.where(gm & brow, col, r); r = np.where(bm, dia, r)
    b = np.where(gm & brow, row, b); b = np.where(gm & rrow, col, b); b = np.where(rm, dia, b)
    out[..., 0] = r; out[..., 2] = b
    return out


# ------------------------------------------------------------------ colour model
def xyz(xy):
    return np.array([xy[0] / xy[1], 1.0, (1 - xy[0] - xy[1]) / xy[1]])


def leica_t(xy):
    x, y = xy; den = 1.5 - x + 6 * y; u = 2 * x / den; v = 3 * y / den; prev = None
    for i in range(1, len(LOCUS)):
        r = LOCUS[i]; dist = ((v - r[2]) - (u - r[1]) * r[3]) / r[4]
        if dist <= 0:
            cur = -dist
            f = 0.0 if i == 1 else (cur / (prev + cur) if prev + cur > 0 else 0.5)
            mired = LOCUS[i - 1][0] * f + r[0] * (1 - f)
            return 1e6 / mired if mired > 0 else 1e5
        prev = dist
    return 1e6 / LOCUS[-1][0]


def m10_cm(kelvin):
    if kelvin <= 2856: return M10_CM_A.copy()
    if kelvin >= 6504: return M10_CM_D65.copy()
    g = (1 / kelvin - 1 / 6504) / (1 / 2856 - 1 / 6504)
    return g * M10_CM_A + (1 - g) * M10_CM_D65


def map_white(src_xy, dst_xy):
    a = BRAD @ xyz(src_xy); b = BRAD @ xyz(dst_xy)
    return np.linalg.inv(BRAD) @ np.diag(b / a) @ BRAD


def source_to_target_camera(sensor_to_xyz_d50, scene_xy, scene_kelvin):
    """prepareColour: unbalanced physical camera RGB to unbalanced M10-R RGB."""
    return m10_cm(scene_kelvin) @ (map_white(D50_XY, scene_xy) @ sensor_to_xyz_d50)


def source_model(d, neutral, scale=(1.0, 1.0, 1.0)):
    """buildSourceModel. scale is a per-stream RAW multiplier (PEER_STREAM.md convention)."""
    s = np.asarray(scale, float); n_ref = np.asarray(neutral, float) * s
    cc1, cc2, cm1, cm2 = d['CC1'], d['CC2'], d['CM1'], d['CM2']
    t1, t2 = ILLUMINANT_K[d['ill1']], ILLUMINANT_K[d['ill2']]
    w = 0.5
    for _ in range(30):
        m = w * (cc1 @ cm1) + (1 - w) * (cc2 @ cm2)
        x = np.linalg.solve(m, n_ref); k = leica_t(x[:2] / x.sum())
        lo, hi = sorted([t1, t2])
        if k <= lo: w_new = 0.0 if t1 > t2 else 1.0
        elif k >= hi: w_new = 1.0 if t1 > t2 else 0.0
        else: w_new = (1 / k - 1 / t2) / (1 / t1 - 1 / t2)
        done = abs(w_new - w) < 1e-9; w = w_new
        if done: break
    cc = w * cc1 + (1 - w) * cc2
    fm = w * d['FM1'] + (1 - w) * d['FM2']
    fm = fm * (D50_XYZ / (fm @ np.ones(3)))[:, None]
    sensor_to_xyz_d50 = fm @ np.diag(1 / np.linalg.solve(cc, n_ref)) @ np.linalg.inv(cc) @ np.diag(s)
    m = w * (cc1 @ cm1) + (1 - w) * (cc2 @ cm2)
    x = np.linalg.solve(m, n_ref); xy = x[:2] / x.sum()
    return dict(S=sensor_to_xyz_d50, xy=xy, K=leica_t(xy), weight_illuminant1=w, n_ref=n_ref)


def _quantize_cc(m):
    for s in (0, 1, 2, 3):
        den = 1 << (9 - s); v = m * den; r = np.sign(v) * np.floor(np.abs(v) + .5)
        clipped = ((r < -2048) | (r > 2047)).sum(); r = np.clip(r, -2048, 2047)
        if clipped == 0 or s == 3: return r / den


def rendered_cc0(gains):
    """M10RRenderedColor1A.reconstruct: effective targetToWorking for these CA9 gains."""
    pa = np.round(M10_CM_A * 4096) / 4096; pd = np.round(M10_CM_D65 * 4096) / 4096
    prof = lambda k: (lambda f: f * pa + (1 - f) * pd)(np.clip((1 / k - 1 / 6504) / (1 / 2856 - 1 / 6504), 0, 1))
    n = 256.0 / np.asarray(gains, float); xy = D50_XY.copy()
    for p in range(15):
        w = np.linalg.solve(prof(leica_t(xy)), n); nx = w[:2] / w.sum()
        if np.abs(nx - xy).sum() < 1e-7: xy = nx; break
        xy = (nx + xy) / 2 if p == 14 else nx
    k = leica_t(xy)
    adapt = BRAD_INV_FW @ np.diag((BRAD @ xyz(xy)) / (BRAD @ xyz(D50_XY))) @ BRAD
    work = PCS @ np.linalg.inv(prof(k) @ adapt)
    return _quantize_cc(work * n[None, :]) / n[None, :]


def prepare(d, neutral, scale=(1.0, 1.0, 1.0)):
    """prepareColour + rendered CC0: everything nativeProcessTile needs except CC1."""
    sm = source_model(d, neutral, scale)
    src = source_to_target_camera(sm['S'], sm['xy'], sm['K'])
    tn = m10_cm(sm['K']) @ xyz(sm['xy']); tn = tn / tn[1]
    ca9 = np.clip(np.round(256 / tn), 1, 2000).astype(int)
    sm.update(src=src, target_neutral=tn, ca9=ca9, t2w=rendered_cc0(ca9))
    return sm


# ------------------------------------------------------------------ pixel core
def load_tables(assets_dir, contrast='high'):
    tone = np.fromfile(os.path.join(assets_dir, f'tone_{contrast}_q15.u32le'), '<u4').astype(np.int64)
    dg = np.fromfile(os.path.join(assets_dir, 'dg_expanded_u16le.bin'), '<u2').astype(np.int64)
    return tone, dg


def _tone_in(y):
    q = np.floor(np.clip(np.nan_to_num(y), 0, 1) * INPUT_MAX + 0.5).astype(np.int64)
    return np.clip(q, 0, INPUT_MAX)


def process(cam, src, ca9, t2w, w2o, tone, dg, cc1_before_dg=True, tonecal=True):
    """nativeProcessTile (+ TONECAL1A). Returns uint8 RGB in sensor orientation."""
    t = cam @ src.T
    g = np.asarray(ca9) / 256.0
    t = np.clip(t * g, 0, 1) / g
    lin = t @ t2w.T
    ytc = (1024 * lin[..., 0] + 2661 * lin[..., 1] + 410 * lin[..., 2]) / 4096
    xx = np.clip(_tone_in(ytc), 0, 20479)
    tone_y = ((xx * tone[xx >> 1]) >> 15) / INPUT_MAX
    gain = np.where(ytc > 1e-12, tone_y / np.maximum(ytc, 1e-12), 0)
    tl = lin * gain[..., None]
    x = _tone_in(tl @ w2o.T) if cc1_before_dg else _tone_in(tl)
    out = dg[np.clip(x, 0, 0x7FFF)] / 16383.0
    if not cc1_before_dg: out = out @ w2o.T
    out8 = np.floor(np.clip(out, 0, 1) * 255 + 0.5)
    return (tonecal1a(out8) if tonecal else out8).astype(np.uint8)


def render(cam, prep, w2o, tone, dg, cc1_before_dg=True, rows=512):
    out = np.zeros(cam.shape, np.uint8)
    for y0 in range(0, cam.shape[0], rows):
        out[y0:y0 + rows] = process(cam[y0:y0 + rows], prep['src'], prep['ca9'], prep['t2w'], w2o,
                                    tone, dg, cc1_before_dg)
    return out


_B = (-3.229545380578171, -0.25128474545011054, -0.17860038493017244)


def tonecal1a(rgb8):
    lin = lambda v: np.where(v / 255 <= 0.04045, v / 255 / 12.92, ((v / 255 + 0.055) / 1.055) ** 2.4)
    f = lambda x: np.where(x > 216 / 24389, np.cbrt(x), (24389 / 27 * x + 16) / 116)
    fi = lambda x: np.where(x > 6 / 29, x ** 3, (116 * x - 16) / (24389 / 27))
    enc = lambda x: np.clip(np.floor(np.where(np.clip(x, 0, 1) <= 0.0031308, 12.92 * np.clip(x, 0, 1),
                            1.055 * np.power(np.clip(x, 0, 1), 1 / 2.4) - 0.055) * 255 + 0.5), 0, 255)
    r, g, b = [lin(rgb8[..., i]) for i in range(3)]
    y = 0.212671 * r + 0.715160 * g + 0.072169 * b; fy = f(y); L = 116 * fy - 16
    t = np.clip(L / 100, 0, 1)
    delta = 4 * t * (1 - t) * (_B[0] + _B[1] * (2 * t - 1) + _B[2] * (6 * t * t - 6 * t + 1)) / 116
    fx = f((0.412453 * r + 0.357580 * g + 0.180423 * b) / 0.950456)
    fz = f((0.019334 * r + 0.119193 * g + 0.950227 * b) / 1.088754)
    X1 = 0.950456 * fi(fx + delta); Y1 = fi(fy + delta); Z1 = 1.088754 * fi(fz + delta)
    return np.stack([enc(3.240481343200527 * X1 - 1.537151516271318 * Y1 - 0.498536326168887 * Z1),
                     enc(-0.969254949996569 * X1 + 1.875990001489891 * Y1 + 0.041555926558293 * Z1),
                     enc(0.055646639135177 * X1 - 0.204041338366511 * Y1 + 1.057311069645344 * Z1)], -1)


def orient(img, orientation):
    return {6: np.rot90(img, -1), 8: np.rot90(img, 1), 3: np.rot90(img, 2)}.get(orientation, img)
