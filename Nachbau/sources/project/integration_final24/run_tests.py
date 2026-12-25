"""All build 24 checks, five VICE at a time."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import subprocess, sys
MACHINES = sys.argv[1:] or ['pal', 'ntsc']
JOBS = [(s, *a, m) for m in MACHINES for s, *a in
        [('test_build24.py', 'menu'), ('test_build24.py', 'off'), ('test_docs.py',), ('test_ending.py',), ('test_highscores.py', 'd81'), ('test_highscores.py', 'd64')] +
        [('test_build24.py', k, str(n)) for n in range(1, 6) for k in ('d81', 'd64')]]
JOBS += [('test_devices.py',)]
JOBS += [('test_level4.py', m) for m in MACHINES]
JOBS += [('test_ending.py', m, 'clean') for m in MACHINES] + [('test_protected.py', m, k) for m in MACHINES for k in ('d81', 'd64')]


def job(a):
    r = subprocess.run([sys.executable, str(Path(__file__).with_name(a[0])), *a[1:]], capture_output=True, text=True)
    return r.returncode, r.stdout + (r.stderr[-600:] if r.returncode else '')


with ThreadPoolExecutor(5) as pool:
    bad = 0
    for run in as_completed([pool.submit(job, j) for j in JOBS]):
        code, out = run.result(); print(out, flush=True); bad += code != 0
print('ALL PASS' if not bad else f'{bad} of {len(JOBS)} FAILED'); sys.exit(bool(bad))
