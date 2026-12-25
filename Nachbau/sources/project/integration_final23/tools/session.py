"""Shared start-up for build 23 probes: menu -> game on a 1581 image, hidden VICE."""
from pathlib import Path
import shutil, sys
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import test_build23 as t                            # noqa: E402
from test_build23 import Game, Session, HiddenViceBinary, VICE, HOT, PLAY, LEVEL_SCREEN, BUILD, set_keys, labels  # noqa: E402,F401
WORK = BUILD / 'probe'


def vice(name, machine, image=None):
    g = Game.__new__(Game)
    g.checks, g.name, g.folder, g.machine = [], name, WORK / name, machine
    g.folder.mkdir(parents=True, exist_ok=True)
    disk = g.folder / 'disk.d81'
    shutil.copyfile(image or BUILD / 'Rubicon_Build23_1581.d81', disk)
    g.disk = disk
    g.v = HiddenViceBinary(VICE, g.folder / 'vice.log', machine=machine, warp=True, extra_cli=[
        '-drive8type', '1581', '-drive8truedrive', '+autostart-handle-tde', '-8', str(disk)])
    return g


def to_game(g, level=1, keys=(), trainers=True):
    """Boot, choose the start level, start; stops when the start program hands over."""
    l = labels(); v = g.v
    v.autostart(g.disk); v.resume_until(l['tm_frame'], timeout=60)
    s = g.s = Session(v, l, g.folder); s.device(0); s.frame(25)
    if trainers: s.key('T')
    for _ in range(level-1): s.key('4')
    for k in keys: s.key(k)
    s.key('RETURN', exits=True)
    v.resume_until(l['copy_done'], timeout=60)


def attach(g):
    g.s = Session(g.v, labels(), g.folder); g.s.device(0)


def raster(v):
    a = v.memory(0xd011, 0xd012, 'io')
    return (a[0] & 128) << 1 | a[1]
