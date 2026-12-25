"""Level 4, moving platform: the level goes on for every arrival time: test_level4.py pal|ntsc"""
import sys,random; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / 'tools'))
from session import *
m=sys.argv[1]; g=vice('plat-'+m,m); g.machine=m; rnd=random.Random(1)
with g.v as v:
    to_game(g,4); assert g.fire_until(LEVEL_SCREEN,60) and g.fire_until(PLAY,80)
    g.tap('F3'); g.s.device(37); fr=0
    while not (g.byte(2)==3 and v.memory(0xfc37,0xfc38)==b'\x0e\x1e'):
        act=rnd.choice([8,8,8,9,8]) if not g.byte(0xc) else rnd.choice([8,4,0,1,9,5,0,2])
        for i in range(rnd.choice([10,20,40])):
            if i%3==0: v.joystick(1,255^(act|(16 if (i//3)%2 else 0)))
            g.frames(1); fr+=1
            if g.byte(2)==3 and v.memory(0xfc37,0xfc38)==b'\x0e\x1e': break
        assert fr<9000
    v.snapshot(g.folder/'p3.vsf')
    for wait in (0,10,20,30,40,50,60,70,80,90,100,110,120,130,140,150):
        v.restore(g.folder/'p3.vsf'); g.s.device(37); v.joystick(1,255)
        if wait: g.frames(wait)
        v.joystick(1,255^8); n=0
        while g.byte(0xc)!=136 and n<400: g.frames(5); n+=5
        v.joystick(1,255); done=0
        for k in range(700):                    # it turns every 160 pictures and waits until the enemies are gone
            g.frames(1)
            if g.byte(2)!=3: done=k; break
        g.check(f'platform leaves, waited {wait}', done > 0, done)
ok = all(c['passed'] for c in g.checks); print('RESULT level 4 platform', m, 'PASS' if ok else 'FAIL'); sys.exit(not ok)
