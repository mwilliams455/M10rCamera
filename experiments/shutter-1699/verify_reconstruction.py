"""Compare full photographic RGB16 and sparse exposure metering using two independent host JNI builds."""
import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('previous', type=Path, help='Directory containing the 1.69.8 host libm10ramaze.so')
    parser.add_argument('current', type=Path, help='Directory containing the 1.69.9 host libm10ramaze.so')
    parser.add_argument('fixture', type=Path, help='4096 x 3072 little-endian RAW16')
    parser.add_argument('--benchmark', action='store_true', help='Measure four alternating runs after parity checks')
    args = parser.parse_args()
    photo_cases = []
    with TemporaryDirectory() as classes:
        subprocess.run(['javac', '-d', classes, str(Path(__file__).with_name('ReplayAmaze.java'))], check=True)

        def run(lib, width, height, cfa, workers, method, measure=False):
            command = ['java', '-Xmx460m', '-Djava.library.path='+str(lib.resolve()), '-cp', classes,
                       'com.particlesdevs.photoncamera.m10r.ReplayAmaze', str(args.fixture.resolve()),
                       str(width), str(height), str(cfa), str(workers), method,
                       'bench' if measure else 'verify', '2' if measure else '1']
            return subprocess.check_output(command, text=True).splitlines()[-1].split()

        for w, h in [(208,160), (241,257), (255,511), (383,521), (496,785), (4096,3072)]:
            for cfa in range(4):
                workers = 4 if w == 4096 else cfa+1
                before = run(args.previous, w, h, cfa, workers, 'photo')
                after = run(args.current, w, h, cfa, workers, 'photo')
                sparse = run(args.current, w, h, cfa, workers, 'meter')
                if before[1:] != after[1:] or before[2] != sparse[2]:
                    raise ValueError(f'RGB16 or meter grid difference for {w}x{h}, CFA {cfa}')
                photo_cases.append(dict(width=w, height=h, cfa=cfa, workers=workers,
                                        photographicRgb16Sha256=before[1], meterGridRgb16Sha256=sparse[2]))
        result = {'cases': photo_cases}
        if args.benchmark:
            paths = {'previousPhoto':(args.previous, 'photo'), 'currentPhoto':(args.current, 'photo'),
                     'previousMeter':(args.previous, 'legacyMeter'), 'currentMeter':(args.current, 'meter')}
            elapsed = {name: [] for name in paths}
            for cycle in range(4):
                names = list(paths) if cycle % 2 == 0 else list(reversed(paths))
                for name in names:
                    library, method = paths[name]
                    ms, _, _ = run(library, 4096, 3072, 0, 4, method, measure=True)
                    elapsed[name].append(int(ms))
            result['elapsedMs'] = elapsed
        print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
