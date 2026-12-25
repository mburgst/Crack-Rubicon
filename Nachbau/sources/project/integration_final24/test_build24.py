#!/usr/bin/env python3
"""Hidden-VICE check of Rubicon build 24: keys F5/F7 in play and the start level.

test_build24.py d81|d64 1..5 [pal|ntsc] | menu pal|ntsc     one case
Real CIA keys and joystick, true-drive loads, side B changed during the game's
own INSERT SIDE B prompt. Every case runs on PAL and NTSC.
"""
from pathlib import Path
import json, re, shutil, socket, sys, time
HERE = Path(__file__).resolve().parent
from menu_session import Session                    # also puts the kit's tests folder on the path
from paths import VICE
from hidden_vice import HiddenViceBinary
import keyboard_matrix                              # noqa: E402
keyboard_matrix.KEYCODE['ARROWLEFT'] = 7*8 + 1       # top-left key, matrix row 7 column 1
from keyboard_matrix import set_keys                # noqa: E402
BUILD = HERE / 'build'
OUT = BUILD / 'test'


def labels():
    """Kit menu labels plus the start program's symbols (KickAssembler .sym file)."""
    text = (BUILD / 'menu/trainer-menu.labels').read_text() + (BUILD / 'boot.sym').read_text()
    return {n: int(v, 16) for n, v in re.findall(r'(\w+)\s*=\s*\$([0-9a-fA-F]+)', text)}


HOT = {n: int(a[1:], 16) for n, a in json.loads((BUILD / 'build_result.json').read_text())['hotkey_labels'].items()}
CODE = (BUILD / 'hotkeys.bin').read_bytes()
ORIGINAL, TRAINER = bytes.fromhex('a435f055a43388d007'), bytes.fromhex('a900853585364c8f07')
# The title program covers the same memory. These two addresses are inside its instructions, so that
# running title code can never look like the level screen or play (switches_done did, for a while).
PLAY = HOT['alive']                                 # passed once per frame, only in active play
LEVEL_SCREEN = HOT['start_level_hook'] + 10         # a new game shows its level screen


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
            if self.v.checkpoint_info(cp)['hits'] > before + (address == PLAY): break    # one hit alone: GET READY still waits for fire
        self.s.device(0); self.v.delete_checkpoint(cp)
        return n < tries-1
    def run(self, n):
        while n > 0: self.v.run_instructions(min(n, 50000)); n -= 50000


# Memory a level's own files do not cover. After a direct start it holds other
# leftovers than after playing through, so the level must never read it.
GAPS = {2: [(0x156e, 0x1641)], 3: [(0x6880, 0x68bf)], 4: [(0x15ed, 0x16d7), (0xa200, 0xaeff)],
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


def music_speed(g, name, call, play):
    """PAL: a music step in every picture. NTSC: in five of six."""
    v = g.v; c, p = v.checkpoint(call, stop=False), v.checkpoint(play, stop=False); n = 0
    for _ in range(200):
        g.run(100000); n, m = (v.checkpoint_info(i)['hits'] for i in (c, p))
        if n >= 120: break
    v.delete_checkpoint(c); v.delete_checkpoint(p)
    want = n * (5/6 if g.machine == 'ntsc' else 1); g.check(f'music speed, {name}', n >= 60 and abs(m - want) < 3, [n, m])


def case(kind, level, machine='pal'):
    g = Game(f'{machine}-{kind}-level{level}'); g.machine = machine; l = labels()
    drive = '1581' if kind == 'd81' else '1541'
    image = g.folder / ('disk.d81' if kind == 'd81' else 'side-a.d64')
    shutil.copyfile(BUILD / ('Rubicon_Build24_1581.d81' if kind == 'd81' else 'Rubicon_Build24_Seite_A_35T.d64'), image)
    side_b = g.folder / 'side-b.d64'
    shutil.copyfile(BUILD / 'Rubicon_Build24_Seite_B_35T.d64', side_b)
    port = 6640 + level + 10*(machine == 'ntsc')
    cli = ['-drive8type', drive, '-drive8truedrive', '+autostart-handle-tde', '-8', str(image)]
    if kind == 'd64': cli = ['-remotemonitor', '-remotemonitoraddress', f'ip4://127.0.0.1:{port}'] + cli
    v = g.v = HiddenViceBinary(VICE, g.folder / 'vice.log', machine=machine, warp=True, extra_cli=cli)
    with v:
        v.autostart(image); v.resume_until(l['tm_frame'], timeout=120)
        s = g.s = Session(v, l, g.folder); s.device(0); s.frame(25)
        s.key('T')
        for _ in range(level-1): s.key('4')
        v.screenshot(g.folder / '01-menu.png')
        value = v.memory(l['tm_values']+4, l['tm_values']+4)[0]
        g.check(f'menu shows start level {level}', value == level, value)
        s.key('RETURN', exits=True)
        v.resume_until(l['copy_done'], timeout=180); v.resume_until(l['copy_done'] + 6, timeout=10)
        flags = g.byte(0x03b9)
        g.check('trainer flags', flags == 0x20 | (level-1) << 1, f'${flags:02x}')
        if kind == 'd64':
            g.run(20000000); v.screenshot(g.folder / '02-insert-b.png')
            v.request(0xaa); swap(side_b, port); v.registers(); v.events.clear()
        g.check('level screen reached', g.fire_until(LEVEL_SCREEN))
        music_speed(g, 'level screen', 0x1a57, 0xe000)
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
        g.check('no trainer used yet', not g.byte(0x3b9) & 0x10)
        g.check('keys 1, 2, 4 do nothing', bytes(v.memory(0x736, 0x73e)) == ORIGINAL and g.byte(0x504) == 0)
        v.write(HOT['invulnerable_flag'], b'\1')    # the idle player must survive this part
        call = lambda: v.memory(0x7ee, 0x7f0).hex()
        on = '20' + HOT['game_music'].to_bytes(2, 'little').hex(); off = '2c' + on[2:]; g.check('music call', call() == on)
        music_speed(g, 'play', 0x7ee, 0xaf03)
        g.tap('M'); g.check('M: music off', call() == off, call())
        cps = [v.checkpoint(a, operation=2, stop=False) for a in (0xd407, 0xd40e)]; g.frames(100)
        g.check('M: no more notes on voices 2 and 3', not any(v.checkpoint_info(c)['hits'] for c in cps))
        g.tap('M'); g.frames(60); g.check('M: music plays again', call() == on and all(v.checkpoint_info(c)['hits'] for c in cps), call())
        for c in cps: v.delete_checkpoint(c)
        def running():
            cp = v.checkpoint(PLAY, stop=False); g.run(400000); n = v.checkpoint_info(cp)['hits']; v.delete_checkpoint(cp); return n > 3
        def press(key):
            set_keys(v, g.folder / 'kbd', [key]); g.run(150000); state = running(); set_keys(v, g.folder / 'kbd', []); g.run(100000); return state, running()
        g.check('P: pause, also while held', press('P') == (False, False)); v.screenshot(g.folder / '04-pause.png')
        g.check('M and F5 do nothing in the pause', press('M') == press('F5') == (False, False) and call() == on and g.byte(0x504) == 0)
        g.check('P: goes on, held P does not pause again', press('P') == (True, True))
        g.check('RUN/STOP: pause', press('RUN_STOP') == (False, False))
        s.device(37); v.joystick(1, 255 ^ 16); g.run(100000); v.joystick(1, 255); s.device(0); g.check('fire: goes on', running())
        g.check('P and M are no trainers', not g.byte(0x3b9) & 0x10, g.byte(0x3b9))
        s.device(37)                                # FIRE + M must not look like F1, UP + F1 not like M
        v.write(0x33, b'\5'); v.joystick(1, 255 ^ 16); g.frames(4); low = g.byte(0x33); g.tap('M'); g.check('FIRE + M: music only', call() == off and g.byte(0x33) <= low, [low, g.byte(0x33)]); g.tap('M')
        v.joystick(1, 255 ^ 1); g.tap('F1'); g.check('UP + F1: energy only', call() == on and g.byte(0x33) >= 0x1a, [call(), g.byte(0x33)]); v.joystick(1, 255); s.device(0); g.frames(4)
        v.write(HOT['invulnerable_flag'], b'\0'); v.write(0x3b9, bytes([g.byte(0x3b9) & 0xef]))
        c = g.tap('F5'); g.check('F5: unlimited lives on', g.byte(0x504) == 0x9f and c == 5, [g.byte(0x504), c])
        c = g.tap('F5'); g.check('F5: off again', g.byte(0x504) == 0 and c == 2, [g.byte(0x504), c])
        c = g.tap('F7'); g.check('F7: unlimited energy on', bytes(v.memory(0x736, 0x73e)) == TRAINER and c == 5, c)
        c = g.tap('F7'); g.check('F7: original code back', bytes(v.memory(0x736, 0x73e)) == ORIGINAL and c == 2, c)
        flag = HOT['invulnerable_flag']; before = g.byte(flag)
        c = g.tap('F3', 8); f3 = g.byte(flag); g.check('F3: green border', c == 5, c); g.tap('F3'); g.tap('F3', 60)          # invincible now: the idle player must survive the long holds
        g.tap('F5', 60); g.tap('F7', 60)            # held: must switch once
        g.tap('F3'); g.check('F3 still switches invincibility, once while held', (before, f3, g.byte(flag)) == (0, 1, 0))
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
    image = g.folder / 'side-a.d64'; shutil.copyfile(BUILD / 'Rubicon_Build24_Seite_A_35T.d64', image)
    v = g.v = HiddenViceBinary(VICE, g.folder / 'vice.log', machine=machine, warp=True, extra_cli=[
        '-drive8type', '1541', '-drive8truedrive', '+autostart-handle-tde', '-8', str(image)])
    with v:
        v.autostart(image); v.resume_until(l['tm_frame'], timeout=120)
        s = g.s = Session(v, l, g.folder); s.device(0); s.frame(25)
        values = lambda: list(v.memory(l['tm_values'], l['tm_values']+4))
        g.check('all off, level 1', values() == [0, 0, 0, 0, 1], values()); v.screenshot(g.folder / '01.png')
        for k in ('T', '1', '2', '4', '4'): s.key(k)
        g.check('keys T, 1, 2, 4, 4', values() == [1, 1, 1, 0, 3], values()); v.screenshot(g.folder / '01-on.png')
        s.joy(4); g.check('stick left on START LEVEL', values() == [1, 1, 1, 0, 2], values())
        for _ in range(4): s.joy(8)
        g.check('stick right stays inside 1-5', 1 <= values()[4] <= 5, values())
        while values()[4] != 5: s.joy(8)
        s.key('D', exits=True); v.resume_until(l['menu_docs_ready'], timeout=120); g.run(3000000)
        pages = []
        for n in range(1, 9):           # seven pages, then the first one again
            pages.append(bytes(c & 127 for c in v.memory(0x400, 0x7e7))); v.screenshot(g.folder / f'02-docs-{n}.png')
            if n == 8: break
            set_keys(v, g.folder / 'kbd', ['SPACE']); g.run(60000); set_keys(v, g.folder / 'kbd', []); g.run(300000)
        g.check('guide: seven pages, titles, page 1 again', len(set(pages)) == 7 and pages[0] == pages[7] and
                all(p[41:50] == bytes([18, 21, 2, 9, 3, 15, 14, 32, 45]) for p in pages))
        g.check('guide: lines, footer, page number', all(p[80:120] == p[22*40:23*40] == b'@'*40 and p[23*40+1:23*40+5] == bytes([12, 5, 6, 20])
                and p[76:79] == b'%d/7' % (i % 7 + 1) for i, p in enumerate(pages)))
        page = lambda: v.memory(0x44c, 0x44c)[0] - 48
        def turn(*keys):
            set_keys(v, g.folder / 'kbd', keys); g.run(60000); set_keys(v, g.folder / 'kbd', []); g.run(200000); return page()
        turned = [turn('CRSR_RIGHT'), turn('CRSR_DOWN'), turn('SPACE'), turn('B'), turn('LSHIFT', 'CRSR_RIGHT'), turn('LSHIFT', 'CRSR_DOWN'), turn('LSHIFT', 'CRSR_DOWN'), turn('1')]
        g.check('guide: cursor keys, SPACE, B', turned == [2, 3, 4, 3, 2, 1, 7, 7], turned)
        for n, key in enumerate(('RUN_STOP', 'D', 'ARROWLEFT', 'RETURN')):
            if n:
                loads = v.checkpoint(0xffd5, stop=False); s.key('D', exits=True); v.resume_until(l['menu_docs_ready'], timeout=20); g.run(300000)
                g.check('guide opens again without loading', page() == 1 and not v.checkpoint_info(loads)['hits']); v.delete_checkpoint(loads)
            set_keys(v, g.folder / 'kbd', [key]); g.run(100000); set_keys(v, g.folder / 'kbd', []); v.resume_until(l['menu_docs_returned'], timeout=20)
            g.check(f'guide: {key} leaves', True)
            if n < 3: v.resume_until(l['tm_frame'], timeout=60); s.frame(20)
        v.resume_until(l['tm_frame'], timeout=60); s.frame(20)
        g.check('back from the docs, choices kept', values() == [1, 1, 1, 0, 5], values())
        s.key('F1', exits=True)
        v.resume_until(l['copy_done'], timeout=180); v.resume_until(l['copy_done'] + 6, timeout=10)
        flags = g.byte(0x03b9); g.check('F1 starts; flags: energy, lives, level 5', flags == 0xa1 | 4 << 1, f'${flags:02x}')
    ok = all(c['passed'] for c in g.checks)
    (g.folder / 'result.json').write_text(json.dumps({'passed': ok, 'checks': g.checks}, indent=1))
    print('RESULT', g.name, 'PASS' if ok else 'FAIL')
    return ok


def trainers_off(machine):
    """T off after choosing everything: original game, no trainer key works, P and M do."""
    g = Game('off-' + machine); g.machine = machine; l = labels()
    image = g.folder / 'disk.d81'; shutil.copyfile(BUILD / 'Rubicon_Build24_1581.d81', image)
    v = g.v = HiddenViceBinary(VICE, g.folder / 'vice.log', machine=machine, warp=True, extra_cli=[
        '-drive8type', '1581', '-drive8truedrive', '+autostart-handle-tde', '-8', str(image)])
    with v:
        v.autostart(image); v.resume_until(l['tm_frame'], timeout=120); s = g.s = Session(v, l, g.folder); s.device(0); s.frame(25)
        for k in ('T', '1', '2', '3', '4', '4', 'T'): s.key(k)
        v.screenshot(g.folder / '01-menu.png'); s.key('F1', exits=True); v.resume_until(l['copy_done'] + 6, timeout=180)
        g.check('flags', g.byte(0x3b9) == 0x2e, f'${g.byte(0x3b9):02x}')
        g.check('level screen reached', g.fire_until(LEVEL_SCREEN)); g.check('play reached', g.fire_until(PLAY)); g.frames(30)
        code = lambda: (v.memory(0x736, 0x73e).hex(), g.byte(0x504), g.byte(HOT['invulnerable_flag']), g.byte(0x3b9) & 0xfe)
        want = (ORIGINAL.hex(), 0, 0, 0x0e)
        g.check('level 1, original code', g.byte(0xcfe9) == 0 and code() == want, code())
        g.check('NTSC flag', (g.byte(0x3b9) & 1) == (machine == 'ntsc'))
        v.write(0x33, b'\x14'); skip = v.checkpoint(0x0e43, stop=False)
        for k in ('F1', 'F3', 'F5', 'F7', 'ARROWLEFT'): g.tap(k)
        g.check('trainer keys do nothing', code() == want and g.byte(0x33) <= 0x14 and not v.checkpoint_info(skip)['hits'], [code(), g.byte(0x33)])
        g.tap('M'); g.check('M works', g.byte(0x7ee) == 0x2c); g.tap('M'); g.check('and back', g.byte(0x7ee) == 0x20)
        set_keys(v, g.folder / 'kbd', ['P']); g.run(200000); cp = v.checkpoint(PLAY, stop=False); g.run(400000)
        g.check('P works', not v.checkpoint_info(cp)['hits']); set_keys(v, g.folder / 'kbd', [])
    ok = all(c['passed'] for c in g.checks); print('RESULT', g.name, 'PASS' if ok else 'FAIL'); return ok


if __name__ == '__main__':
    sys.exit(not (menu(sys.argv[2]) if sys.argv[1] == 'menu' else trainers_off(sys.argv[2]) if sys.argv[1] == 'off' else case(sys.argv[1], int(sys.argv[2]), *sys.argv[3:])))
