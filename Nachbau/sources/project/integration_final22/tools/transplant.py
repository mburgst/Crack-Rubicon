"""transplant.py checkpoint.vsf level seconds [pal]   real play states on NTSC

Takes a saved PAL state of the complete build 17 playthrough, moves RAM, colour RAM, VIC registers
and CPU registers into an NTSC machine that runs the same level of build 22, keeps the build 22
code, and then plays on at random with the counters of longrun.py. Both machines are stopped at
the start of the $f1 interrupt.
"""
import collections, random, struct, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from session import *
CONTROL_ARGS, sys.argv = sys.argv, sys.argv[:1]
from longrun import conditional, play               # noqa: E402
SNAPS = HERE.parents[3] / 'Nachweise/workspace/rubicon_project/integration_final17/playthrough17_native'
OVERLAY = {2: (0x1642, 'B2-0'), 3: (0x15ed, 'C2-0'), 4: (0x16f7, 'D2-0'), 5: (0x1823, 'E2-0'), 1: (0x156e, 'A2-0')}


def patched_ranges(level):
    """Addresses where build 22 differs from build 17 in the files that are in memory."""
    out = [(0x0120, 0x03ba), (0x12fb, OVERLAY[level][0])] + [(0xe7d2, 0xe7d5)] * (level == 5)
    for name in ('02-3', '05-1', OVERLAY[level][1]):
        a, b = (BUILD / f'{name}_17.prg').read_bytes(), (BUILD / f'{name}.prg').read_bytes()
        start = a[0] | a[1] << 8
        if b[0] | b[1] << 8 != start: b = a[:2] + b[2 + start - (b[0] | b[1] << 8):]
        for i in range(2, min(len(a), len(b))):
            if a[i] != b[i] and start + i - 2 < 0x12fb or a[i:i+1] != b[i:i+1] and name == OVERLAY[level][1]:
                out.append((start + i - 2, start + i - 1))
    return out


def main(snap, level, seconds, machine='ntsc'):
    level, seconds = int(level), int(seconds)
    src = vice(f'src-{snap}-{machine}', 'pal')
    with src.v as v:
        v.autostart(src.disk); v.resume_until(0xe5cd, timeout=60); v.restore(SNAPS / (snap + '.vsf'))
        v.resume_until(0x07c9, timeout=20)
        regs, ram = v.registers(), bytearray(v.memory(0, 0xffff))
        color, vic = v.memory(0xd800, 0xdbff, 'io'), v.memory(0xd000, 0xd02e, 'io'); port = v.memory(0, 1, 'cpu')
    assert ram[0xcfe9] == level-1, ram[0xcfe9]+1
    g = vice(f'move-{snap}-{machine}', machine); rnd = random.Random(7)
    with g.v as v:
        play(g, level); v.resume_until(0x07c9, timeout=20)
        own = v.memory(0, 0xffff)
        for a, b in patched_ranges(level): ram[a:b] = own[a:b]
        if level == 5 and ram[0xd0] == 0xa0 and ram[0xd2:0xd5] == b'\xa9\xff\x99': ram[0xd2:0xd5] = own[0xe7d2:0xe7d5]
        ram[HOT['invulnerable_flag']] = 1
        v.write(2, ram[2:]); v.write(0xd800, color, 'io'); v.write(0xd020, vic[0x20:], 'io'); v.write(0xd010, vic[0x10:0x11], 'io')
        v.write(0xd015, vic[0x15:0x19], 'io'); v.write(0xd01b, vic[0x1b:0x1e], 'io')
        v.set_registers(**{k: regs[k] for k in ('A', 'X', 'Y', 'SP')})
        g.s.device(37)
        c = {conditional(v, HOT['frame_guard'], '(RL >= $5f) && (RL < $f1)', True): 'late60', conditional(v, 0x0795, '(RL >= A) && (A != $60)', True): 'late',
             conditional(v, 0x0572, '@ram:$0004 != $00', True): 'flip'}
        frames = v.checkpoint(0x07c9, stop=False)
        end, seen, k, bad = time.monotonic()+seconds, [], 0, collections.defaultdict(list)
        while time.monotonic() < end:
            v.joystick(1, 255 ^ rnd.choice([8, 8, 9, 24, 24, 25, 16, 4, 20, 2, 0]))
            stop = time.monotonic() + .12
            while (left := stop - time.monotonic()) > 0:
                v.events.clear(); v.request(0xaa); time.sleep(left); r = v.registers()
                for e, b in v.events:
                    if e == 0x11 and b[4] and struct.unpack_from('<I', b)[0] in c:
                        m = v.memory(0, 0xffff)
                        bad[(c[struct.unpack_from('<I', b)[0]], m[0xfc37] | m[0xfc38] << 8)].append(r['LIN'])
            d = v.memory(0, 0xffff); k += 1
            cb = '%d/%d:%04x' % (d[0xcfe9]+1, d[2], d[0xfc37] | d[0xfc38] << 8)
            if cb not in seen: seen.append(cb)
            if d[0x33] < 10: v.write(0x33, bytes([20]))
            if k % 20 == 1: v.screenshot(g.folder / f'{k//20:02d}.png')
        print(snap.ljust(34), machine, v.checkpoint_info(frames)['hits'], 'frames', {k: (len(x), x[:6]) for k, x in bad.items()} or 'clean', *seen, flush=True)


if __name__ == '__main__':
    main(*CONTROL_ARGS[1:])
