#!/usr/bin/env python3
"""Build Rubicon build 19: build 18 plus in-game switches F5/F7 and a start level.

Changed files: RUBICON (menu), 05-1 (hotkey code after the original data) and
06-1 (one displaced LDA $cfe9 in the level screen). Every other file on both
disks is copied byte for byte from build 17.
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
DALI_GAME = Path(r'C:\C64\Source\Crack_Katakis\build\krill-dali-tool\dali-krill-r194.exe')   # reproduces the build 17 files exactly
RAW = CRACK / 'Nachbau/inputs/raw_segments'
PROJECT17 = HERE.parent / 'integration_final17'
SIDE_A17 = CRACK / 'Disketten/Rubicon_Build17_Seite_A_35T.d64'
SIDE_B17 = CRACK / 'Disketten/Rubicon_Build17_Seite_B_35T.d64'
INPUT_SHA = {
    'inputs/build17_RUBICON_unpacked.prg': '180d4c901f245f44e9d9a43299a5a53af754789848042e6daf4773153dc600fa',
    'inputs/docs_layout.inc': 'cad9633b541ac8fd50413d6f95ccb5381c77d176a5a79a6fe28b3c2de22183d1',
    'inputs/trainer_config.inc': 'c2d088cfd0c9009242055910b49856fb322a0a15578cae561acc3199c29323ec',
}


HOTKEYS17 = CRACK / 'Nachweise/workspace/rubicon_project/integration_final17/build/hotkeys.lbl'
PATCHES17 = HOTKEYS17.with_name('patch_manifest.json')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(argv, cwd=HERE):
    p = subprocess.run([str(a) for a in argv], cwd=cwd, capture_output=True, text=True)
    if p.returncode:
        sys.exit(f'{argv}\n{p.stdout}\n{p.stderr}')
    return p.stdout + p.stderr


def game_files():
    """Return {disk name: packed bytes} for 05-1 and 06-1, checked against build 17."""
    objects = []
    for name in ('hotkeys_core', 'invulnerability', 'ingame_switches'):
        run([CC65 / 'ca65.exe', HERE / (name + '.s'), '-o', BUILD / (name + '.o'), '-l', BUILD / (name + '.lst')])
        objects.append(BUILD / (name + '.o'))
    cfg = BUILD / 'hotkeys.cfg'
    cfg.write_text('MEMORY { RAM: start=$12fb, size=$0273, file=%O; }\nSEGMENTS { HOTKEYS: load=RAM, type=rw; }\n')
    run([CC65 / 'ld65.exe', '-C', cfg, '-o', BUILD / 'hotkeys.bin', '-Ln', BUILD / 'hotkeys.lbl', *objects])
    code = (BUILD / 'hotkeys.bin').read_bytes()
    lab = {n: int(a, 16) for a, n in re.findall(r'al ([0-9A-Fa-f]+) \.(\S+)', (BUILD / 'hotkeys.lbl').read_text())}
    assert lab['switches_end'] == 0x12fb + len(code) <= 0x156e and code[:5] == bytes(5)
    old_lab = json.loads((PROJECT17 / 'invulnerability/patch_sites.json').read_text())
    # Build 17 reached the scan and the hazard guards at fixed addresses. Those
    # call sites live in other files, so a table of JMPs is not needed only if
    # nothing moved; otherwise the affected files are rebuilt as well.
    def read17(name):
        out = BUILD / ('build17_' + name + '.lz')
        run([C1541, '-attach', SIDE_B17 if name[0] != '0' or name[1] in '345678' else SIDE_A17, '-read', name.lower(), out])
        return out.read_bytes()
    def pack(name, start, raw):
        prg = BUILD / (name + '.prg')
        prg.write_bytes(start.to_bytes(2, 'little') + raw)
        run([DALI_GAME, '-o', BUILD / (name + '.lz'), prg])
        return (BUILD / (name + '.lz')).read_bytes()
    def patch(raw, start, address, before, after):
        before, after, at = bytes.fromhex(before), bytes(after), address - start
        assert len(before) == len(after) and raw[at:at + len(before)] == before, hex(address)
        raw[at:at + len(after)] = after
    word = lambda n: lab[n].to_bytes(2, 'little')
    old17 = {n: int(a, 16) for a, n in re.findall(r'al ([0-9A-Fa-f]+) \.(\S+)', HOTKEYS17.read_text())}
    out, records = {}, []
    # name, file, load address, fixed build 17 patches, address-dependent patches
    p17 = json.loads(PATCHES17.read_text())
    sites = {s['pc']: s for s in old_lab['sites']}
    jobs = {'05-1': 's2_05_segment_01_1000_12fb', '06-1': 's2_06_segment_01_1800_1b3e',
            '02-3': 's1_02_segment_03_0506_1000', 'D2-0': 's2_16_segment_00_16f7_3000',
            'E2-0': 's2_18_segment_00_1823_3000'}
    for name, stem in jobs.items():
        start = int(stem.split('_')[-2], 16)
        raw = bytearray((RAW / (stem + '.bin')).read_bytes())
        new = bytearray(raw)
        for rec in p17:
            if rec['segment'] != stem + '.bin':
                continue
            address = rec['address']
            patch(raw, start, address, rec['before'], bytes.fromhex(rec['after']))
            after = bytes.fromhex(rec['after'])
            if address == 0x0ad3:
                after = b'\x20' + word('hotkeys_scan')
            elif address in sites:
                after = b'\x4c' + word(sites[address]['target']) + after[3:]
            patch(new, start, address, rec['before'], after)
        if name == '05-1':
            raw += HOTKEYS17.with_suffix('.bin').read_bytes()
            new += code
        if name == '06-1':
            patch(new, start, 0x18af, 'ade9cf', b'\x20' + word('start_level_hook'))
        assert pack(name + '_17', start, bytes(raw)) == read17(name), name + ': build 17 file not reproduced'
        if new == raw:
            continue
        out[name] = pack(name, start, bytes(new))
        records.append(dict(file=name, start=f'${start:04x}', bytes=len(new), sha256=sha(bytes(new))))
    return out, records, lab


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
    side_a = BUILD / 'Rubicon_Build19_Seite_A_35T.d64'
    side_b = BUILD / 'Rubicon_Build19_Seite_B_35T.d64'
    shutil.copyfile(SIDE_A17, side_a)
    shutil.copyfile(SIDE_B17, side_b)
    run([C1541, '-attach', side_a, '-delete', 'rubicon', '-write', BUILD / 'RUBICON.prg', 'rubicon'])
    files, records, lab = game_files()
    for name, data in files.items():
        side = side_a if name == '02-3' else side_b
        lz = BUILD / (name + '.lz')
        run([C1541, '-attach', side, '-delete', name.lower(), '-write', lz, name.lower()])
        run([C1541, '-attach', side, '-read', name.lower(), BUILD / 'readback.lz'])
        assert (BUILD / 'readback.lz').read_bytes() == data
    listing = run([C1541, '-attach', side_a, '-list'])
    names = re.findall(r'"([^"]+)"\s+prg', listing)
    assert names[0] == 'rubicon', names
    run([C1541, '-attach', side_a, '-read', 'rubicon', BUILD / 'RUBICON.readback.prg'])
    assert (BUILD / 'RUBICON.readback.prg').read_bytes() == (BUILD / 'RUBICON.prg').read_bytes()
    d81 = BUILD / 'Rubicon_Build19_1581.d81'
    run([sys.executable, HERE.parent / 'directory_build/build_d81.py', '--side-a', side_a,
         '--side-b', side_b, '--out', d81])
    result = {
        'build': 19, 'change': 'in-game switches for lives and energy, start level 1-5', 'changed_files': records, 'hotkey_labels': {k: f'${v:04x}' for k, v in lab.items()},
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
