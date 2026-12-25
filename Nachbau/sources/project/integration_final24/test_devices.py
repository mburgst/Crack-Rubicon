"""Boot, first level, next level on other drives and machines: test_devices.py [name ...], all without a name.

virtual and nine: a drive that cannot run the loader, a second drive in the way; the start program must say so.
C128 (x128 -go64) was checked by hand: VICE snapshots and screenshots, which these tests need, break there.
"""
import sys,struct,socket,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess
sys.path.insert(0, str(Path(__file__).resolve().parent / 'tools'))
from session import *
# name: (video, kind, boot device, extra command line)
V={
 'd9-1581':('ntsc','d81',9,['-drive9type','1581','-drive9truedrive']),
 'd9-1541':('pal','d64',9,['-drive9type','1541','-drive9truedrive']),
 '1541II':('pal','d64',8,['-drive8type','1542']),
 '1571':('pal','d64',8,['-drive8type','1571']),
 'two-1541':('pal','d64',8,['-drive8type','1541','-drive9type','1541','-drive9truedrive']),
 'two-1581-1541':('pal','d81',8,['-drive8type','1581','-drive9type','1541','-drive9truedrive']),
 'c64c':('pal','d81',8,['-drive8type','1581','-model','c64c']),
 'c64cntsc':('ntsc','d64',8,['-drive8type','1541','-model','c64cntsc']),
 'ntscold':('ntsc','d81',8,['-drive8type','1581','-model','oldntsc']),
 'drean':('pal','d81',8,['-drive8type','1581','-model','drean']),
 'virtual':('pal','d81',8,['-drive8type','1581','-trapdevice8']),
 'nine':('pal','d81',8,['-drive8type','1581','-drive9type','1541','+drive9truedrive','-busdevice9']),
 'reu':('pal','d81',8,['-drive8type','1581','-reu']),
}
def go(name,level=1):
    m,kind,dev,cli=V[name]; g=vice('compat-'+name,m); port=6800+list(V).index(name)
    if kind=='d64':
        a,b=g.folder/'a.d64',g.folder/'b.d64'
        for p,s in((a,'A'),(b,'B')): shutil.copyfile(BUILD/f'Rubicon_Build24_Seite_{s}_35T.d64',p)
        g.disk=a
    cli=cli+(['+drive8truedrive'] if name=='virtual' else ['-drive8truedrive'] if dev==8 else [])+['+autostart-handle-tde','-remotemonitor','-remotemonitoraddress',f'ip4://127.0.0.1:{port}',f'-{dev}',str(g.disk)]
    if dev!=8: cli+=['-keybuf','load"rubicon",9,1\\x0drun\\x0d']
    g.v=HiddenViceBinary(VICE,g.folder/'vice.log',machine=m,warp=True,extra_cli=cli)
    step='boot'
    try:
        with g.v as v:
            try:
                l=labels()
                if dev==8: v.autostart(g.disk)
                v.resume_until(l['tm_frame'],timeout=100); s=g.s=Session(v,l,g.folder); s.device(0); s.frame(25)
                step='menu'; s.key('T'); 
                step='start'; s.key('RETURN',exits=True)
                if name in('virtual','nine'):
                    v.resume_until_any([l['boot_stopped'],l['copy_done']],timeout=60); assert v.registers()['PC']==l['boot_stopped']
                    g.run(200000); v.screenshot(g.folder/'message.png'); print('OK  ',name,'message shown'); return True
                v.resume_until(l['copy_done'],timeout=100)
                if kind=='d64':
                    step='swap'; g.run(20000000); v.request(0xaa); s2=socket.create_connection(('127.0.0.1',port)); 
                    for c in (f'attach "{(g.folder/"b.d64").as_posix()}" {dev}','x'): s2.sendall(c.encode()+b'\n'); time.sleep(1)
                    v.registers(); v.events.clear()
                step='level screen'; assert g.fire_until(LEVEL_SCREEN,100)
                step='play'; assert g.fire_until(PLAY,80)
                flag=g.byte(0x3b9); c=v.checkpoint(0x0795,stop=False); q=b'(A == $f1) && (RL >= $f1)'; v.request(0x22,struct.pack('<IB',c,len(q))+q)
                c2=v.checkpoint(HOT['frame_guard'],stop=False); q=b'(RL >= $5f) && (RL < $f1)'; v.request(0x22,struct.pack('<IB',c2,len(q))+q)
                g.tap('F3'); g.s.device(37); v.joystick(1,255^8); g.frames(400); v.joystick(1,255); g.s.device(0); lost=[v.checkpoint_info(i)['hits'] for i in (c,c2)]; v.screenshot(g.folder/'play.png')
                step='next level'; set_keys(v,g.folder/'kbd',['ARROWLEFT']); v.resume_until(0x0e43,timeout=60); set_keys(v,g.folder/'kbd',[])
                assert g.fire_until(PLAY,160); g.frames(30); v.screenshot(g.folder/'next.png')
                print('OK  ',name,'flags %02x'%flag,'lost/late',lost,flush=True); return lost[0]==0
            except Exception as e:
                try: v.request(0xaa); r=v.registers(); v.screenshot(g.folder/'fail.png')
                except Exception: r=None
                print('FAIL',name,'at',step,type(e).__name__,str(e)[:100],r,flush=True)
    except Exception as e: print('FAIL',name,'at',step,type(e).__name__,str(e)[:200],flush=True)
if len(sys.argv)==2: sys.exit(not go(sys.argv[1]))
with ThreadPoolExecutor(4) as pool:
    bad=sum(pool.map(lambda n: subprocess.run([sys.executable,__file__,n]).returncode!=0, sys.argv[1:] or V))
print('RESULT devices','PASS' if not bad else f'{bad} FAIL'); sys.exit(bool(bad))
