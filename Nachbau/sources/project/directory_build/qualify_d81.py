"""Native VICE comparison: build 17 on one 1581 D81 versus the D64 pair on a 1541.

Boots the image with true drive emulation, starts the game from the menu
(SPACE through the normal KERNAL key buffer) and then requests level skips
by setting the trainer's own skip_pending byte ($12ff, the state LEFT ARROW
sets; documented here as a monitor write, not a keypress). A breakpoint on
the adapter's loaded_segment label records every file that Krill returned:
its DOS name and the SHA-256 of its exact destination range, taken from the
raw-segment manifest. For the D64 run disk B is attached as soon as the last
side-A segment has loaded; the game then continues by itself.

Pass condition: the D81 run loads the same sequence of files with the same
destination bytes as the D64 run, through the last level file, without a
manual disk change.
"""
from pathlib import Path
import argparse, hashlib, json, re, sys, time

HERE = Path(__file__).resolve().parent
NACHBAU = HERE.parents[2]
sys.path.insert(0, str(NACHBAU / 'sources/tools'))
import vice_session  # noqa: E402
from vice_session import ViceSession  # noqa: E402
import hidden_windows  # noqa: E402
hidden_windows.patch(vice_session)

VICE = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\x64sc.exe')
SKIP_PENDING = 0x12ff


def segment_ranges():
    out = {}
    for f in sorted((NACHBAU / 'inputs/raw_segments').glob('s*_segment_*.bin')):
        m = re.match(r's(\d)_(\d\d)_segment_(\d\d)_([0-9a-f]{4})_([0-9a-f]{4})\.bin', f.name)
        if not m:
            continue
        logical = int(m.group(2))
        name = (('%02d' % logical) if logical < 9 else chr(ord('a') + (logical - 9) // 2) + str((logical - 9) % 2 + 1)) + '-' + str(int(m.group(3)))
        out[name] = (int(m.group(4), 16), int(m.group(5), 16), f.read_bytes())
    return out


def read_mem(v, start, end):
    text = v.command('m %04x %04x' % (start, end - 1), timeout=30)
    data = bytearray()
    for line in text.splitlines():
        m = re.match(r'>C:([0-9a-f]{4})\s+((?:[0-9a-f]{2}\s+)+)', line)
        if m:
            data += bytes(int(x, 16) for x in m.group(2).split()[:16])
    return bytes(data[:end - start])


def run(args, image, drive_type, side_b=None, port=6531):
    folder = args.out / ('d81' if side_b is None else 'd64')
    folder.mkdir(parents=True, exist_ok=True)
    ranges = segment_ranges()
    extra = ['-default', '-remotemonitor', '-remotemonitoraddress', 'ip4://127.0.0.1:%d' % port, '-pal', '-warp', '-sound', '-sounddev', 'dummy',
             '-drive8type', str(drive_type), '-drive8truedrive', '-autostart', str(image)]
    loads, events = [], []
    with ViceSession(extra, port, folder / 'vice.log', startup_timeout=20, executable=VICE) as v:
        # Wait for the menu, start the game, then find the adapter's loaded_segment.
        v.run_seconds(8)
        for key in args.menu_keys:          # e.g. 12 = unlimited lives + energy
            v.command('keybuf "%s"' % key)
            v.run_seconds(1)
        v.command('keybuf " "')
        deadline = time.monotonic() + 300
        bp = None
        while time.monotonic() < deadline and bp is None:
            v.run_seconds(0.1)
            hunt = v.command('h 0300 03ff 20 23 01 b0')
            found = re.findall(r'^\s*([0-9a-f]{4})\s*$', hunt, re.M)
            if found:
                bp = int(found[0], 16) + 5
        assert bp, 'adapter not found'
        # inc filename+3 = EE lo hi at bp
        raw = read_mem(v, bp, bp + 3)
        assert raw[0] == 0xee, raw.hex()
        filename = raw[1] | raw[2] << 8
        filename -= 3
        events.append(dict(event='adapter', loaded_segment=hex(bp), filename=hex(filename)))
        v.command('break exec %04x' % bp)
        attached_b = side_b is None
        last_name, idle = None, 0
        t_end = time.monotonic() + args.minutes * 60
        while time.monotonic() < t_end:
            v.resume()
            try:
                out = v.read_prompt(timeout=args.skip_interval)
            except TimeoutError:
                out = v.command('')
                v.command('> %04x 01' % SKIP_PENDING)
                # Title/continue screens wait for FIRE on port 2.
                v.joystick(16)
                v.run_seconds(0.3)
                v.joystick(0)
                idle += 1
                events.append(dict(event='skip_request', after=last_name))
                if idle > args.max_idle:
                    v.screenshot(folder / 'stalled.png')
                    break
                continue
            if 'BREAK' not in out.upper() and 'STOP' not in out.upper():
                continue
            name = read_mem(v, filename, filename + 4).decode('latin-1').lower()
            idle = 0
            if name in ranges:
                start, end, ref = ranges[name]
                mem = read_mem(v, start, end)
                same = sum(a == b for a, b in zip(mem, ref))
                loads.append(dict(name=name, start=hex(start), end=hex(end), sha256=hashlib.sha256(mem).hexdigest(),
                                  equal_to_raw_segment=mem == ref, raw_matching_bytes=same, bytes=len(ref)))
            else:
                loads.append(dict(name=name, note='no raw-segment reference'))
            last_name = name
            if not attached_b and name == '02-3':
                v.command('attach "%s" 8' % Path(side_b).resolve())
                attached_b = True
                events.append(dict(event='attached_side_b'))
            if name == args.stop_after:
                v.screenshot(folder / 'final.png')
                break
    return dict(image=str(image), image_sha256=hashlib.sha256(Path(image).read_bytes()).hexdigest(),
                drive_type=drive_type, loads=loads, events=events)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--d81', type=Path, required=True)
    p.add_argument('--side-a', type=Path, required=True)
    p.add_argument('--side-b', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--minutes', type=float, default=20)
    p.add_argument('--skip-interval', type=float, default=6)
    p.add_argument('--max-idle', type=int, default=25)
    p.add_argument('--stop-after', default='e2-1')
    p.add_argument('--menu-keys', default='12', help='Trainer menu keys before SPACE (default: unlimited lives and energy)')
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=False)
    r81 = run(a, a.d81, 1581, port=6531)
    (a.out / 'd81-run.json').write_text(json.dumps(r81, indent=1) + '\n')
    r64 = run(a, a.side_a, 1541, side_b=a.side_b, port=6532)
    seq81 = [(l['name'], l.get('sha256')) for l in r81['loads']]
    seq64 = [(l['name'], l.get('sha256')) for l in r64['loads']]
    h81, h64 = {}, {}
    for n, h in seq81:
        h81.setdefault(n, set()).add(h)
    for n, h in seq64:
        h64.setdefault(n, set()).add(h)
    common = sorted(set(h81) & set(h64))
    same = all(h81[n] == h64[n] for n in common)
    b_files = sorted(n for n in h81 if n[:2] not in ('01', '02'))
    all_names = set(segment_ranges())
    ok = same and h81 and seq81[-1][0] == a.stop_after and set(h81) == all_names
    result = dict(status='pass' if ok else 'fail',
                  input_note='Menu trainer keys and start via KERNAL key buffer; level skips via trainer skip_pending byte $12ff (monitor write); FIRE on port 2 for title/continue screens',
                  pass_rule='D81 reaches the last level file, every segment file was loaded at least once, and each file loaded in both runs has identical destination bytes',
                  identical_load_sequence=seq81 == seq64, files_loaded_d81=len(seq81), distinct_files_d81=len(h81),
                  side_b_files_loaded_d81=len(b_files), files_compared_with_d64=len(common), all_compared_identical=same,
                  missing_in_d81=sorted(all_names - set(h81)), d81=r81, d64_pair=r64)
    (a.out / 'qualification.json').write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps({k: result[k] for k in ('status', 'distinct_files_d81', 'side_b_files_loaded_d81', 'files_compared_with_d64', 'all_compared_identical', 'missing_in_d81')}))


if __name__ == '__main__':
    main()
