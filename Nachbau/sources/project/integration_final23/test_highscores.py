#!/usr/bin/env python3
"""Hidden-VICE check of the high scores: test_highscores.py d81|d64 pal|ntsc

1 play without trainers, game over with 9999 points: name entry, list saved to the disk
2 fresh start from that disk: list is read back; F5 used in play: no name entry, nothing saved
3 fresh start with RESET HIGH SCORES: original list back on the disk
"""
import shutil, sys, time
from test_build23 import *
from build23 import C1541, run

ORIGINAL_LIST = (HERE.parents[2] / 'inputs/entry_reference/entry_ram.bin').read_bytes()[0x3ba:0x504]
SAVED = {n: int(a, 16) for n, a in re.findall(r'(\w+)=\$(\w+)', (BUILD / 'highscore_saver.sym').read_text())}['save_result']


def main(kind, machine, only='123'):
    global expected
    g = Game(f'highscores-{kind}-{machine}'); l = labels()
    a = g.folder / ('disk.d81' if kind == 'd81' else 'side-a.d64'); b = a if kind == 'd81' else g.folder / 'side-b.d64'
    shutil.copyfile(BUILD / ('Rubicon_Build23_1581.d81' if kind == 'd81' else 'Rubicon_Build23_Seite_A_35T.d64'), a)
    if a != b: shutil.copyfile(BUILD / 'Rubicon_Build23_Seite_B_35T.d64', b)
    port = 6700 + 2*(kind == 'd64') + (machine == 'ntsc')
    cli = ['-remotemonitor', '-remotemonitoraddress', f'ip4://127.0.0.1:{port}', '-drive8type', '1581' if kind == 'd81' else '1541',
           '-drive8truedrive', '+autostart-handle-tde', '-8', str(a)]

    def on_disk():
        out = g.folder / 'hi.bin'; run([C1541, '-attach', b, '-read', 'hi', out]); d = out.read_bytes()
        assert len(d) == 339 and d[:7] == bytes.fromhex('35505000 08a229') and d[-2:] == b'\0\x1a', d.hex()
        return d[7:-2]

    def saver():
        """Run until the save has ended; True if the loader reports success."""
        v.resume_until(SAVED, timeout=60); return not v.registers()['FL'] & 1

    for step in only:
        step = int(step); v = g.v = HiddenViceBinary(VICE, g.folder / f'vice{step}.log', machine=machine, warp=True, extra_cli=cli)
        with v:
            v.autostart(a); v.resume_until(l['tm_frame'], timeout=120)
            s = g.s = Session(v, l, g.folder); s.device(0); s.frame(25)
            if step == 2: s.key('T')                    # step 1 runs with the trainers off
            if step == 3: s.key('R'); v.screenshot(g.folder / '3-menu.png')
            s.key('RETURN', exits=True); v.resume_until(l['copy_done'], timeout=180)
            title = v.checkpoint(0x103b, stop=False); g.s.device(37)
            for n in range(100):                        # intro, side B prompt, until the title program runs
                v.joystick(1, 255 ^ 16*(n & 1)); g.run(400000)
                if kind == 'd64' and n == 50: v.request(0xaa); swap(b, port); v.registers(); v.events.clear()
                if v.checkpoint_info(title)['hits']: break
            v.joystick(1, 255); g.s.device(0); v.delete_checkpoint(title); print('   steps', n, flush=True)
            if step == 3:
                g.check('3: original list saved', saver())
                v.resume_until(0x1197, timeout=60); g.check('3: original list in memory', v.memory(0x3ba, 0x503) == ORIGINAL_LIST)
                g.run(2000000); v.screenshot(g.folder / '3-title.png'); continue
            v.resume_until(0x1197, timeout=60); g.run(2000000)
            flags = g.byte(0x3b9); before = bytes(v.memory(0x3ba, 0x503)); v.screenshot(g.folder / f'{step}-title.png')
            g.check(f'{step}: list in memory is the one on the disk', before == expected and not flags & 0x30, f'${flags:02x}')
            assert g.fire_until(LEVEL_SCREEN, 60) and g.fire_until(PLAY, 80), 'no play'
            g.frames(20)
            if step == 2: g.tap('F5'); g.tap('F5')      # on and off again
            v.write(0xcc57, bytes([0x97 + 35 - step + 1] * 4)); v.write(0x0505, b'\0'); g.s.device(37)
            loading, title = v.checkpoint(0x506, stop=False), v.checkpoint(0x1ad3, stop=False)
            for n in range(80):                         # die, fire on GET READY, until the title is loaded
                if v.checkpoint_info(loading)['hits']: break    # no more fire: a pulse at the wrong moment would end the name entry
                m = v.memory(0, 0xffff)
                if 0x12 <= m[0xfc38] < 0x30 and not m[0x49]: v.write(0x37, b'\1')
                v.joystick(1, 255 ^ 16); g.run(60000); v.joystick(1, 255)   # short, so that it never ends the name entry
                for _ in range(8):
                    if not v.checkpoint_info(loading)['hits']: g.run(60000)
            v.joystick(1, 255)
            for n in range(200):
                if v.checkpoint_info(title)['hits']: break
                g.run(100000)
            else: raise AssertionError('no title after game over')
            g.run(400000); asked = v.memory(0xfffe, 0xffff) == b'\xc1\x19'    # interrupt of the name entry
            g.check(f'{step}: name entry ' + ('shown' if step == 1 else 'not shown after F5'), asked == (step == 1))
            if step == 1:
                g.run(1000000)
                for bits in (1, 1, 1, 8, 2, 2):          # change letters
                    v.joystick(1, 255 ^ bits); g.run(110000); v.joystick(1, 255); g.run(200000)
                v.screenshot(g.folder / '1-entry.png'); v.joystick(1, 255 ^ 16)
                g.check('1: list saved', saver()); v.joystick(1, 255)
                v.resume_until(0x1197, timeout=60); expected = bytes(v.memory(0x3ba, 0x503))
                g.check('1: new entry on top', expected[-4:] == bytes([35] * 4) and expected[11:-11] != ORIGINAL_LIST[11:-11] and
                        expected[:-11] == ORIGINAL_LIST[11:], expected[-11:].hex())
            else:
                g.check('2: list unchanged', v.memory(0x3ba, 0x503) == expected)
            g.run(3000000); v.screenshot(g.folder / f'{step}-title-after.png')
            assert g.fire_until(LEVEL_SCREEN, 60) and g.fire_until(PLAY, 80), 'no second game'
            flags = g.byte(0x3b9); g.check(f'{step}: next game plays, starts clean', not flags & 0x30, f'${flags:02x}')
        g.check(f'{step}: file on the disk', on_disk() == expected)
    if '3' in only: g.check('3: file on the disk', on_disk() == ORIGINAL_LIST)
    ok = all(c['passed'] for c in g.checks); print('RESULT', g.name, 'PASS' if ok else 'FAIL'); return ok


expected = ORIGINAL_LIST
if __name__ == '__main__': sys.exit(not main(*sys.argv[1:]))
