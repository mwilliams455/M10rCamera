"""Isolate the physical white from the profile used by the existing JPEG renderer."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image


def number_list(tag):
    return [r['numerator']/r['denominator'] for r in tag['value']]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dng", type=Path)
    ap.add_argument("profiles", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--native-replay", type=Path, required=True)
    args = ap.parse_args()
    sys.path.insert(0,str(args.native_replay))
    from render import read_tiff, model, lib, N, ptr, normalize
    args.out.mkdir(exist_ok=True)
    sidecar = json.loads(args.dng.with_name(args.dng.stem+'_M10R_CAPTURE1B.json').read_text())
    _, tags, raw = read_tiff(args.dng)
    binding = sidecar['rawBinding4A']
    vendor = number_list(binding['sourceResult']['neutralColorPointExact'])
    chosen = tags[50728]
    assert np.array_equal(chosen,sidecar['m10rPhotoWhiteBalance']['physicalAsShotNeutral'])
    inputs = json.loads(args.profiles.read_text())['results']
    capture = args.dng.stem[-6:]
    def trial(source):
        return next(r for r in inputs if r['capture']==capture and r['profile']==source and r['sampling']=='headroom')
    assert np.array_equal(trial('build_150')['targetGainsRGB'],sidecar['m10rCa9Gains'])
    comparison = trial('external')['phoneUnitGreenNeutral']
    original = dict(tags)
    for tag, key in [(50723,'calibrationTransform1'),(50724,'calibrationTransform2'),
                     (50721,'colorTransform1'),(50722,'colorTransform2'),
                     (50964,'forwardMatrix1'),(50965,'forwardMatrix2')]:
        original[tag] = number_list(binding['calibrationMetadata']['android.sensor.'+key])
    dst, storage = normalize(raw,tags,sidecar)
    height,width = raw.shape
    tone = np.fromfile(N/'tone_high_q15.u32le','<i4')
    dg = np.fromfile(N/'dg_expanded_u16le.bin','<u2').astype('i4')
    assert sidecar['contrast4B']['setting']=='high'
    photo = Image.open(args.dng.with_suffix('.jpg')).convert('RGB')
    # Coordinates in the saved upright portrait, fractions of the full frame.
    regions = {'cheek':(.470,.478,.512,.496),'shirt':(.395,.590,.445,.623),'blue wall':(.020,.040,.130,.095)}
    def measure(im):
        w,h=im.size
        return {k:np.median(np.asarray(im.crop((round(x0*w),round(y0*h),round(x1*w),round(y1*h)))),
                            axis=(0,1)).tolist() for k,(x0,y0,x1,y1) in regions.items()}
    def down(im):
        return np.asarray(im.resize((384,512),Image.Resampling.BOX),dtype=np.int16)[4:-4,4:-4]
    actual=down(photo)
    result={'recorded_jpeg':measure(photo),'regions_xyxy_fraction':regions,'variants':{}}
    for name,neutral,indices in [('vendor',vendor,['original','fitted']),
                                  ('selected',chosen,['original','fitted']),
                                  ('external',comparison,['fitted'])]:
        rgb = np.empty((height,width,3),'u2')
        assert lib.demosaic(ptr(dst),width,height,storage,neutral[0],neutral[2],ptr(rgb))==0
        for profile in indices:
            k,ca,src,work,enc,xyz=model(original if profile=='original' else tags,neutral)
            def colour(rgb,invscale):
                a=np.empty(rgb.shape[:-1],'i4')
                lib.colour(ptr(rgb),a.size,invscale,ptr(src),ptr(ca),ptr(work),ptr(enc),ptr(tone),ptr(dg),ptr(a))
                return a
            def channels(a):
                return np.stack([(a>>16)&255,(a>>8)&255,a&255],axis=-1).astype('u1')
            ramp=np.ascontiguousarray(np.rint(65535*np.array([.02,.10,.18,.30,.45])[:,None]*np.array(neutral)),dtype='u2')
            gray=channels(colour(ramp,1.0))
            rendered=channels(np.rot90(colour(rgb,1/storage),-1))
            rgba=np.empty((*rendered.shape[:2],4),'u1')
            rgba[:,:,:3]=rendered
            rgba[:,:,3]=255
            lib.detail(ptr(rgba),height,width,tags[34855][0])
            im=Image.fromarray(rgba[:,:,:3])
            key=profile+'_'+name
            err=abs(down(im)-actual)
            result['variants'][key]=dict(kelvin=k,gains=ca.tolist(),physical_neutral=neutral,
                neutral_ramp_rgb=gray.tolist(),regions_rgb=measure(im),
                jpeg_mean_absolute_error_rgb=err.mean(axis=(0,1)).tolist())
            # Review files remain local and use only existing Android rendering.
            im.thumbnail((627,836),Image.Resampling.LANCZOS)
            im.save(args.out/(key+'.jpg'),quality=96,subsampling=0)
    (args.out/'render-results.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':
    main()
