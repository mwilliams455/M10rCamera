"""Exercise the shipped C++ resampler and optionally compare its saved JPGs with Leica examples."""
import argparse
import ctypes as C
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile

import cv2
import numpy as np


class Image(C.Structure):
    _fields_ = [("pixels", C.c_void_p), ("width", C.c_int), ("height", C.c_int), ("stride", C.c_int)]


def build_warp(folder):
    cpp = Path(__file__).resolve().parent / "overlay/app/src/main/cpp"
    wrapper = folder / "warp.cpp"
    wrapper.write_text('''#include "m10rPerspectiveWarp.hpp"
using namespace m10r_perspective;
extern "C" int apply(Image source, Image output, const double* corners,
                     const double* lens, const double* matrix, const int* bounds) {
    return warp(source,output,corners,lens,matrix,bounds);
}
''')
    binary = folder / "warp.so"
    subprocess.run(["c++", "-std=c++17", "-O3", "-ffp-contract=off", "-Wall", "-Wextra", "-Werror",
                    "-fPIC", "-shared", "-I", str(cpp), str(wrapper), "-o", str(binary)], check=True)
    native = C.CDLL(str(binary)).apply
    native.argtypes = [Image, Image, *[C.c_void_p]*4]
    native.restype = C.c_int

    def warp(image, size, corners, lens=None, affine=(1, 0, 0, 0, 1, 0), bounds=None, expect=0):
        def descriptor(a):
            return Image(a.ctypes.data, a.shape[1], a.shape[0], a.strides[0])
        if bounds is None:
            bounds = [0, 0, image.shape[1], image.shape[0]]
        if lens is None:
            lens = [1, 1, 0, 0, 0, 0, 0, 0, 0, 0]
        args = [np.ascontiguousarray(v, dtype=t) for v, t in
                [(corners, np.float64), (lens, np.float64), (affine, np.float64), (bounds, np.int32)]]
        out = np.zeros((size[1], size[0], 4), dtype=np.uint8)
        result = native(descriptor(image), descriptor(out), *[a.ctypes.data for a in args])
        assert result == expect, (result, expect)
        return out

    return warp


def synthetic(warp):
    w, h = 192, 128
    source = np.random.default_rng(175).integers(0, 256, (h, w+13, 4), dtype=np.uint8)[:, :w]
    source[:, :, 3] = 255
    quad = np.array([[0, 0], [w, 0], [w, h], [0, h]], dtype=np.float64)
    assert np.array_equal(warp(source, (w,h), quad), source)
    tilted = np.array([[8, 12], [179, 4], [159, 121], [32, 102]], dtype=np.float64)
    reference = warp(source, (144,96), tilted)
    transforms = [(1,0,0,0,1,0), (0,-1,h,1,0,0), (-1,0,w,0,-1,h), (0,1,0,-1,0,w)]
    for turn, transform in enumerate(transforms):
        rotated = np.ascontiguousarray(np.rot90(source,-turn))
        out = warp(rotated, (96,144) if turn%2 else (144,96), np.roll(tilted,turn,axis=0), affine=transform)
        assert np.max(np.abs(out.astype(int)-np.rot90(reference,-turn).astype(int))) <= 1
    # A non-centred, binned copy containing a padded right margin.
    crop = source[12:112:2, 20:170:2]
    padded = np.full((50,80,4), 239, dtype=np.uint8)
    padded[:,:75] = crop
    assert np.array_equal(warp(padded,(75,50),quad*[150/w,100/h]+[20,12],
                               affine=(.5,0,-10,0,.5,-6),bounds=(0,0,75,50)),crop)
    warp(padded,(75,50),quad,affine=(.5,0,-10,0,.5,-6),bounds=(0,0,75,50),expect=2)
    warp(source,(144,96),tilted[[0,2,1,3]],expect=1)

    # Independent double-precision optical reference. Interior points must follow radial
    # distortion too, which a homography through four distorted corners cannot reproduce.
    lens = [115, 98, 100.1, 63.8, 2.4, -.12, .014, -.0009, .004, -.003]
    optical = warp(source,(144,96),tilted,lens=lens)
    y,x = np.mgrid[:96,:144]
    target = np.dstack(((x+.5)/144,(y+.5)/96)).astype(np.float64)
    H = cv2.getPerspectiveTransform(np.float32([[0,0],[1,0],[1,1],[0,1]]),tilted.astype(np.float32))
    ideal = cv2.perspectiveTransform(target,H)
    ry=(ideal[:,:,1]-lens[3])/lens[1]
    rx=(ideal[:,:,0]-lens[2]-lens[4]*ry)/lens[0]
    r2=rx**2+ry**2
    scale=1+lens[5]*r2+lens[6]*r2**2+lens[7]*r2**3
    dx=rx*scale+2*lens[8]*rx*ry+lens[9]*(r2+2*rx**2)
    dy=ry*scale+2*lens[9]*rx*ry+lens[8]*(r2+2*ry**2)
    px=lens[0]*dx+lens[4]*dy+lens[2]-.5
    py=lens[1]*dy+lens[3]-.5
    ix=px.astype(int); iy=py.astype(int)
    wx=(px-ix)[:,:,None]; wy=(py-iy)[:,:,None]
    correct=((1-wx)*source[iy,ix]+wx*source[iy,ix+1])*(1-wy)+((1-wx)*source[iy+1,ix]+wx*source[iy+1,ix+1])*wy
    error=int(np.max(np.abs(optical.astype(int)-np.rint(correct).astype(int))))
    assert error<=1
    return {"identityPixelExact":True,"quarterTurns":4,"cropBinningPadding":True,
            "invalidGeometryAndCoverageRejected":True,"distortedReferenceMax8bitError":error}


def focal_sweep(warp, folder):
    research = Path(__file__).resolve().parents[2] / "research/perspective-control"
    harness = folder / "Sweep.java"
    harness.write_text('''import static com.particlesdevs.photoncamera.m10r.M10RPhonePerspective.*;
public class Sweep {
    public static void main(String[] args) {
        Box field = new Box(0, 0, 72, 48);
        for (int i = 0; i <= 400; i++) {
            double fx = .5 * Math.pow(10000, i / 400.0) * 72 / 36;
            for (int rotation = 0; rotation < 360; rotation += 90) {
                Guide g = solve(new Lens(fx, fx, 36, 24, 0), field, new Pose(12, -3, rotation));
                if (!g.crop().valid()) throw new AssertionError("missing guide");
                StringBuilder row = new StringBuilder(Integer.toString(rotation));
                for (var corner : g.crop().corners()) {
                    var p = g.working().pixel(corner);
                    row.append(' ').append(p.x()).append(' ').append(p.y());
                }
                System.out.println(row);
            }
        }
    }
}''')
    subprocess.run(["javac", "-d", str(folder), str(research/"M10RPerspectiveGeometry.java"),
                    str(research/"M10RPhonePerspective.java"), str(harness)], check=True)
    rows = subprocess.check_output(["java","-XX:-UsePerfData","-Xlog:all=warning:stderr","-cp",str(folder),"Sweep"],text=True).splitlines()
    image = np.random.default_rng(9).integers(1,255,(48,72,4),dtype=np.uint8)
    transforms = [(1,0,0,0,1,0),(0,-1,48,1,0,0),(-1,0,72,0,-1,48),(0,1,0,-1,0,72)]
    for row in rows:
        rotation, *numbers = row.split()
        turn = int(rotation)//90
        quad = np.float64(numbers).reshape(4,2)
        source = np.ascontiguousarray(np.rot90(image,-turn))
        size = (source.shape[1],source.shape[0])
        out = warp(source,size,np.roll(quad,turn,axis=0),affine=transforms[turn])
        assert np.all(out[:,:,3]==255) and np.min(out[:,:,:3])>0
    assert len(rows)==1604
    return {"equivalentMm":[0.5,5000],"distinctFocals":401,"orientations":[0,90,180,270],
            "nativeImagesRendered":len(rows)}


def leica(warp, folder, photos):
    root = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location("leica_replay",root/"research/perspective-control/replay.py")
    replay = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(replay)
    result = []
    for name in ("R1007840","R1007888","R1007901"):
        before, after = photos/f"{name}_ohne.jpg", photos/f"{name}_mit.jpg"
        original = cv2.cvtColor(cv2.imread(str(before)),cv2.COLOR_BGR2RGBA)
        h,w = original.shape[:2]
        corners = np.array(replay.photograph(before)["corners"])*[w,h]
        out = warp(original,(3*min(w//3,h//2),2*min(w//3,h//2)),corners)
        saved = folder/f"{name}_175.jpg"
        assert cv2.imwrite(str(saved),cv2.cvtColor(out,cv2.COLOR_RGBA2BGR),[cv2.IMWRITE_JPEG_QUALITY,95])
        inliers, displacement, _, _ = replay.register_images(saved,after,[[0,0],[1,0],[1,1],[0,1]])
        result.append({"file":name,"width":out.shape[1],"height":out.shape[0],"matches":inliers,
                       "medianPx":displacement[0],"p90Px":displacement[1]})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--photos",type=Path)
    args = parser.parse_args()
    cv2.setNumThreads(1)
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        warp=build_warp(folder)
        report={"synthetic":synthetic(warp),"focalSweep":focal_sweep(warp,folder)}
        if args.photos:
            report["publishedPairs"]=leica(warp,folder,args.photos)
        print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
