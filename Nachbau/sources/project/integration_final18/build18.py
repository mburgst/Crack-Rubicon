#!/usr/bin/env python3
"""Build Rubicon build 18: build 17 with the TrainerMenuKit start menu.

Only the start program RUBICON changes. Its bytes from $1000 on (low
resident, stage 2, Krill installer) are copied from the build 17 start
program and verified; BASE, DOCS and every game file stay byte-identical.
Outputs in build/: RUBICON.prg, side A/B D64 and the one-disk D81.
"""
from pathlib import Path
import hashlib, json, re, shutil, subprocess, sys

HERE = Path(__file__).resolve().parent
CRACK = HERE.parents[3]
BUILD = HERE / 'build'
KIT = Path(r'C:\C64\Source\TrainerMenuKit')
CC65 = Path(r'C:\C64\Source\Crack_Grand_Prix_Circuit\third_party\cc65\bin')
DALI = Path(r'C:\C64\Tools\dali035-win_x64\dali035.exe')
C1541 = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\c1541.exe')
SIDE_A17 = CRACK / 'Disketten/Rubicon_Build17_Seite_A_35T.d64'
SIDE_B17 = CRACK / 'Disketten/Rubicon_Build17_Seite_B_35T.d64'
INPUT_SHA = {
    'inputs/build17_RUBICON_unpacked.prg': '180d4c901f245f44e9d9a43299a5a53af754789848042e6daf4773153dc600fa',
    'inputs/docs_layout.inc': 'cad9633b541ac8fd50413d6f95ccb5381c77d176a5a79a6fe28b3c2de22183d1',
    'inputs/trainer_config.inc': '1f3b9959cc04a4ef2cd71778df1a471f1e33f3c1747f5409067d59789d942f40',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(argv, cwd=HERE):
    p = subprocess.run([str(a) for a in argv], cwd=cwd, capture_output=True, text=True)
    if p.returncode:
        sys.exit(f'{argv}\n{p.stdout}\n{p.stderr}')
    return p.stdout + p.stderr


def main():
    for name, digest in INPUT_SHA.items():
        assert sha((HERE / name).read_bytes()) == digest, name
    BUILD.mkdir(exist_ok=True)
    run([sys.executable, KIT / 'tools/build_menu.py', HERE / 'rubicon_menu.json', BUILD / 'menu'])
    cfg = BUILD / 'boot.cfg'
    cfg.write_text('MEMORY { RAM: start=$0801, size=$97ff, file=%O; }\n'
                   'SEGMENTS { CODE: load=RAM, type=rw; }\n')
    run([CC65 / 'ca65.exe', 'boot.s', '-o', BUILD / 'boot.o', '-l', BUILD / 'boot.lst'])
    run([CC65 / 'ld65.exe', '-C', cfg, '-o', BUILD / 'boot.bin', '-Ln', BUILD / 'boot.lbl',
         BUILD / 'boot.o'])
    boot = (BUILD / 'boot.bin').read_bytes()
    old = (HERE / 'inputs/build17_RUBICON_unpacked.prg').read_bytes()[2:]
    keep = slice(0x1000 - 0x0801, 0x3f5f - 0x0801)
    assert boot[keep] == old[keep], 'bytes $1000-$3F5E differ from build 17'
    labels = {n: int(a, 16) for a, n in re.findall(r'al ([0-9A-Fa-f]+) \.(\S+)',
                                                   (BUILD / 'boot.lbl').read_text())}
    (BUILD / 'RUBICON_unpacked.prg').write_bytes(b'\x01\x08' + boot)
    log = run([DALI, '--sfx', '0x080d', '--01', '0x37', '--cli', '-o', BUILD / 'RUBICON.prg',
               BUILD / 'RUBICON_unpacked.prg'])
    (BUILD / 'boot_pack.log').write_text(log)
    side_a = BUILD / 'Rubicon_Build18_Seite_A_35T.d64'
    side_b = BUILD / 'Rubicon_Build18_Seite_B_35T.d64'
    shutil.copyfile(SIDE_A17, side_a)
    shutil.copyfile(SIDE_B17, side_b)
    run([C1541, '-attach', side_a, '-delete', 'rubicon', '-write', BUILD / 'RUBICON.prg', 'rubicon'])
    listing = run([C1541, '-attach', side_a, '-list'])
    names = re.findall(r'"([^"]+)"\s+prg', listing)
    assert names[0] == 'rubicon', names
    run([C1541, '-attach', side_a, '-read', 'rubicon', BUILD / 'RUBICON.readback.prg'])
    assert (BUILD / 'RUBICON.readback.prg').read_bytes() == (BUILD / 'RUBICON.prg').read_bytes()
    d81 = BUILD / 'Rubicon_Build18_1581.d81'
    run([sys.executable, HERE.parent / 'directory_build/build_d81.py', '--side-a', side_a,
         '--side-b', side_b, '--out', d81])
    result = {
        'build': 18, 'change': 'TrainerMenuKit start menu replaces the CHROUT redraw menu',
        'menu': json.loads((BUILD / 'menu/report.json').read_text()) | {'labels': None},
        'boot_unpacked_bytes': len(boot), 'bytes_1000_3f5e_equal_build17': True,
        'labels': {k: f'${v:04x}' for k, v in labels.items()},
        'files': {p.name: sha(p.read_bytes()) for p in
                  (BUILD / 'RUBICON.prg', side_a, side_b, d81)},
        'directory_a': names,
    }
    (BUILD / 'build_result.json').write_text(json.dumps(result, indent=1))
    print(json.dumps(result['files'], indent=1))


if __name__ == '__main__':
    main()
