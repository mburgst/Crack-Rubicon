"""Drives the trainer menu in hidden VICE with real CIA keys and the joystick.

Each menu frame must finish its screen writes outside raster lines 51..250.
"""
import struct, sys
from paths import KIT
sys.path.insert(0, str(KIT / 'tests'))
from keyboard_matrix import set_keys  # noqa: E402


class Session:
    def __init__(self, v, l, folder):
        self.v, self.l, self.folder = v, l, folder
        self.after_draw = l['tm_frame'] + 6
        self.rasters = []

    def frame(self, n=1):
        for _ in range(n):
            self.v.resume_until(self.after_draw, timeout=30)
            io = self.v.memory(0xd011, 0xd012, 'io')
            line = ((io[0] & 0x80) << 1) | io[1]
            assert io[0] & 0x10, 'display blanked inside the menu'
            assert not 51 <= line <= 250, f'screen write reached raster {line}'
            self.rasters.append(line)

    def values(self):
        return list(self.v.memory(self.l['tm_values'], self.l['tm_values'] + 2))

    def sel(self):
        return self.v.memory(self.l['sel'], self.l['sel'])[0]

    def key(self, name, exits=False):
        set_keys(self.v, self.folder / 'kbd', [name])
        if exits:
            self.v.resume_until(self.l['tm_exit'], timeout=30)
            set_keys(self.v, self.folder / 'kbd', [])
            return
        self.frame(2)
        set_keys(self.v, self.folder / 'kbd', [])
        self.frame(10)

    def device(self, ident):
        name = b'JoyPort2Device'
        self.v.request(0x52, bytes([1, len(name)]) + name + b'\4' + struct.pack('<I', ident))

    def joy(self, bits, exits=False):
        self.device(37)
        self.v.joystick(1, 255 ^ bits)
        if exits:
            self.v.resume_until(self.l['tm_exit'], timeout=30)
            self.v.joystick(1, 255)
            self.device(0)
            return
        self.frame(2)
        self.v.joystick(1, 255)
        self.device(0)
        self.frame(10)
