import struct
import numpy as np
from pathlib import Path

def read_tiff(path):
    data = path.read_bytes()
    assert data[:2] in (b'II', b'MM'), 'Not a TIFF byte-order marker'
    endian = '<' if data[:2] == b'II' else '>'
    assert struct.unpack_from(endian + 'H', data, 2)[0] == 42
    offset = struct.unpack_from(endian + 'I', data, 4)[0]
    formats = {1: 'B', 2: 'B', 3: 'H', 4: 'I', 5: 'II', 7: 'B',
               9: 'i', 10: 'ii', 11: 'f', 12: 'd'}
    tags = {}
    count = struct.unpack_from(endian + 'H', data, offset)[0]
    for i in range(count):
        entry = offset + 2 + 12*i
        tag, kind, n = struct.unpack_from(endian + 'HHI', data, entry)
        fmt = formats[kind]
        size = struct.calcsize(endian + fmt) * n
        start = entry + 8 if size <= 4 else struct.unpack_from(endian + 'I', data, entry + 8)[0]
        payload = data[start:start+size]
        assert len(payload) == size
        value = list(struct.unpack(endian + fmt*n, payload))
        if kind == 2:
            value = payload.rstrip(b'\0').decode('utf-8', errors='replace')
        elif kind in (5, 10):
            value = [value[k]/value[k+1] for k in range(0, len(value), 2)]
        tags[tag] = value
    assert tags[258] == [16] and tags[259] == [1] and tags[277] == [1]
    assert tags[33421] == [2, 2] and tags[33422] == [0, 1, 1, 2]
    assert len(tags[273]) == len(tags[279])
    w, h = tags[256][0], tags[257][0]
    assert sum(tags[279]) == w*h*2
    payload = b''.join(data[offset:offset+count] for offset,count in zip(tags[273],tags[279]))
    assert len(payload) == w*h*2
    raw = np.frombuffer(payload, dtype=endian+'u2', count=w*h).reshape(h,w)
    return data, tags, raw

