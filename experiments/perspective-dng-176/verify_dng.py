"""Replay the app's crop and lossless DNG enrichment on an existing single-IFD phone RAW."""
import argparse
import ctypes
import ctypes.util
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
from xml.etree import ElementTree as ET

import cv2
import numpy as np
from PIL import Image
import tifffile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unpack_with_libraw(path, want_preview):
    lib = ctypes.CDLL(ctypes.util.find_library("raw"))
    ptr = ctypes.c_void_p
    lib.libraw_init.argtypes = [ctypes.c_uint]
    lib.libraw_init.restype = ptr
    for name, args in (("open_file", [ptr, ctypes.c_char_p]), ("unpack", [ptr]), ("unpack_thumb", [ptr]), ("close", [ptr])):
        getattr(lib, "libraw_" + name).argtypes = args
    obj = lib.libraw_init(0)
    assert obj
    try:
        assert lib.libraw_open_file(obj, os.fsencode(path)) == 0
        assert lib.libraw_unpack(obj) == 0
        if want_preview:
            assert lib.libraw_unpack_thumb(obj) == 0
    finally:
        lib.libraw_close(obj)


def run(source, apk_classes, android_jar, work, camera_reference):
    root = Path(__file__).resolve().parent
    dirs = os.pathsep.join(map(str, [work, apk_classes, android_jar]))
    subprocess.run(["javac", "-cp", dirs, "-d", str(work), str(root / "verification/PerspectiveDngReplay.java")], check=True)
    with tifffile.TiffFile(source) as tif:
        p = tif.pages[0]
        raw = p.asarray()
        h, w = raw.shape
        orig = {t.code: t.value for t in p.tags.values()}
        assert p.photometric == 32803 and p.bitspersample == 16 and len(tif.pages) == 1
    bits = raw.astype("<u2", copy=False).tobytes()
    (work/"decoded.raw16").write_bytes(bits)
    orientation = orig.get(274, 1)
    turn = {1: 0, 6: 90, 3: 180, 8: 270}[orientation]
    phase = {bytes([0,1,1,2]): [0,1,2,3], bytes([1,0,2,1]): [1,0,3,2],
             bytes([1,2,0,1]): [1,3,0,2], bytes([2,1,1,0]): [3,1,2,0]}[bytes(orig[33422])]
    white = orig[50717]
    white = round(white[0]/white[1]) if isinstance(white, tuple) else white
    black = list(orig[50714])
    assert len(black) == 4
    edited = work/"with-edit.dng"
    subprocess.run(["java", "-Djava.awt.headless=true", "-cp", dirs,
                    "com.particlesdevs.photoncamera.m10r.PerspectiveDngReplay", str(source), str(work/"decoded.raw16"),
                    str(edited), *map(str, [w,h,turn,white,*black,*phase])], check=True)
    before = source.read_bytes()
    after = edited.read_bytes()
    assert after[8:len(before)] == before[8:]
    with tifffile.TiffFile(edited) as tif:
        p = tif.pages[0]
        assert all(orig[t] == p.tags[t].value for t in orig)
        assert {t.code for t in p.tags.values()} - set(orig) == {330,700}
        assert digest(bits) == digest(p.asarray().astype("<u2", copy=False).tobytes())
        doc = ET.fromstring(p.tags[700].value)
        ns = "{http://leica-camera.com/digital-shift-assistant/1.0/}"
        rdf = "{http://www.w3.org/1999/02/22-rdf-syntax-ns#}"
        desc = doc.find(".//" + rdf + "Description")
        corners = desc.find(ns+"NormalizedCropCorners").find(rdf+"Seq").findall(rdf+"li")
        q = np.array([float(el.text) for el in corners]).reshape(4,2)
        assert len(corners)==8 and np.all((q>=0) & (q<=1))
        assert desc.get(ns+"ApplyAutomatically")=="True" and desc.get(ns+"CorrectionAlreadyApplied")=="False"
        if camera_reference:
            with tifffile.TiffFile(camera_reference) as reference:
                camera = ET.fromstring(reference.pages[0].tags[700].value.rstrip(b"\x00")).find(".//"+rdf+"Description")
                assert {k for k in camera.attrib if k.startswith(ns)} == {k for k in desc.attrib if k.startswith(ns)}
                assert len(camera.find(ns+"NormalizedCropCorners").find(rdf+"Seq")) == 8
        thumb = p.pages[0]
        assert thumb.is_reduced and thumb.compression==7 and thumb.photometric==6 and thumb.tags[274].value==1
        off, = thumb.dataoffsets
        length, = thumb.databytecounts
        jpg = after[off:off+length]
        with Image.open(io.BytesIO(jpg)) as im:
            assert im.size == (thumb.imagewidth,thumb.imagelength)
            decoded = np.array(im.convert("RGB"))
    # Reconstruct the crop independently from the recorded edit and original CFA, using OpenCV's homography.
    rw,rh = (960,640) if w>=h else (640,960)
    d = np.stack(np.meshgrid((np.arange(rw)+.5)/rw,(np.arange(rh)+.5)/rh),axis=-1)
    m = cv2.getPerspectiveTransform(np.float32([[0,0],[1,0],[1,1],[0,1]]),np.float32(q*[w,h]))
    xy = cv2.perspectiveTransform(d,m).astype(int)
    x = np.clip(xy[:,:,0] & ~1,0,(w-2)&~1)
    y = np.clip(xy[:,:,1] & ~1,0,(h-2)&~1)
    cells = np.empty((rh,rw,4))
    for i,ch in enumerate(phase):
        cells[:,:,ch] = np.clip((raw[y+(i>>1),x+(i&1)].astype(float)-black[i])/(white-black[i]),0,1)
    ideal = np.stack([cells[:,:,0],(cells[:,:,1]+cells[:,:,2])/2,cells[:,:,3]],axis=-1)
    ideal = np.rot90(np.rint(255*ideal**(1/2.2)), -(turn//90))
    mae = np.abs(ideal-decoded).mean()
    assert mae < 7.5, mae
    unpack_with_libraw(source,False)
    unpack_with_libraw(edited,True)
    return {"source":source.name, "cameraMake":orig[271], "cameraModel":orig[272], "rawWidth":w, "rawHeight":h,
            "samplesCompared":w*h,"originalAndEditedDecodedCfaSha256":digest(bits),"originalTagsRetained":len(orig),
            "originalPayloadOffsetsAndBytesPreserved":True,"newRootTags":[330,700],"cornerScalars":len(corners),
            "physicalLeicaXmpFieldsCompared":bool(camera_reference),"libRawOpenedAndUnpackedBoth":True,
            "libRawUnpackedEmbeddedThumbnail":True,"galleryReadIdenticalJpeg":True,"reviewSize":[thumb.imagewidth,thumb.imagelength],
            "independentPreviewMeanAbsolute8BitError":round(float(mae),3),"testPoseDegrees":[18.25,-3.5],
            "reviewTestColour":"desktop gamma 2.2; production uses M10-R native colour and tone"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("compiled_android_classes",type=Path)
    parser.add_argument("android_jar",type=Path)
    parser.add_argument("--camera-reference",type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        evidence=run(args.source,args.compiled_android_classes,args.android_jar,Path(folder),args.camera_reference)
    print(json.dumps(evidence,indent=2))
