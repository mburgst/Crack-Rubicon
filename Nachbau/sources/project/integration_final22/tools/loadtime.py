"""loadtime.py pal|ntsc image.d81 ...   seconds for the level 1 data (file group A1), 1581, from the CIA clock"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from session import *


def tod(v):
    v.memory(0xdc0b, 0xdc0b, 'io'); b = v.memory(0xdc08, 0xdc0b, 'io')
    n = lambda x: (x >> 4) * 10 + (x & 15)
    return n(b[2] & 0x7f) * 60 + n(b[1] & 0x7f) + (b[0] & 15) / 10


machine = sys.argv[1]
for image in sys.argv[2:]:
    g = vice(f'time-{machine}-{Path(image).stem}', machine, image)
    with g.v as v:
        v.autostart(g.disk); g.s = Session(v, labels(), g.folder); v.resume_until(0xe5cd, timeout=60); g.run(9000000)
        set_keys(v, g.folder / 'kbd', ['RETURN']); g.run(200000); set_keys(v, g.folder / 'kbd', []); g.s.device(37)
        c = v.checkpoint(0x18a8, 0x18af, stop=False)
        for n in range(300):
            v.joystick(1, 255 ^ 16*(n & 1)); g.run(100000)
            if n > 60 and v.memory(0x18b8, 0x18ba) == b'\x20\x20\x01' and v.memory(0x1800, 0x1801) != b'\x08\xd0': break
        v.write(0xdc0f, b'\0', 'io'); v.write(0xdc0b, b'\0', 'io'); v.write(0xdc0a, b'\0', 'io'); v.write(0xdc09, b'\0', 'io'); v.write(0xdc08, b'\0', 'io')
        v.resume_until(0x18b8, timeout=60); a = tod(v); v.resume_until(0x18bb, timeout=60); print(Path(image).name, machine, round(tod(v) - a, 1), 's', flush=True)
