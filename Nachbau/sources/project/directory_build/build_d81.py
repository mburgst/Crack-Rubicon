"""Repack both build 17 D64 sides into one 1581 D81 image (no disk change).

Every DOS file of side A and side B is copied unchanged, in directory order
(A first, then B). The result is verified by walking the D81 directory and
every block chain and comparing each file byte for byte with the D64 source.
Krill r194 in build 17 keeps native 1581 support (ONLY_1541_AND_COMPATIBLE 0),
and the automatic side change only waits for the next requested file, so on a
single image the game continues without a prompt-driven swap.
"""
from pathlib import Path
import argparse, hashlib, json, subprocess, tempfile

C1541 = Path(r'C:\C64\Tools\GTK3VICE-3.10-win64\bin\c1541.exe')


def d64_files(image):
    data = image.read_bytes()
    assert len(data) == 174848, image
    offs = [0]
    for t in range(1, 36):
        offs.append(offs[-1] + (21 if t <= 17 else 19 if t <= 24 else 18 if t <= 30 else 17))

    def sec(t, s):
        at = (offs[t - 1] + s) * 256
        return data[at:at + 256]
    return walk(sec, 18, 1)


def walk(sec, t, s):
    out, seen = [], set()
    while t:
        d = sec(t, s)
        t, s = d[0], d[1]
        for at in range(2, 256, 32):
            if (d[at] & 7) != 2:
                continue
            name = d[at + 3:at + 19].rstrip(b'\xa0')
            nt, ns = d[at + 1], d[at + 2]
            raw = bytearray()
            while nt:
                assert (nt, ns) not in seen
                seen.add((nt, ns))
                b = sec(nt, ns)
                raw += b[2:] if b[0] else b[2:b[1] + 1]
                nt, ns = b[0], b[1]
            out.append((name, bytes(raw)))
    return out


def d81_files(image):
    data = image.read_bytes()
    assert len(data) == 819200

    def sec(t, s):
        at = ((t - 1) * 40 + s) * 256
        return data[at:at + 256]
    return walk(sec, 40, 3)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--side-a', type=Path, required=True)
    p.add_argument('--side-b', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    out = a.out.resolve()
    assert not out.exists(), out
    files = d64_files(a.side_a) + d64_files(a.side_b)
    names = [n for n, _ in files]
    assert len(names) == len(set(names)), 'duplicate DOS names across sides'
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([str(C1541), '-format', 'rubicon,ru', 'd81', str(out)], check=True, capture_output=True)
        cmd = [str(C1541), '-attach', str(out)]
        for i, (name, raw) in enumerate(files):
            f = Path(tmp) / ('%02d.prg' % i)
            f.write_bytes(raw)
            cmd += ['-write', str(f), name.decode('latin-1').lower()]  # c1541 maps ASCII lower to unshifted PETSCII
        r = subprocess.run(cmd, capture_output=True)
        assert r.returncode == 0, r.stderr.decode(errors='replace')
    back = d81_files(out)
    assert back == files, 'D81 read-back differs from D64 sources'
    report = dict(status='pass',
                  scope='Exact DOS-file repack of build 17 sides A+B into one D81; game files unchanged',
                  image=out.name, sha256=hashlib.sha256(out.read_bytes()).hexdigest(),
                  side_a_sha256=hashlib.sha256(a.side_a.read_bytes()).hexdigest(),
                  side_b_sha256=hashlib.sha256(a.side_b.read_bytes()).hexdigest(),
                  file_count=len(files), all_file_chains_byte_exact=True,
                  files={n.decode('latin-1'): hashlib.sha256(r).hexdigest() for n, r in files})
    out.with_suffix('.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ('status', 'image', 'sha256', 'file_count')}, indent=2))


if __name__ == '__main__':
    main()
