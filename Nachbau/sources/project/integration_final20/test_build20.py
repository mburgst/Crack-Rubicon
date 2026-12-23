#!/usr/bin/env python3
"""Hidden-VICE check of Rubicon build 20: keys F5/F7 in play and the start level.

test_build20.py d81 1..5 | d64 1..5 | menu pal|ntsc     one case
Real CIA keys and joystick, true-drive loads, side B changed during the game's
own INSERT SIDE B prompt. NTSC covers the menu only: as in build 17 the game's
loader does not run on NTSC.
"""
from pathlib import Path
import json, re, shutil, socket, sys, time
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'integration_final18'))
import test_build18 as t18                          # noqa: E402  menu session helpers
import keyboard_matrix                              # noqa: E402
keyboard_matrix.KEYCODE['ARROWLEFT'] = 7*8 + 1       # top-left key, matrix row 7 column 1
from test_build18 import Session, HiddenViceBinary, VICE, set_keys  # noqa: E402
BUILD = HERE / 'build'
OUT = BUILD / 'test'
t18.BUILD = BUILD


def labels():
    """Kit menu labels plus the start program's symbols (KickAssembler .sym file)."""
    text = (BUILD / 'menu/trainer-menu.labels').read_text() + (BUILD / 'boot.sym').read_text()
    return {n: int(v, 16) for n, v in re.findall(r'(\w+)\s*=\s*\$([0-9a-fA-F]+)', text)}


HOT = {n: int(a[1:], 16) for n, a in json.loads((BUILD / 'build_result.json').read_text())['hotkey_labels'].items()}
CODE = (BUILD / 'hotkeys.bin').read_bytes()
ORIGINAL, TRAINER = bytes.fromhex('a435f055a43388d007'), bytes.fromhex('a900853585364c8f07')
PLAY = HOT['switches_done']                         # passed once per frame, only in active play


class Game:
    def __init__(self, name):
        self.checks, self.folder, self.name = [], OUT / name, name
        self.folder.mkdir(parents=True, exist_ok=True)

    def check(self, name, ok, detail=None):
        self.checks.append({'name': name, 'passed': bool(ok), 'detail': detail})
        print('PASS ' if ok else 'FAIL ', f'[{self.name}] {name}', '' if detail is None else detail, flush=True)

    def byte(self, a): return self.v.memory(a, a)[0]
    def frames(self, n, timeout=60):
        for _ in range(n): self.v.resume_until(PLAY, timeout=timeout)
    def tap(self, key, hold=4):
        set_keys(self.v, self.folder / 'kbd', [key]); self.frames(hold)
        colour = self.v.memory(0xd020, 0xd020, 'io')[0] & 15
        set_keys(self.v, self.folder / 'kbd', []); self.frames(16)
        return colour
    def fire_until(self, address, tries=80):
        """Tap fire (port 2) until the address is reached."""
        cp = self.v.checkpoint(address, stop=False); before = self.v.checkpoint_info(cp)['hits']
        self.s.device(37)
        for n in range(tries):
            self.v.joystick(1, 255 ^ 16); self.run(100000); self.v.joystick(1, 255); self.run(300000)
            if self.v.checkpoint_info(cp)['hits'] > before: break
        self.s.device(0); self.v.delete_checkpoint(cp)
        return n < tries-1
    def run(self, n):
        while n > 0: self.v.run_instructions(min(n, 50000)); n -= 50000


# Memory a level's own files do not cover. After a direct start it holds other
# leftovers than after playing through, so the level must never read it.
GAPS = {2: [(0x156e, 0x1641)], 3: [(0x6880, 0x68bf)], 4: [(0x15ed, 0x16f6), (0xa200, 0xaeff)],
        5: [(0x16f7, 0x1822), (0xaee4, 0xaeff), (0xbfff, 0xbfff)]}


def swap(image, port):
    """Change the disk through the text monitor; its socket stops and resumes the machine."""
    with socket.create_connection(('127.0.0.1', port), timeout=10) as s:
        s.settimeout(3)
        for command in (f'attach "{image.as_posix()}" 8', 'x'):
            s.sendall(command.encode() + b'\n'); time.sleep(1)
        try:
            print('   monitor:', s.recv(4000)[-200:])
        except OSError: pass


def case(kind, level):
    g = Game(f'{kind}-level{level}'); l = labels()
    drive = '1581' if kind == 'd81' else '1541'
    image = g.folder / ('disk.d81' if kind == 'd81' else 'side-a.d64')
    shutil.copyfile(BUILD / ('Rubicon_Build20_1581.d81' if kind == 'd81' else 'Rubicon_Build20_Seite_A_35T.d64'), image)
    side_b = g.folder / 'side-b.d64'
    shutil.copyfile(BUILD / 'Rubicon_Build20_Seite_B_35T.d64', side_b)
    port = 6640 + level
    cli = ['-drive8type', drive, '-drive8truedrive', '+autostart-handle-tde', '-8', str(image)]
    if kind == 'd64': cli = ['-remotemonitor', '-remotemonitoraddress', f'ip4://127.0.0.1:{port}'] + cli
    v = g.v = HiddenViceBinary(VICE, g.folder / 'vice.log', machine='pal', warp=True, extra_cli=cli)
    with v:
        v.autostart(image); v.resume_until(l['tm_frame'], timeout=120)
        s = g.s = Session(v, l, g.folder); s.device(0); s.frame(25)
        for _ in range(level-1): s.key('4')
        v.screenshot(g.folder / '01-menu.png')
        value = v.memory(l['tm_values']+3, l['tm_values']+3)[0]
        g.check(f'menu shows start level {level}', value == level, value)
        s.key('RETURN', exits=True)
        v.resume_until(l['copy_done'], timeout=180); v.resume_until(l['copy_done'] + 6, timeout=10)
        flags = g.byte(0x03b9)
        g.check('trainer flags', flags == (level-1) << 1, f'${flags:02x}')
        if kind == 'd64':
            g.run(20000000); v.screenshot(g.folder / '02-insert-b.png')
            v.request(0xaa); swap(side_b, port); v.registers(); v.events.clear()
        g.check('level screen reached', g.fire_until(HOT['start_level_hook']))
        g.run(1500000); v.screenshot(g.folder / '03-level-screen.png')
        g.check('play reached', g.fire_until(PLAY))
        g.frames(30); v.screenshot(g.folder / '04-play.png')
        g.check('level index', g.byte(0xcfe9) == level-1, g.byte(0xcfe9))
        (g.folder / 'start.ram').write_bytes(v.memory(0, 0xffff))
        v.snapshot(g.folder / 'start.vsf')
        home = bytes(v.memory(HOT['hotkeys_scan'], HOT['switches_start']-1))
        g.check('resident code intact', home == CODE[5:HOT['switches_start']-0x12fb])
        g.check('options off: original code', bytes(v.memory(0x736, 0x73e)) == ORIGINAL and g.byte(0x504) == 0)
        for k in ('1', '2', '4'): g.tap(k)
        g.check('keys 1, 2, 4 do nothing', bytes(v.memory(0x736, 0x73e)) == ORIGINAL and g.byte(0x504) == 0)
        c = g.tap('F5'); g.check('F5: unlimited lives on', g.byte(0x504) == 0x9f and c == 5, [g.byte(0x504), c])
        c = g.tap('F5'); g.check('F5: off again', g.byte(0x504) == 0 and c == 2, [g.byte(0x504), c])
        c = g.tap('F7'); g.check('F7: unlimited energy on', bytes(v.memory(0x736, 0x73e)) == TRAINER and c == 5, c)
        c = g.tap('F7'); g.check('F7: original code back', bytes(v.memory(0x736, 0x73e)) == ORIGINAL and c == 2, c)
        flag = HOT['invulnerable_flag']; before = g.byte(flag)
        g.tap('F3', 60); on = g.byte(flag)          # invincible now: the idle player must survive the long holds
        g.tap('F5', 60); g.tap('F7', 60)            # held: must switch once
        g.tap('F3'); g.check('F3 still switches invincibility, once while held', (before, on, g.byte(flag)) == (0, 1, 0))
        v.write(0x33, b'\5'); g.tap('F1'); g.check('F1 still refills energy', g.byte(0x33) >= 0x1a, g.byte(0x33))
        g.check('both on', bytes(v.memory(0x736, 0x73e)) == TRAINER and g.byte(0x504) == 0x9f)
        g.check('border restored', v.memory(0xd020, 0xd020, 'io')[0] & 15 == 0)
        g.frames(400); g.check('play goes on, nothing toggled', g.byte(0x504) == 0x9f)
        v.screenshot(g.folder / '05-play-on.png')
        if level in GAPS:
            ids = [v.checkpoint(x, y, operation=5, stop=False) for x, y in GAPS[level]]
            g.tap('F3'); s.device(37)               # invincible, walk and jump to the right
            for n in range(24):
                v.joystick(1, 255 ^ (8 | (n % 3 == 0) | 16*(n & 1))); g.frames(60)
            v.joystick(1, 255); s.device(0)
            hits = [v.checkpoint_info(i)['hits'] for i in ids]
            g.check('memory not loaded for this level is never read', not any(hits), hits)
            v.screenshot(g.folder / '05-walked.png')
        if level < 5:                               # LEFT ARROW: next level, loaded from disk
            set_keys(v, g.folder / 'kbd', ['ARROWLEFT']); v.resume_until(0x0e43, timeout=60); set_keys(v, g.folder / 'kbd', [])
            g.check('next level reached', g.fire_until(PLAY, 160))
            g.frames(30); g.check('next level index', g.byte(0xcfe9) == level, g.byte(0xcfe9))
            g.check('switches survive the level change', bytes(v.memory(0x736, 0x73e)) == TRAINER and g.byte(0x504) == 0x9f)
            (g.folder / 'next.ram').write_bytes(v.memory(0, 0xffff)); v.screenshot(g.folder / '06-next.png')
            v.snapshot(g.folder / 'next.vsf')
    ok = all(c['passed'] for c in g.checks)
    (g.folder / 'result.json').write_text(json.dumps({'passed': ok, 'checks': g.checks}, indent=1))
    print('RESULT', g.name, 'PASS' if ok else 'FAIL')
    return ok


def menu(machine):
    g = Game('menu-' + machine); l = labels()
    image = g.folder / 'side-a.d64'; shutil.copyfile(BUILD / 'Rubicon_Build20_Seite_A_35T.d64', image)
    v = g.v = HiddenViceBinary(VICE, g.folder / 'vice.log', machine=machine, warp=True, extra_cli=[
        '-drive8type', '1541', '-drive8truedrive', '+autostart-handle-tde', '-8', str(image)])
    with v:
        v.autostart(image); v.resume_until(l['tm_frame'], timeout=120)
        s = g.s = Session(v, l, g.folder); s.device(0); s.frame(25)
        values = lambda: list(v.memory(l['tm_values'], l['tm_values']+3))
        g.check('all off, level 1', values() == [0, 0, 0, 1], values()); v.screenshot(g.folder / '01.png')
        for k in ('1', '2', '4', '4'): s.key(k)
        g.check('keys 1, 2, 4, 4', values() == [1, 1, 0, 3], values())
        s.joy(4); g.check('stick left on START LEVEL', values() == [1, 1, 0, 2], values())
        for _ in range(4): s.joy(8)
        g.check('stick right stays inside 1-5', 1 <= values()[3] <= 5, values())
        while values()[3] != 5: s.joy(8)
        s.key('D', exits=True); v.resume_until(l['menu_docs_ready'], timeout=120); g.run(3000000)
        pages = []
        for n in range(1, 8):           # six pages, then the first one again
            pages.append(bytes(c & 127 for c in v.memory(0x400, 0x7e7))); v.screenshot(g.folder / f'02-docs-{n}.png')
            if n == 7: break
            set_keys(v, g.folder / 'kbd', ['SPACE']); g.run(60000); set_keys(v, g.folder / 'kbd', []); g.run(300000)
        g.check('guide: six pages, titles, page 1 again', len(set(pages)) == 6 and pages[0] == pages[6] and
                all(p[:9] == bytes([18, 21, 2, 9, 3, 15, 14, 32, 45]) for p in pages))
        g.check('guide: footer line and the line above it', all(p[23*40:23*40+5] == bytes([19, 16, 1, 3, 5]) and not p[22*40:23*40].strip()
                and p[23*40+34:23*40+37] == b'%d/6' % (i % 6 + 1) for i, p in enumerate(pages)), [bytes(p[23*40+30:24*40]).hex() for p in pages[:2]])
        set_keys(v, g.folder / 'kbd', ['RETURN']); v.resume_until(l['menu_docs_returned'], timeout=60)
        set_keys(v, g.folder / 'kbd', []); v.resume_until(l['tm_frame'], timeout=60); s.frame(20)
        g.check('back from the docs, choices kept', values() == [1, 1, 0, 5], values())
        s.key('RETURN', exits=True)
        v.resume_until(l['copy_done'], timeout=180); v.resume_until(l['copy_done'] + 6, timeout=10)
        flags = g.byte(0x03b9); g.check('flags: energy, lives, level 5', flags == 0x81 | 4 << 1, f'${flags:02x}')
    ok = all(c['passed'] for c in g.checks)
    (g.folder / 'result.json').write_text(json.dumps({'passed': ok, 'checks': g.checks}, indent=1))
    print('RESULT', g.name, 'PASS' if ok else 'FAIL')
    return ok


if __name__ == '__main__':
    sys.exit(not (menu(sys.argv[2]) if sys.argv[1] == 'menu' else case(sys.argv[1], int(sys.argv[2]))))
