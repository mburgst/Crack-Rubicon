"""longrun.py pal|ntsc level seconds  invincible random play with counters for late interrupts.

late60: the $f1 handler ends after line $5f, so the $60 interrupt is lost
late:   any other handler ends at or after the line of the next interrupt
flip:   the screen flips although the copy of the next screen is not finished
"""
import collections, random, struct, sys, time
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from session import *


CONTROL = sys.argv[4:] == ['x']                      # deliberately strict limits: the detector must fire


def play(g, level, reuse=True):
    snap = WORK / f'play-{g.machine}-{level}.vsf'
    if reuse and snap.exists():
        g.v.autostart(g.disk); g.v.resume_until(0xe5cd, timeout=60); g.v.restore(snap); attach(g); return
    to_game(g, level)
    assert g.fire_until(LEVEL_SCREEN, 40)
    assert g.fire_until(PLAY, 80), 'no play'
    g.v.snapshot(snap)


def conditional(v, address, text, stop=False):
    c = v.checkpoint(address, stop=stop); t = text.encode()
    v.request(0x22, struct.pack('<IB', c, len(t)) + t)
    return c


def main(machine, level, seconds, *_, seed=1):
    g = vice(f'long-{machine}-{level}' + ''.join('-' + a for a in sys.argv[4:]), machine); rnd = random.Random(seed)
    with g.v as v:
        play(g, level); v.write(HOT['invulnerable_flag'], b'\1'); g.s.device(37)
        c = {'late60': conditional(v, HOT['frame_guard'], f'(RL >= ${"10" if CONTROL else "5f"}) && (RL < $f1)', True),
             'late': conditional(v, 0x0795, '(RL < A)' if CONTROL else '(RL >= A) && (A != $60)', True),
             'flip': conditional(v, 0x0572, '@ram:$0004 != $00', True),
             'frames': v.checkpoint(0x07c9, stop=False), 'split': v.checkpoint(0xfc27, stop=False),
             'copies': v.checkpoint(0xfc39, stop=False)}
        names = {i: n for n, i in c.items()}
        start = int(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4].isdigit() else None
        if start is not None:                           # restart in another part ($02) of the level through the game's own respawn
            v.write(HOT['invulnerable_flag'], b'\0'); v.write(2, bytes([start])); v.write(0x37, b'\1')
            g.run(3000000); v.write(HOT['invulnerable_flag'], b'\1')
        end, seen, k = time.monotonic()+seconds, set(), 0; bad = collections.defaultdict(list)
        while time.monotonic() < end:
            v.joystick(1, 255 ^ rnd.choice([8, 8, 8, 8, 9, 24, 24, 24, 25, 16, 4, 20, 2]))
            stop = time.monotonic() + .12
            while (left := stop - time.monotonic()) > 0:
                v.events.clear(); v.request(0xaa); time.sleep(left if not CONTROL else .02)
                r = v.registers()                       # any request stops the machine
                hits = [struct.unpack_from('<I', b)[0] for e, b in v.events if e == 0x11 and b[4]]
                for i in hits:
                    if names[i] in ('frames', 'split', 'copies'): continue
                    m = v.memory(0, 0xffff)
                    bad[(names[i], m[0x6b] | m[0x6c] << 8, m[0xfc37] | m[0xfc38] << 8)].append((r['LIN'], r['A']))
            d = v.memory(0, 0xffff); seen.add(d[0xfc37] | d[0xfc38] << 8); k += 1
            if d[0x33] < 10: v.write(0x33, bytes([20]))
            if k % 25 == 1: v.screenshot(g.folder / f'p{start}-{k//25:02d}.png')
        hits = {n: v.checkpoint_info(i)['hits'] for n, i in c.items() if n in ('frames', 'split', 'copies')}
        for (pc, vec, cb), rows in bad.items():
            print('   STOP %s vector %04x callback %04x' % (pc, vec, cb), len(rows), rows[:5])
        d = v.memory(0, 0xffff)
        print(machine, level, 'start', start, hits, 'level now', d[0xcfe9]+1, 'part', d[2], 'callbacks', ' '.join('%04x' % x for x in sorted(seen)), flush=True)


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), *sys.argv[4:])
