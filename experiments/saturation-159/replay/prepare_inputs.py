"""Write a deterministic grid from each reference and expected output from the published 1.58 study."""
import argparse
import ctypes
import hashlib
import json
from pathlib import Path
import struct
import sys

import numpy as np

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--study-tools', type=Path, required=True)
parser.add_argument('--study-kernel', type=Path, required=True, help='kernels.so compiled by the original 1.58 study')
parser.add_argument('--baseline-app', type=Path, required=True, help='1.58 app module')
parser.add_argument('--assets', type=Path, required=True)
parser.add_argument('--fixtures', type=Path, action='append', required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
sys.path.insert(0, str(args.study_tools.resolve()))
from capture_colorspec import reconstruct

def binary_array(stream, values, dtype):
    stream.write(np.asarray(values, dtype=dtype).tobytes())

def load(path):
    return json.loads(path.read_text())

config = load(args.baseline_app/'src/test/resources/m10r_rendered_color1a.json')
a, d = [np.rint(4096*np.asarray(config[k])).reshape(3,3)/4096 for k in ('profileA','profileD65')]
locus = np.asarray(config['locus'])
dest = np.asarray(config['expectedCC1']['decoded'])
tone = np.fromfile(args.assets/'tone_medium_q15.u32le','<u4').astype(np.int32)
dg = np.fromfile(args.assets/'dg_expanded_u16le.bin','<u2').astype(np.int32)
inputs = {}
for folder in args.fixtures:
    for entry in load(folder/'manifest.json'):
        source = folder / Path(entry['file']).name
        if source.stem in inputs: raise ValueError('Duplicate reference '+source.stem)
        inputs[source.stem] = (source, entry['sha256'])

kernels=ctypes.CDLL(str(args.study_kernel.resolve()))
signature=[ctypes.c_void_p, ctypes.c_int, ctypes.c_double] + [ctypes.c_void_p]*7
kernels.baseline.argtypes=signature
kernels.candidate.argtypes=signature + [ctypes.c_int,ctypes.c_int]
kernels.baseline.restype=kernels.candidate.restype=None

def archived_render(sample,gains,working,dest,tone,dg,word):
    source=np.eye(3,dtype=np.float64)
    packed=np.empty(sample.shape[:2],dtype=np.int32)
    arrays=[np.ascontiguousarray(v) for v in (source,gains.astype(np.int32),working,dest,tone,dg,packed)]
    values=[sample.ctypes.data,packed.size,1.0]+[v.ctypes.data for v in arrays]
    if word==8192:
        kernels.baseline(*values)
    else:
        kernels.candidate(*values,2,word)
    return packed

with args.output.open('wb') as output:
    output.write(struct.pack('>i',len(inputs)))
    binary_array(output,tone,'>i4')
    binary_array(output,dg,'>i4')
    for name, (source, expected_sha) in sorted(inputs.items()):
        if hashlib.sha256(source.read_bytes()).hexdigest()!=expected_sha:
            raise ValueError('Input checksum mismatch for '+name)
        with np.load(source,allow_pickle=False) as fixture:
            sensor = fixture['sample']; gains = fixture['gains']
        # One 64 by 64 grid per exposure. Both axes include the image edges.
        y=np.linspace(0,sensor.shape[0]-1,64,dtype=np.intp)
        x=np.linspace(0,sensor.shape[1]-1,64,dtype=np.intp)
        sample=np.ascontiguousarray(sensor[np.ix_(y,x)])
        cc=reconstruct(gains,a,d,locus,2850,6807)
        if not cc['converged'] or cc['clipped_coefficients']: raise ValueError(name)
        working=np.asarray(cc['effective_for_current_input'])
        run=(sample,gains,working,dest,tone,dg)
        encoded=name.encode('ascii')
        output.write(struct.pack('>H',len(encoded))+encoded)
        binary_array(output,gains,'>i4')
        binary_array(output,working,'>f8')
        binary_array(output,dest,'>f8')
        binary_array(output,sample,'>u2')
        for word in (6964,8192,9830):
            pixels=archived_render(*run,word)
            binary_array(output,pixels,'>i4')
