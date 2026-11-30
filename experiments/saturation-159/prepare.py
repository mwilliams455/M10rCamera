"""Reconstruct the 1.59 test source on top of the verified 1.58 application."""
import argparse
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
previous = here.parent / 'live-view-158/prepare.py'
spec = importlib.util.spec_from_file_location('live_view_158', previous)
baseline = importlib.util.module_from_spec(spec)
spec.loader.exec_module(baseline)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('upstream',type=Path,help='Pinned PhotonCamera checkout')
    parser.add_argument('output',type=Path,help='New destination')
    parser.add_argument('--native-apk',type=Path,help='APK with the verified 1.53–1.58 native payload')
    parser.add_argument('--ndk',type=Path,help='Android NDK r27c (Linux x86_64)')
    args = parser.parse_args()
    if bool(args.native_apk) != bool(args.ndk):
        parser.error('Pass --native-apk and --ndk together to prepare an installable build')
    output=args.output.absolute()
    if output.exists(): parser.error('Destination already exists')
    output.parent.mkdir(parents=True,exist_ok=True)
    manifest=json.loads((here/'verification.json').read_text())['source']
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        stage=Path(temp)/'PhotonCamera'
        cmd=[sys.executable,str(previous),str(args.upstream.resolve()),str(stage)]
        if args.native_apk: cmd+=['--native-apk',str(args.native_apk.resolve())]
        subprocess.run(cmd,check=True)
        subprocess.run(['git','init','-q',str(stage)],check=True)
        subprocess.run(['git','apply','--whitespace=nowarn',str(here/'saturation.patch')],cwd=stage,check=True)
        shutil.rmtree(stage/'.git')
        baseline.verify(baseline.source_digests(stage),manifest['count'],manifest['sha256'],'1.59 source')
        if args.ndk:
            subprocess.run(['bash',str(here/'build_native.sh'),str(stage),str(args.ndk.resolve())],check=True)
        stage.rename(output)

if __name__=='__main__':
    main()
