#!/usr/bin/env python3
"""One uninterrupted game in hidden VICE: playthrough.py pal|ntsc d81|d64 seed

Boots the disk, switches the trainers on and invincibility with F3, and plays all five levels with
joystick input only, no level skip and no saved states, up to the ending and back to the title.
A simple player: walk right and shoot, random moves where the picture does not scroll, and rules
for two places in levels 4 and 5. Interrupts that end after the line of the next one are counted.
"""
import random, struct, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / 'tools'))
from session import *


def main(machine, kind, seed):
    rnd = random.Random(int(seed)); g = vice(f'game-{machine}-{kind}-{seed}', machine); port = 6760 + int(seed) + 10*(machine == 'ntsc')
    if kind == 'd64':
        g.disk, side_b = g.folder / 'a.d64', g.folder / 'b.d64'
        for path, side in ((g.disk, 'A'), (side_b, 'B')): shutil.copyfile(BUILD / f'Rubicon_Build24_Seite_{side}_35T.d64', path)
        g.v = HiddenViceBinary(VICE, g.folder / 'vice.log', machine=machine, warp=True, extra_cli=['-remotemonitor', '-remotemonitoraddress',
              f'ip4://127.0.0.1:{port}', '-drive8type', '1541', '-drive8truedrive', '+autostart-handle-tde', '-8', str(g.disk)])
    with g.v as v:
        to_game(g)
        if kind == 'd64':
            g.run(20000000); v.request(0xaa); t.swap(side_b, port); v.registers(); v.events.clear()
        assert g.fire_until(LEVEL_SCREEN, 80) and g.fire_until(PLAY, 80), 'no play'
        g.frames(10); g.tap('F3'); assert g.byte(HOT['invulnerable_flag']) == 1

        def counter(address, condition):
            c = v.checkpoint(address, stop=False); text = condition.encode()
            v.request(0x22, struct.pack('<IB', c, len(text)) + text); return c
        late = counter(HOT['frame_guard'], '(RL >= $5f) && (RL < $f1)'); lost = counter(0x0795, '(A == $f1) && (RL >= $f1)')
        hits = lambda c: v.checkpoint_info(c)['hits']
        counters = late, lost; lost_play, before = 0, hits(lost)
        g.s.device(37); frame, last, start, since = 0, None, time.monotonic(), 0
        while True:
            now = hits(lost); lost_play += now - before; before = now
            z = v.memory(0, 0xff); cb = v.memory(0xfc37, 0xfc38); callback = cb[0] | cb[1] << 8; level = g.byte(0xcfe9)+1
            if (level, z[2], callback) != last:
                print(f'{time.monotonic()-start:6.0f} s  frame {frame:6d}  level {level} part {z[2]} callback ${callback:04x} column {z[13]}', flush=True)
                if last is None or last[0] != level: v.screenshot(g.folder / f'level{level}.png')
                last, since = (level, z[2], callback), frame
            if frame - since > 25000: v.screenshot(g.folder / 'stuck.png'); g.check('no dead end', False, last); break
            locked = z[0x0c]; move = rnd.choice([8, 8, 8, 9, 8] if not locked else [8, 4, 0, 1, 9, 5, 0, 2]); hold, fire = rnd.choice([10, 20, 40]), True
            if level == 4 and callback == 0x1e0e and locked: move, fire = 0, False      # the platform must leave
            if level == 5 and callback in (0x1ce3, 0x2017):                             # hand over hand
                move, fire, hold = (4 if z[0x7a] == 0 else 8) if z[0xf1] else 8, False, 2
            try:
                for i in range(hold):
                    if i % 2 == 0: v.joystick(1, 255 ^ (move | 16*(fire and (frame // 3) % 2)))
                    v.resume_until(PLAY, timeout=15); frame += 1
            except TimeoutError:                                                        # level finished
                v.request(0xaa)
                for c in [c for c in v.checkpoints if c not in counters]: v.delete_checkpoint(c)
                v.registers(); v.events.clear()
                if level >= 5: break
                assert g.fire_until(PLAY, 120), 'next level not reached'
                g.s.device(37); before = hits(lost)                                 # loading screens do not count
        title, ending = v.checkpoint(0x1ad3, stop=False), v.checkpoint(0x6059, stop=False)
        for n in range(300):
            v.joystick(1, 255 ^ 16*(n % 4 == 3)); g.run(100000 if n % 4 == 3 else 900000)
            if n % 8 == 6: v.screenshot(g.folder / f'ending{n:03d}.png')
            if v.checkpoint_info(title)['hits']: break
        g.check('all five levels played', last[0] == 5 and frame > 5000, frame); g.check('ending shown', hits(ending) > 100, hits(ending))
        g.check('back at the title', hits(title) > 0, n)
        g.check('no picture lost', lost_play == 0, f'lost {lost_play}, split late but shown {hits(late)}')
    ok = all(c['passed'] for c in g.checks); print('RESULT game', machine, kind, seed, 'PASS' if ok else 'FAIL'); return ok


if __name__ == '__main__': sys.exit(not main(*sys.argv[1:]))
