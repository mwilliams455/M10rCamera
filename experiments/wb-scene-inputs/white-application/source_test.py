"""Replay archived RAW statistics with external source-profile matrices. The DCP stays local."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import numpy as np


def read_dcp(path):
    bits = path.read_bytes()
    endian = {b"II": "<", b"MM": ">"}[bits[:2]]
    def unpack(fmt, at):
        return struct.unpack_from(endian + fmt, bits, at)
    magic, start = unpack("HI", 2)
    if magic != 0x4352:
        raise ValueError("Expected a camera profile TIFF header")
    tags = {}
    for i in range(unpack("H", start)[0]):
        pos = start + 2 + 12 * i
        tag, form, count = unpack("HHI", pos)
        value = unpack("I", pos+8)[0]
        if tag in (50721, 50722) and form == 10 and count == 9:
            data = np.array(unpack("ii"*9, value)).reshape(9, 2)
            tags[tag] = (data[:,0]/data[:,1]).reshape(3,3)
        if tag in (50778, 50779) and form == 3 and count == 1:
            tags[tag] = unpack("H", pos+8)[0]
        if tag in (50708, 50932) and form == 2:
            tags[tag] = bits[value:value+count].rstrip(b"\x00").decode()
    return tags


def run():
    arg = argparse.ArgumentParser()
    arg.add_argument("dcp", type=Path)
    arg.add_argument("output", type=Path)
    arg.add_argument("captures", type=Path, nargs="+")
    arg.add_argument("--classpath", required=True)
    arg.add_argument("--config", required=True)
    arg.add_argument("--table", required=True)
    arg.add_argument("--registry", required=True, type=Path)
    a = arg.parse_args()
    from grid import grids, read_tiff
    dcp = read_dcp(a.dcp)
    if dcp[50708] != "Xiaomi 15 Ultra Rear Wide Camera":
        raise ValueError("This cross-check expects the Xiaomi 15 Ultra wide profile")
    registry = json.loads(a.registry.read_text())
    reference = {dcp[50778+i]:dcp[50721+i] for i in range(2)}
    inp, endpoints, hashes = [], {}, {}
    for p in a.captures:
        source, grids_by_name = grids(p)
        _, tags, _ = read_tiff(p)
        capture = p.stem[-6:]
        hashes[capture] = hashlib.sha256(p.read_bytes()).hexdigest()
        raw = source['photographicRawResponse2S']
        binding = source['rawBinding4A']
        entry = registry[binding['deliveredStreamIdentitySha256']]
        assert raw['physicalFingerprint'] == entry['physicalFingerprint']
        scale = np.array(entry['sourceScaleRGB'])
        # Test the external profile in its own calibration basis, as specified in the DNG model.
        assert 50931 not in tags and dcp[50932] == "com.adobe"
        cal = source['m10rWhiteBalanceProbe1D']['sourceCalibration']
        profiles = {k:[] for k in ['camera2','build_150','external']}
        if tags.get(50727,[1,1,1]) != [1,1,1]:
            raise ValueError("Unmodelled analog balance")
        for i in [1,2]:
            ill = cal['referenceIlluminant'+str(i)]
            cc = np.array(cal['calibration'+str(i)])
            cm = np.array(cal['color'+str(i)])
            for name,(c,m) in {"camera2":(cc,cm),"build_150":(np.diag(1/scale)@cc,cm),
                               "external":(np.eye(3),reference[ill])}.items():
                profiles[name].append(dict(illuminant=ill,calibration=c.ravel().tolist(),color=m.ravel().tolist()))
                white = {17:[1.0985,1,.35585],21:[.95047,1,1.08883]}[ill]
                neutral = (c@m)@white
                endpoints.setdefault(name,{})[ill] = (neutral/neutral[1]).tolist()
        for label, pieces in profiles.items():
            for sampling in ['headroom','spatial','chromatic','gainmap']:
                grid = raw.copy()
                if sampling != 'headroom':
                    # Input comes from grid.grids in the selector's 15000-code normalized space.
                    # Its two greens are combined. Equal phase black levels make the inverse exact.
                    black = np.array(raw['blackByCfaPhase'])
                    assert raw['cfa']==0 and np.all(black==black[0])
                    ratio = (raw['white']-black[0])/15000
                    count = np.array(raw['sampleCounts'])
                    cells = grids_by_name[sampling][:,[0,1,1,2]]
                    grid['blackSubtractedSumsCellMajor'] = (cells*count[:,None]*ratio).ravel().tolist()
                inp.append(json.dumps(dict(raw=grid, binding=binding, capture=capture, profiles=pieces,
                                           profile=label,sampling=sampling),separators=(',',':')))
    cmd = ['java','-Xmx450m','-cp',a.classpath,'com.particlesdevs.photoncamera.m10r.ProfileCrosscheck',a.config,a.table]
    result = subprocess.run(cmd,input='\n'.join(inp)+'\n',text=True,capture_output=True,check=True)
    rows = [json.loads(t) for t in result.stdout.splitlines()]
    assert len(rows)==len(inp)
    a.output.write_text(json.dumps(dict(dng_sha256=hashes,profile_sha256=hashlib.sha256(a.dcp.read_bytes()).hexdigest(),
                                        neutral_endpoints=endpoints,results=rows),indent=2)+'\n')

if __name__=='__main__':
    run()
