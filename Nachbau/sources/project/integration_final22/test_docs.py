"""Hidden-VICE check of DOCS as a program of its own, turned by the port 2 stick: test_docs.py pal|ntsc"""
import struct, sys
import test_build22 as t
from pathlib import Path

machine = sys.argv[1]
folder = t.BUILD / 'test' / ('docs-' + machine); folder.mkdir(parents=True, exist_ok=True)
with t.HiddenViceBinary(t.VICE, folder / 'vice.log', machine=machine, extra_cli=[
        '-drive8type', '1541', '-drive8truedrive', '+autostart-handle-tde', '-8', str(t.BUILD / 'Rubicon_Build22_Seite_A_35T.d64')]) as v:
    def device(ident):
        n = b'JoyPort2Device'; v.request(0x52, bytes([1, len(n)]) + n + b'\4' + struct.pack('<I', ident))

    def page():
        for _ in range(12): v.run_instructions(20000)
        return chr(v.memory(0x400 + 40 + 36, 0x400 + 40 + 36)[0])
    v.resume_until(0xa474, timeout=60); v.key_buffer(b'LOAD"DOCS",8,1\r'); v.resume_until(0xa52a, timeout=120)
    device(0); v.key_buffer(b'RUN\r'); v.resume_until(0x4000, timeout=60)
    seen = [page()]
    device(37)
    for bits in (8, 8, 4, 4, 4):
        v.joystick(1, 255 ^ bits); a = page(); b = page(); v.joystick(1, 255); page(); seen.append(a if a == b else 'x')
    v.screenshot(folder / 'last.png')
    v.joystick(1, 255 ^ 16); page(); v.joystick(1, 255); v.resume_until(0xa474, timeout=60)
    ok = seen == list('123217')
    print('RESULT docs', machine, 'PASS' if ok else 'FAIL', seen, '- fire returned to BASIC')
sys.exit(not ok)
