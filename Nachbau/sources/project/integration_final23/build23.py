#!/usr/bin/env python3
"""Build Rubicon build 23: PAL and NTSC.

Changed files against build 17: DOCS, RUBICON (menu), 05-1 (hotkey code after the original data) and
06-1 (one displaced LDA $cfe9 in the level screen). Every other file on both
disks is copied byte for byte from build 17.
Outputs in build/: RUBICON.prg, side A/B D64 and the one-disk D81.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib, json, re, shutil, subprocess, sys
import build_krill
from kickass import assemble
from paths import C1541, DALI, DALI_KRILL as DALI_GAME, KIT

HERE = Path(__file__).resolve().parent
CRACK = HERE.parents[3]
BUILD = HERE / 'build'
RAW = CRACK / 'Nachbau/inputs/raw_segments'
PROJECT17 = HERE.parent / 'integration_final17'
SIDE_A17 = CRACK / 'Disketten/Rubicon_Build17_Seite_A_35T.d64'
SIDE_B17 = CRACK / 'Disketten/Rubicon_Build17_Seite_B_35T.d64'
HOTKEYS17 = HERE / 'inputs/build17/hotkeys.lbl'
PATCHES17 = HOTKEYS17.with_name('patch_manifest.json')


# NTSC: a $d012 = 0 wait outside the interrupt never ends there, because the $f1
# interrupt covers lines 256-262 and 0. Bit 7 of $6c (high byte of the next interrupt
# address) is set exactly while that interrupt is done and the $60 one is due.
WAIT = ('ad12d0d0fb', '246c10fcea')                 # bit $6c / bpl *-2 / nop
NTSC = {
    'A2-0': [(0x15c8, *WAIT)], 'B2-0': [(0x1740, *WAIT)], 'C2-0': [(0x23df, *WAIT)], 'D2-0': [(0x26d0, *WAIT)],
    # the same, then lda #$80 / sta $4c / asl / sta $10
    'E2-0': [(0x2e70, 'ad12d0d0fb8510a980854c', '246c10fca980854c0a8510')],
    '02-3': [(0x08f4, 'ac12d0d0fb', 'a000eaeaea')],  # respawn check: only Y = 0 is used
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(argv, cwd=HERE):
    p = subprocess.run([str(a) for a in argv], cwd=cwd, capture_output=True, text=True)
    if p.returncode:
        sys.exit(f'{argv}\n{p.stdout}\n{p.stderr}')
    return p.stdout + p.stderr


def game_files():
    """Return {disk name: packed bytes} for 05-1 and 06-1, checked against build 17."""
    code, lab = assemble(HERE / 'hotkeys.asm', BUILD / 'hotkeys.bin')
    assert lab['frame_guard_end'] == 0x12fb + len(code) <= 0x156e and code[:5] == bytes(5)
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
            '02-3': 's1_02_segment_03_0506_1000', 'A2-0': 's2_10_segment_00_156e_3000',
            'B2-0': 's2_12_segment_00_1642_3000', 'C2-0': 's2_14_segment_00_15ed_3000', 'D2-0': 's2_16_segment_00_16f7_3000',
            '03-4': 's2_03_segment_04_1000_1ad3', 'E2-0': 's2_18_segment_00_1823_3000', 'E2-1': 's2_18_segment_01_e000_ec73', '08-1': 's2_08_segment_01_4000_be68'}
    fill, fill_lab = assemble(HERE / 'level5_fill.asm', BUILD / 'level5_fill.bin')
    platform, platform_lab = assemble(HERE / 'level4_platform.asm', BUILD / 'level4_platform.bin')
    title, title_lab = assemble(HERE / 'highscore_title.asm', BUILD / 'highscore_title.bin')
    (BUILD / 'hotkeys_layout.asm').write_text(f".label LEVEL_PENDING = ${lab['level_pending']:04x}\n.label KEY_MASK = ${lab['key_mask']:04x}\n")
    screen, screen_lab = assemble(HERE / 'level_screen.asm', BUILD / 'level_screen.bin')
    ending, ending_lab = assemble(HERE / 'ending_music.asm', BUILD / 'ending_music.bin')
    lab['start_level_hook'] = screen_lab['start_level_hook']
    def job(item):
        name, stem = item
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
        for address, before, after in NTSC.get(name, ()):
            patch(new, start, address, before, bytes.fromhex(after))
        if name == '02-3':
            patch(new, start, 0x0b10, 'a9604c9507', b'\x4c' + word('frame_guard') + b'\x06\xea')    # $0b13: MUSIC_COUNT
            patch(new, start, 0x07ee, '2003af', b'\x20' + word('game_music'))
            patch(new, start, 0x0afd, 'ad00dc2910', b'\x20' + word('resume_check') + b'\xea\xea')
        if name == 'E2-1':                         # ldy # stays (its operand is the width), then jmp fill_start
            patch(new, start, 0xe7d2, 'a9ff99', b'\x4c' + fill_lab['fill_start'].to_bytes(2, 'little'))
        if name == '03-4':
            patch(new, start, 0x103b, 'a9f98505', b'\x4c' + title_lab['highscore_start'].to_bytes(2, 'little') + b'\xea')
            patch(new, start, 0x1a71, '4c1d11', b'\x4c' + title_lab['highscore_save'].to_bytes(2, 'little'))
            for address in (0x1477, 0x16aa, 0x1870):
                patch(new, start, address, '20d0e1', b'\x20' + title_lab['title_music'].to_bytes(2, 'little'))
            patch(new, start, 0x19c7, '2010ef', b'\x20' + title_lab['name_music'].to_bytes(2, 'little'))
            new += title
        if name == '08-1':
            patch(new, start, 0x6059, '2000e0', b'\x20' + ending_lab['ending_music'].to_bytes(2, 'little'))
            new += ending
        first = start
        if name == 'E2-0':
            first, new = fill_lab['fill_start'], fill + new
        if name == 'D2-0':
            patch(new, start, 0x1f70, 'a5fdc9ecb020c9a8901c', b'\x20' + platform_lab['platform_gone'].to_bytes(2, 'little') + bytes.fromhex('b021eaeaeaeaea'))
            first, new = platform_lab['platform_gone'], platform + new
        if name == '06-1':
            patch(new, start, 0x18af, 'ade9cf', b'\x20' + word('start_level_hook'))
            patch(new, start, 0x1a57, '2000e0', b'\x20' + screen_lab['level_music'].to_bytes(2, 'little'))
            new += screen
        assert pack(name + '_17', start, bytes(raw)) == read17(name), name + ': build 17 file not reproduced'
        return name, pack(name, first, bytes(new)), dict(file=name, start=f'${first:04x}', bytes=len(new), sha256=sha(bytes(new)))
    with ThreadPoolExecutor(4) as pool:
        for name, data, record in pool.map(job, jobs.items()):
            out[name] = data; records.append(record)
    return out, records, lab


def build_docs():
    """DOCS.prg: a small start program that copies the viewer to $4000. The menu loads the same file to $6000."""
    entry, menu_load, folder = 0x4000, 0x6000, BUILD / 'docs'
    folder.mkdir(exist_ok=True)
    viewer, _ = assemble(HERE / 'docs/docs_viewer.asm', folder / 'docs_viewer.bin')
    (folder / 'docs_size.asm').write_text(f'.label DOCS_ENTRY = ${entry:04x}\n.label DOCS_PAYLOAD_SIZE = ${len(viewer):04x}\n')
    body, lab = assemble(HERE / 'docs/docs_bootstrap.asm', folder / 'docs_bootstrap.bin', [folder])
    offset = lab['docs_payload'] - 0x0801
    assert body[offset:] == viewer and 0x0801 + len(body) < entry and entry + len(viewer) <= menu_load
    (folder / 'docs_layout.asm').write_text(''.join(f'.label {k} = ${v:04x}\n' for k, v in {
        'DOCS_ENTRY': entry, 'DOCS_PAYLOAD_SIZE': len(viewer), 'DOCS_VIEWER_END': entry + len(viewer),
        'DOCS_MENU_LOAD_ADDRESS': menu_load, 'DOCS_MENU_PAYLOAD_SOURCE': menu_load + offset,
        'DOCS_MENU_LOAD_END': menu_load + len(body)}.items()))
    (BUILD / 'DOCS.prg').write_bytes(b'\x01\x08' + body)


def main():
    BUILD.mkdir(exist_ok=True)
    with ThreadPoolExecutor(6) as pool:             # independent parts
        game = pool.submit(game_files)
        parts = [pool.submit(run, [sys.executable, KIT / 'tools/build_menu.py', HERE / 'rubicon_menu.json', BUILD / 'menu']),
                 pool.submit(build_docs), pool.submit(build_krill.main, BUILD / 'krill'),
                 pool.submit(assemble, HERE / 'stage2.asm', BUILD / 'stage2.bin')]
        _, low = assemble(HERE / 'adapter.asm', BUILD / 'adapter.bin')
        for part in parts: part.result()
        files, records, lab = game.result()
    (BUILD / 'adapter_layout.asm').write_text(f".label ADAPTER = ${low['adapter']:04x}\n.label ADAPTER_START = ${low['adapter']:04x}\n")
    saver, _ = assemble(HERE / 'highscore_saver.asm', BUILD / 'highscore_saver.bin')
    (BUILD / 'HS.prg').write_bytes(b'\x00\x80' + saver)
    run([DALI_GAME, '-o', BUILD / 'HS.lz', BUILD / 'HS.prg'])
    ram = (HERE.parents[2] / 'inputs/entry_reference/entry_ram.bin').read_bytes()
    (BUILD / 'HI.lz').write_bytes(b'\x35\x50\x50\x00\x08\xa2\x29' + ram[0x3ba:0x504] + b'\x00\x1a')
    boot, labels = assemble(HERE / 'boot.asm', BUILD / 'boot.bin')
    (BUILD / 'RUBICON_unpacked.prg').write_bytes(b'\x01\x08' + boot)
    log = run([DALI, '--sfx', '0x080d', '--01', '0x37', '--cli', '-o', BUILD / 'RUBICON.prg',
               BUILD / 'RUBICON_unpacked.prg'])
    (BUILD / 'boot_pack.log').write_text(log)
    side_a = BUILD / 'Rubicon_Build23_Seite_A_35T.d64'
    side_b = BUILD / 'Rubicon_Build23_Seite_B_35T.d64'
    shutil.copyfile(SIDE_A17, side_a)
    shutil.copyfile(SIDE_B17, side_b)
    run([C1541, '-attach', side_a, '-delete', 'rubicon', '-write', BUILD / 'RUBICON.prg', 'rubicon',
         '-delete', 'docs', '-write', BUILD / 'DOCS.prg', 'docs'])
    for name, data in files.items():
        side = side_a if name == '02-3' else side_b
        lz = BUILD / (name + '.lz')
        run([C1541, '-attach', side, '-delete', name.lower(), '-write', lz, name.lower()])
        run([C1541, '-attach', side, '-read', name.lower(), BUILD / 'readback.lz'])
        assert (BUILD / 'readback.lz').read_bytes() == data
    for name in ('HI', 'HS'):
        run([C1541, '-attach', side_b, '-write', BUILD / (name + '.lz'), name.lower()])
    listing = run([C1541, '-attach', side_a, '-list'])
    names = re.findall(r'"([^"]+)"\s+prg', listing)
    assert names[0] == 'rubicon', names
    run([C1541, '-attach', side_a, '-read', 'rubicon', BUILD / 'RUBICON.readback.prg'])
    assert (BUILD / 'RUBICON.readback.prg').read_bytes() == (BUILD / 'RUBICON.prg').read_bytes()
    d81 = BUILD / 'Rubicon_Build23_1581.d81'
    d81.unlink(missing_ok=True)
    run([sys.executable, HERE.parent / 'directory_build/build_d81.py', '--side-a', side_a,
         '--side-b', side_b, '--out', d81])
    result = {
        'build': 23, 'change': 'original music speed on NTSC, menu keys T, R and F1', 'changed_files': records, 'hotkey_labels': {k: f'${v:04x}' for k, v in lab.items()},
        'menu': json.loads((BUILD / 'menu/report.json').read_text()) | {'labels': None},
        'boot_unpacked_bytes': len(boot), 
        'labels': {k: f'${v:04x}' for k, v in labels.items()},
        'files': {p.name: sha(p.read_bytes()) for p in
                  (BUILD / 'RUBICON.prg', BUILD / 'DOCS.prg', side_a, side_b, d81)},
        'directory_a': names,
    }
    (BUILD / 'build_result.json').write_text(json.dumps(result, indent=1))
    print(json.dumps(result['files'], indent=1))


if __name__ == '__main__':
    main()
