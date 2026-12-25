#!/usr/bin/env python3
"""Hidden-VICE check: name entry with a write-protected disk. test_protected.py pal|ntsc

RESET HIGH SCORES starts the same save; the disk image is attached read-only. The save must
report an error, the title must appear and the game must start.
"""
import sys, stat
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent / 'tools'))
from session import *
SAVED = {n: int(a, 16) for n, a in __import__('re').findall(r'(\w+)=\$(\w+)', (BUILD / 'highscore_saver.sym').read_text())}['save_result']


def main(machine, kind='d81'):
    folder = WORK / f'protected-{machine}-{kind}'
    for old in folder.glob('*.d?1') if folder.exists() else (): old.chmod(stat.S_IWRITE)
    for old in folder.glob('*.d64') if folder.exists() else (): old.chmod(stat.S_IWRITE)
    g = vice(folder.name, machine); disk = g.disk; port = 6720 + (machine == 'ntsc')
    if kind == 'd64':
        g.disk = folder / 'a.d64'; disk = folder / 'b.d64'
        for side, target in (('A', g.disk), ('B', disk)): shutil.copyfile(BUILD / f'Rubicon_Build23_Seite_{side}_35T.d64', target)
        g.v = HiddenViceBinary(VICE, folder / 'vice.log', machine=machine, warp=True, extra_cli=['-remotemonitor',
            '-remotemonitoraddress', f'ip4://127.0.0.1:{port}', '-drive8type', '1541', '-drive8truedrive', '+autostart-handle-tde', '-8', str(g.disk)])
    before = disk.read_bytes(); disk.chmod(stat.S_IREAD)
    with g.v as v:
        to_game(g, 1, keys=['R']); g.s.device(37); start = v.checkpoint(0x1ad3, stop=False)
        for n in range(120):
            v.joystick(1, 255 ^ 16*(n & 1)); g.run(200000)
            if kind == 'd64' and n == 80: v.request(0xaa); t.swap(disk, port); v.registers(); v.events.clear()
            if v.checkpoint_info(start)['hits']: break
        v.joystick(1, 255); v.resume_until(SAVED, timeout=60); r = v.registers()
        g.check('save reports an error', r['FL'] & 1, f"status ${r['A']:02x}")
        g.run(200000); g.check('yellow border', v.memory(0xd020, 0xd020, 'io')[0] & 15 == 7); g.run(800000); g.check('yellow border still there while loading', v.memory(0xd020, 0xd020, 'io')[0] & 15 == 7)
        for _ in range(6): g.run(500000); r = v.registers(); print('%04x sp %02x' % (r['PC'], r['SP']), v.memory(0x70, 0x7f).hex(' '), v.memory(0xd020, 0xd020, 'io').hex())
        v.screenshot(g.folder / 'after.png')
        if '--drive' in sys.argv:
            import struct
            for _ in range(6):
                g.run(30000); q = v.request(0x31, b'\1'); q = q[-1] if isinstance(q, tuple) else q
                n = struct.unpack_from('<H', q)[0]; print('drive', [hex(struct.unpack_from('<H', q, 2 + 4*i + 2)[0]) for i in range(n)])
            m = v.request(1, struct.pack('<BHHBH', 0, 0, 0x1fff, 1, 0)); (g.folder / 'drive.ram').write_bytes(m[-0x2000:])
            print('zp', m[-0x2000:-0x1f00].hex(' ')); print('4000', v.request(1, struct.pack('<BHHBH', 0, 0x4000, 0x400f, 1, 0))[-16:].hex(' '))
        assert g.fire_until(LEVEL_SCREEN, 60) and g.fire_until(PLAY, 80), 'no play'
        g.check('game starts', g.byte(0xcfe9) == 0)
    g.check('disk unchanged', disk.read_bytes() == before); disk.chmod(stat.S_IWRITE)
    ok = all(c['passed'] for c in g.checks); print('RESULT protected', machine, 'PASS' if ok else 'FAIL'); return ok


if __name__ == '__main__': sys.exit(not main(*[a for a in sys.argv[1:] if a[0] != '-']))
