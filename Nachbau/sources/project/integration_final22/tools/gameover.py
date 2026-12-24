"""gameover.py pal|ntsc level   game over in the given level, then what the game loads and shows, then a new game."""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from session import *
from longrun import play                                                  # noqa: E402


def main(machine, level):
    g = vice(f'over-{machine}-{level}', machine)
    with g.v as v:
        play(g, int(level), reuse=False); g.s.device(37); v.joystick(1, 255)
        print('0506', v.memory(0x506, 0x51a).hex(' '), '4911', v.memory(0x4911, 0x4920).hex(' '))
        v.write(0x0505, b'\0')                          # no continues left
        c = v.checkpoint(0x0506, stop=False)
        for n in range(60):                             # die, fire on GET READY, until the title is loaded
            m = v.memory(0, 0xffff)
            if v.checkpoint_info(c)['hits']: break
            if 0x12 <= m[0xfc38] < 0x30 and not m[0x49]: v.write(0x37, b'\1')
            v.joystick(1, 255 ^ 16*(n & 1)); g.run(600000)
        v.joystick(1, 255); print('steps', n, 'callback %04x' % (m[0xfc37] | m[0xfc38] << 8)); v.delete_checkpoint(c)
        print('title')
        for k in range(4):
            g.run(500000); r = v.registers(); print('%04x' % r['PC'], 'zp', v.memory(2, 0x30).hex(' '), v.memory(0xfffe, 0xffff).hex(), v.memory(0xd020, 0xd020, 'io').hex(), flush=True)
            v.screenshot(g.folder / f'01-{k}.png')
        (g.folder / 'over.ram').write_bytes(v.memory(0, 0xffff)); v.screenshot(g.folder / '02.png')
        assert g.fire_until(LEVEL_SCREEN, 60); g.run(1500000); v.screenshot(g.folder / '03.png')
        assert g.fire_until(PLAY, 80); g.frames(60); v.screenshot(g.folder / '04.png')
        print('new game, level index', g.byte(0xcfe9), 'lives', g.byte(0xaeff), 'f3', g.byte(HOT['invulnerable_flag']))


if __name__ == '__main__': main(*sys.argv[1:])
