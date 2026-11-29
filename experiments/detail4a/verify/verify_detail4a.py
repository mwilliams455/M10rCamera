"""Verify DETAIL4A against a real phone capture without a phone or Android build.

  python verify_detail4a.py --app PATCHED_APP_ROOT --assets CONTRAST_ASSETS_DIR \
      --dng IMG.dng --sidecar IMG_M10R_CAPTURE1B.json [--jpeg IMG.jpg] [--work DIR] [--out result.json]

PATCHED_APP_ROOT is a directory containing app/src/main/cpp after detail4a.patch
(the assembled PhotonCamera directory, or an overlay copy with the patches applied).
CONTRAST_ASSETS_DIR is checkpoints/contrast4b/contrast_assets.

Checks:
  1. replay      the 1.51 colour path replay against the saved JPEG (if --jpeg)
  2. native      m10rDetail4A.h on the full-resolution replay, DETAIL3D control mode
  3. reference   independent numpy reference vs the native result
  4. jni         the real m10rRender.cpp entry points (nativeEdgePass, nativeDetailPass4A)
                 compiled on host with a stub bitmap API and a minimal JNIEnv
  5. clean       on a low-noise stand-in DETAIL4A must equal DETAIL3D byte for byte
Requires g++ (C++17), a JDK (for jni.h), Python 3.10+, numpy, scipy, Pillow, tifffile.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'replay'))
sys.path.insert(0, HERE)
import dngread  # noqa: E402
import m10r_replay as rp  # noqa: E402
import detail4a_ref  # noqa: E402


def jdk_include():
    javac = subprocess.check_output(['bash', '-lc', 'readlink -f "$(command -v javac)"'], text=True).strip()
    home = os.path.dirname(os.path.dirname(javac))
    return os.path.join(home, 'include')


def scale_table(cpp_dir):
    src = open(os.path.join(cpp_dir, 'm10rRender.cpp')).read()
    body = src[src.index('kM10RHighEdgeScale[16384] = {') + len('kM10RHighEdgeScale[16384] = {'):]
    t = np.array([int(v) for v in re.findall(r'\d+', body[:body.index('};')])], np.uint16)
    assert t.shape == (16384,), t.shape
    return t


def write_rgba(path, rgb):
    h, w, _ = rgb.shape
    np.concatenate([rgb, np.full((h, w, 1), 255, np.uint8)], -1).tofile(path)


def read_rgb(path, h, w):
    return np.fromfile(path, np.uint8).reshape(h, w, 4)[..., :3]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--app', required=True); ap.add_argument('--assets', required=True)
    ap.add_argument('--dng', required=True); ap.add_argument('--sidecar', required=True)
    ap.add_argument('--jpeg'); ap.add_argument('--work'); ap.add_argument('--out')
    a = ap.parse_args()
    work = a.work or tempfile.mkdtemp(prefix='detail4a_')
    os.makedirs(work, exist_ok=True)
    cpp = os.path.join(a.app, 'app', 'src', 'main', 'cpp')
    res = {}

    side = json.load(open(a.sidecar))
    d = dngread.read(a.dng)
    neutral = np.array(side['sourceSensorNeutral'])
    w2o = np.array(side['renderedColor1A']['workingToOutput']).reshape(3, 3)
    contrast = side.get('contrast4B', {}).get('setting', 'medium').lower()
    contrast = {'standard': 'medium'}.get(contrast, contrast)
    tone, dg = rp.load_tables(a.assets, contrast)
    prep = rp.prepare(d, neutral)
    res['colour'] = {
        'contrast': contrast,
        'ca9_replay': prep['ca9'].tolist(), 'ca9_sidecar': side.get('m10rCa9Gains'),
        'scene_xy_replay': prep['xy'].round(6).tolist(),
        'scene_xy_sidecar': [side.get('sceneWhiteX'), side.get('sceneWhiteY')],
        'net_linear_minus_PCS_S_maxabs': float(np.abs(prep['t2w'] @ prep['src'] - rp.PCS @ prep['S']).max()),
    }

    if a.jpeg:
        half = rp.orient(rp.render(rp.linear_camera(d, full_res=False), prep, w2o, tone, dg), d['orientation'])
        app = Image.open(a.jpeg).resize((half.shape[1], half.shape[0]), Image.BOX)
        sb = np.asarray(Image.fromarray(np.ascontiguousarray(half)).filter(ImageFilter.GaussianBlur(4))).astype(float)
        ab = np.asarray(app.filter(ImageFilter.GaussianBlur(4))).astype(float)
        diff = sb - ab
        res['replay'] = {'blurred_mae_rgb': np.abs(diff).reshape(-1, 3).mean(0).round(3).tolist(),
                         'blurred_mean_diff_rgb': diff.reshape(-1, 3).mean(0).round(3).tolist(),
                         'blurred_p95_abs_rgb': np.percentile(np.abs(diff), 95, axis=(0, 1)).tolist()}

    pre = np.ascontiguousarray(rp.orient(rp.render(rp.linear_camera(d), prep, w2o, tone, dg), d['orientation']))
    h, w, _ = pre.shape
    Image.fromarray(pre).save(os.path.join(work, 'pre_edge.png'))
    iso = int(side.get('edgeIso') or 100)
    tab = scale_table(cpp)
    tab.astype('<u2').tofile(os.path.join(work, 'scale.u16'))
    write_rgba(os.path.join(work, 'pre.rgba'), pre)

    inc = jdk_include()
    host = os.path.join(work, 'detail4a_host'); jni = os.path.join(work, 'jni_host')
    subprocess.check_call(['g++', '-std=c++17', '-O2', '-pthread', '-I' + cpp, '-o', host,
                           os.path.join(HERE, 'detail4a_host.cpp')])
    subprocess.check_call(['g++', '-std=c++17', '-O2', '-pthread', '-I' + os.path.join(HERE, 'stub'),
                           '-I' + inc, '-I' + os.path.join(inc, 'linux'), '-I' + cpp, '-o', jni,
                           os.path.join(HERE, 'jni_host.cpp'), os.path.join(cpp, 'm10rRender.cpp')])

    def run_host(inp, outp, mode, stats):
        subprocess.check_call([host, inp, outp, str(w), str(h), str(iso), os.path.join(work, 'scale.u16'), mode, stats])
        return {l.split()[0]: l.split()[1:] for l in open(stats)}

    p = lambda n: os.path.join(work, n)
    s4 = run_host(p('pre.rgba'), p('out4a.rgba'), '4a', p('st4a.txt'))
    s3 = run_host(p('pre.rgba'), p('out3d.rgba'), '3d', p('st3d.txt'))
    res['native'] = {'iso': iso, 'detail3d_affected': int(s3['affected'][0]), 'detail4a_affected': int(s4['affected'][0]),
                     'luma_nr': s4['luma_nr'][0] == '1', 'chroma_nr': s4['chroma_nr'][0] == '1',
                     'core_min': float(s4['core_min'][0]), 'core_max': float(s4['core_max'][0]),
                     'host_nr_ms': float(s4['nr_ms'][0]), 'host_edge_ms': float(s4['edge_ms'][0]),
                     'scratch_bytes': int(s4['scratch_bytes'][0])}

    ref, st = detail4a_ref.run(pre, iso, tab)
    c4 = read_rgb(p('out4a.rgba'), h, w)
    m = np.abs(c4.astype(int) - ref).max(-1)
    res['reference'] = {'exact_fraction': float((m == 0).mean()), 'max_abs': int(m.max()),
                        'affected_equal': st['affected'] == res['native']['detail4a_affected'],
                        'sigma_max_abs_diff': max(float(np.abs(np.array(s4[k], float) - st[k]).max())
                                                  for k in ('sigmaY', 'sigmaCb', 'sigmaCr', 'sigmaHp'))}

    out = subprocess.run([jni, p('pre.rgba'), str(w), str(h), p('out3d.rgba'), p('out4a.rgba')],
                         capture_output=True, text=True)
    res['jni'] = {'exit': out.returncode, 'log': out.stdout.strip().splitlines()}

    clean = np.asarray(Image.fromarray(pre).resize((w // 3, h // 3), Image.BOX).resize((w, h), Image.BICUBIC))
    write_rgba(p('clean.rgba'), clean)
    c4s = run_host(p('clean.rgba'), p('clean4a.rgba'), '4a', p('cst4a.txt'))
    run_host(p('clean.rgba'), p('clean3d.rgba'), '3d', p('cst3d.txt'))
    res['clean'] = {'identical_to_detail3d': bool(np.array_equal(np.fromfile(p('clean4a.rgba'), np.uint8),
                                                                 np.fromfile(p('clean3d.rgba'), np.uint8))),
                    'luma_nr': c4s['luma_nr'][0] == '1', 'chroma_nr': c4s['chroma_nr'][0] == '1',
                    'core_max': float(c4s['core_max'][0])}
    Image.fromarray(c4).save(p('detail4a.png'))
    Image.fromarray(read_rgb(p('out3d.rgba'), h, w)).save(p('detail3d.png'))

    ok = (res['reference']['max_abs'] <= 2 and res['reference']['exact_fraction'] > 0.9999
          and res['reference']['affected_equal'] and res['jni']['exit'] == 0 and res['clean']['identical_to_detail3d'])
    res['status'] = 'PASS' if ok else 'FAIL'
    res['work'] = work
    text = json.dumps(res, indent=1)
    print(text)
    if a.out: open(a.out, 'w').write(text + '\n')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
