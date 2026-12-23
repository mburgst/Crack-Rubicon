"""All build 20 checks, three VICE at a time."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess, sys
JOBS = [('menu', 'pal'), ('menu', 'ntsc')] + [(k, str(n)) for n in range(1, 6) for k in ('d81', 'd64')]


def job(a):
    r = subprocess.run([sys.executable, str(Path(__file__).with_name('test_build20.py')), *a], capture_output=True, text=True)
    return r.returncode, r.stdout + (r.stderr[-600:] if r.returncode else '')


with ThreadPoolExecutor(3) as pool:
    bad = 0
    for code, out in pool.map(job, JOBS):
        print(out, flush=True); bad += code != 0
print('ALL PASS' if not bad else f'{bad} FAILED'); sys.exit(bool(bad))
