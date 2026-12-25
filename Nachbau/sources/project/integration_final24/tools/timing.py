"""timing.py pal|ntsc level...  raster position at which each interrupt handler ends, and lost frames.

For every return from the game's interrupt ($07a2) in active play it reads the line and the line the
next interrupt is set to ($d012 latch is kept in A at $0795). If the beam has already passed that line
the interrupt comes a whole frame late.
"""
import collections, sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from session import *

LINES = {'pal': 312, 'ntsc': 263}
CYC = {'pal': 63, 'ntsc': 65}


def play(g, level):
    v = g.v
    to_game(g, level)
    assert g.fire_until(HOT['start_level_hook'], 40)
    assert g.fire_until(PLAY, 80), 'no play'
    v.snapshot(g.folder / 'play.vsf')


def measure(machine, level, frames=200):
    g = vice(f'time-{machine}-{level}', machine)
    with g.v as v:
        play(g, level); g.s.device(0)
        v.write(HOT['invulnerable_flag'], b'\1')
        g.s.device(37)
        cp = v.checkpoint(0x0795)
        ends = collections.defaultdict(list); start = v.registers()
        import struct
        for n in range(frames * 4):
            if n % 40 == 0: v.joystick(1, 255 ^ (8 | (n % 160 == 0) | 16*(n % 80 == 0)))
            v.events.clear(); v.request(0xaa)
            import time
            end = time.monotonic()+20
            while True:
                r, e, i, b = v.receive(end)
                if r == 0x62: break
            regs = v.registers()
            line = regs.get('LIN')
            ends[(v.memory(0x6b, 0x6c)[1] << 8 | v.memory(0x6b, 0x6c)[0], regs['A'])].append((line, v.memory(0xfc37, 0xfc38)))
        v.delete_checkpoint(cp)
        v.screenshot(g.folder / 'end.png')
    total = LINES[machine]
    for (vec, target), rows in sorted(ends.items()):
        left = sorted(((target - l) % total) for l, _ in rows)
        print(f'{machine} L{level} handler ${vec:04x} -> next at ${target:02x}: {len(rows)}x, lines left min {left[0]} med {left[len(left)//2]} max {left[-1]}')


if __name__ == '__main__':
    measure(sys.argv[1], int(sys.argv[2]))
