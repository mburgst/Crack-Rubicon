#!/usr/bin/env python3
"""Hidden-VICE check: start in level 5, level skip, whole ending, title, next game. test_ending.py pal|ntsc [clean]

clean: the trainer flags are removed during the ending, so the name entry must appear.
"""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent / 'tools'))
from session import *


def main(machine, clean=''):
    g = vice(f'ending-{machine}{clean}', machine)
    with g.v as v:
        to_game(g, 5)
        assert g.fire_until(LEVEL_SCREEN, 60) and g.fire_until(PLAY, 80), 'no play'
        g.frames(60); g.tap('F3'); g.tap('F3')
        title = v.checkpoint(0x1ad3, stop=False); entry = v.checkpoint(0x10a4, stop=False); loaded = v.checkpoint(0x1187, stop=False)
        if clean: v.write(0xcc57, bytes([0x97 + 26, 0x97 + 34, 0x97 + 34, 0x97 + 34]))   # 08880 points plus bonus
        set_keys(v, g.folder / 'kbd', ['ARROWLEFT']); v.resume_until(0x0e43, timeout=60); set_keys(v, g.folder / 'kbd', [])
        g.s.device(37)
        for n in range(200):
            v.joystick(1, 255 ^ 16*(n % 4 == 3)); g.run(100000 if n % 4 == 3 else 900000)
            if n % 8 == 6: v.screenshot(g.folder / f'{n:03d}.png')
            if v.checkpoint_info(title)['hits']: break
            if clean: v.write(0x3b9, b'\0')
        v.joystick(1, 255)
        for _ in range(60):
            g.run(200000)
            if v.checkpoint_info(entry)['hits'] or v.checkpoint_info(loaded)['hits']: break
        g.run(500000); v.screenshot(g.folder / 'title.png')
        asked = v.checkpoint_info(entry)['hits'] > 0
        g.check('ending shown, title reached', n < 199, n); g.check('name entry', asked == bool(clean), asked)
        assert g.fire_until(LEVEL_SCREEN, 60) and g.fire_until(PLAY, 80), 'no next game'
        g.frames(60); v.screenshot(g.folder / 'zz.png')
        g.check('next game', g.byte(0xcfe9) == (0 if clean else 4), g.byte(0xcfe9))
    ok = all(c['passed'] for c in g.checks); print('RESULT ending', machine, clean, 'PASS' if ok else 'FAIL'); return ok


if __name__ == '__main__': sys.exit(not main(*sys.argv[1:]))
