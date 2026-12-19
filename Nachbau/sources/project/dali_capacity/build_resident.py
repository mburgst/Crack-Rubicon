#!/usr/bin/env python3
"""Build generic Krill v194 size variants in this task's isolated source copy."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = HERE / 'krill_build/loader'
BASE = ROOT / 'krill_vendor/patched-v194/loader/samples/minexample/loaderconfig.inc'

VARIANTS = {
    'compact': {'PREFER_SPEED_OVER_SIZE': 0, 'LOAD_UNDER_D000_DFFF': 1,
                'LOAD_RAW_API': 1, 'CLOSE_FILE_API': 1},
    'speed': {'PREFER_SPEED_OVER_SIZE': 1, 'LOAD_UNDER_D000_DFFF': 1,
              'LOAD_RAW_API': 1, 'CLOSE_FILE_API': 1},
    'compact_noio': {'PREFER_SPEED_OVER_SIZE': 0, 'LOAD_UNDER_D000_DFFF': 0,
                     'LOAD_RAW_API': 1, 'CLOSE_FILE_API': 1},
    'compact_noio_compdonly': {'PREFER_SPEED_OVER_SIZE': 0, 'LOAD_UNDER_D000_DFFF': 0,
                              'LOAD_RAW_API': 0, 'CLOSE_FILE_API': 0},
}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('variants', nargs='*', choices=list(VARIANTS))
    args = ap.parse_args()
    chosen = args.variants or list(VARIANTS)
    env = os.environ.copy()
    env['PATH'] = str(ROOT / 'tools/cc65/usr/bin') + os.pathsep + env['PATH']
    env['CC65_HOME'] = str(ROOT / 'tools/cc65/usr/share/cc65')
    report_path = HERE / 'resident-build-results.json'
    reports = json.loads(report_path.read_text()) if report_path.exists() else []
    for variant in chosen:
        settings = {'LOAD_COMPD_API': 1, 'LOAD_VIA_KERNAL_FALLBACK': 0,
                    **VARIANTS[variant]}
        text = re.sub(r'^(DECOMPRESSOR\s*=\s*)[^;\n]+',
                      r'\g<1>DECOMPRESSORS::ZX0', BASE.read_text(), flags=re.M)
        for name, value in settings.items():
            text, count = re.subn(r'^(\.define\s+' + name + r'\s+)\d+',
                                 rf'\g<1>{value}', text, flags=re.M)
            if count != 1:
                raise ValueError(f'Expected one definition for {name}')
        config_dir = SRC / 'samples' / ('capacity_' + variant)
        config_dir.mkdir(exist_ok=True)
        (config_dir / 'loaderconfig.inc').write_text(text)
        argv = ['make', 'prg', f'EXTCONFIGPATH=../samples/capacity_{variant}',
                'PLATFORM=c64', 'INSTALL=2400', 'RESIDENT=0123', 'ZP=70']
        # Build products are shared by the upstream Makefile. Remove only this
        # task's own product directory, then rebuild each configuration.
        shutil.rmtree(SRC / 'build', ignore_errors=True)
        p = subprocess.run(argv, cwd=SRC, env=env, capture_output=True, text=True)
        out = HERE / 'resident_builds' / variant
        out.mkdir(parents=True, exist_ok=True)
        (out / 'build.log').write_text(p.stdout + p.stderr)
        (out / 'loaderconfig.inc').write_text(text)
        p.check_returncode()
        for file in (SRC / 'build').iterdir():
            if file.is_file() and (file.suffix in ('.prg', '.inc', '.cfg')):
                shutil.copy2(file, out / file.name)
        resident = (out / 'loader-c64.prg').read_bytes()
        installer = (out / 'install-c64.prg').read_bytes()
        symbols = dict(re.findall(r'^(\w+)\s*=\s*\$([a-fA-F0-9]+)',
                                 (out / 'loadersymbols-c64.inc').read_text(), re.M))
        start = int.from_bytes(resident[:2], 'little')
        n = len(resident) - 2
        report = dict(configuration=variant, settings=settings,
                      prefer_speed=settings['PREFER_SPEED_OVER_SIZE'],
                      argv=argv, returncode=p.returncode,
                      resident_start=start, resident_bytes=n,
                      resident_file_bytes=len(resident),
                      resident_end_inclusive=start + n - 1,
                      available_bytes=0x506 - 0x123,
                      fits_0123_to_0505=start == 0x123 and n <= 0x506 - 0x123,
                      installer_bytes=len(installer) - 2,
                      installer_file_bytes=len(installer),
                      installer_sha256=hashlib.sha256(installer).hexdigest(),
                      resident_sha256=hashlib.sha256(resident).hexdigest(), symbols=symbols)
        reports = [r for r in reports if r['configuration'] != variant] + [report]
        report_path.write_text(json.dumps(reports, indent=2) + '\n')
        print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    main()
