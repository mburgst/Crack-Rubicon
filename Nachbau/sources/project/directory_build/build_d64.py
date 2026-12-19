#!/usr/bin/env python3
"""Build a conventional 35-track or explicitly extended 40-track D64.

This file-system utility does not unpack, repair, patch, or alter file contents.
Every selected non-empty file gets a closed, visible directory entry. Track 18 is reserved
for BAM/directory, leaving 664 or 749 data sectors respectively. A 40-track
image uses SpeedDOS-style BAM entries at $C0 for tracks 36--40; it is not a
standard 35-track image. Reads back every file,
checks BAM allocation and block counts, and can also use VICE c1541 as an
independent reader. Packed streams should be marked SEQ unless a real PRG
load-address header is present and intended.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile

SECTORS = {t: 21 if t <= 17 else 19 if t <= 24 else 18 if t <= 30 else 17
           for t in range(1, 41)}
TRACK_START = {t: sum(SECTORS[x] for x in range(1, t)) * 256 for t in SECTORS}
IMAGE_BYTES = 174848
DATA_BLOCKS = 664
GEOMETRIES = {35: (174848, 664), 40: (196608, 749)}
FILE_TYPES = {'SEQ': 1, 'PRG': 2, 'USR': 3}
SAFE_NAME = re.compile(r'[A-Z0-9 _.-]{1,16}\Z')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def address(track, sector):
    if track not in SECTORS or not 0 <= sector < SECTORS[track]:
        raise ValueError(f'Invalid disk address T{track}/S{sector}')
    return TRACK_START[track] + 256 * sector


def read_sector(image, track, sector):
    start = address(track, sector)
    if start + 256 > len(image):
        raise ValueError(f'Disk address outside image: T{track}/S{sector}')
    return image[start:start + 256]


def bam_entry_offset(track):
    return 4 * track if track <= 35 else 0xc0 + 4 * (track - 36)


def name_bytes(value):
    if not isinstance(value, str) or not SAFE_NAME.fullmatch(value):
        raise ValueError(f'Use 1..16 uppercase ASCII filename characters: {value!r}')
    if not value.strip():
        raise ValueError('Blank filename is not permitted')
    return value.encode('ascii').ljust(16, b'\xa0')


def load_selection(path):
    path = Path(path).resolve()
    manifest = json.loads(path.read_text())
    name_bytes(manifest['disk_name'])
    disk_id = manifest.get('disk_id', '00')
    if not re.fullmatch(r'[A-Z0-9]{2}', disk_id):
        raise ValueError('disk_id must contain two uppercase letters/digits')
    if not isinstance(manifest.get('files'), list) or not manifest['files']:
        raise ValueError('files must be an explicit, non-empty array')
    names = set()
    selected = []
    for entry in manifest['files']:
        name = entry['name']
        name_bytes(name)
        if name in names:
            raise ValueError(f'Duplicate directory name: {name}')
        names.add(name)
        kind = entry.get('type', 'SEQ')
        if kind not in FILE_TYPES:
            raise ValueError(f'Unsupported file type: {kind}')
        source = (path.parent / entry['path']).resolve()
        data = source.read_bytes()
        if not data:
            raise ValueError(f'Empty files are unsupported; no padding will be added: {source}')
        actual_hash = digest(data)
        if entry.get('sha256') and entry['sha256'] != actual_hash:
            raise ValueError(f'Input SHA-256 mismatch: {source}')
        selected.append({'name': name, 'type': kind, 'source': str(source),
                         'data': data, 'size': len(data), 'sha256': actual_hash,
                         'blocks': max(1, (len(data) + 253) // 254)})
    if len(selected) > 144:
        raise ValueError('At most 144 visible files fit the normal 18 directory sectors')
    return manifest, selected


def allocation_order(interleave=10, tracks=35):
    if not 1 <= interleave <= 21:
        raise ValueError('Interleave must be in 1..21')
    for track, count in SECTORS.items():
        if track > tracks:
            break
        if track == 18:
            continue
        seen = set()
        sector = 0
        while len(seen) < count:
            while sector in seen:
                sector = (sector + 1) % count
            seen.add(sector)
            yield track, sector
            sector = (sector + interleave) % count


def build(manifest, selected, reserve_blocks=0, interleave=10, tracks=35):
    if tracks not in GEOMETRIES:
        raise ValueError('Select exactly 35 standard or 40 extended tracks')
    image_bytes, data_blocks = GEOMETRIES[tracks]
    blocks = sum(row['blocks'] for row in selected)
    if not 0 <= reserve_blocks <= data_blocks:
        raise ValueError(f'Reserve must be in 0..{data_blocks}')
    if blocks + reserve_blocks > data_blocks:
        raise ValueError(f'Selection needs {blocks} blocks + {reserve_blocks} reserved, '
                         f'but this {tracks}-track D64 has {data_blocks}; excess '
                         f'{blocks + reserve_blocks - data_blocks} blocks')
    image = bytearray(image_bytes)
    used = {(18, 0)}
    directory_count = max(1, math.ceil(len(selected) / 8))
    directory_sectors = [(18, s) for s in range(1, directory_count + 1)]
    used.update(directory_sectors)
    order = iter(allocation_order(interleave, tracks))
    for i, row in enumerate(selected):
        chain = [next(order) for _ in range(row['blocks'])]
        used.update(chain)
        data = row['data']
        for index, (track, sector) in enumerate(chain):
            start = address(track, sector)
            chunk = data[index * 254:(index + 1) * 254]
            if index + 1 < len(chain):
                image[start:start + 2] = bytes(chain[index + 1])
            else:
                image[start:start + 2] = bytes((0, len(chunk) + 1))
            image[start + 2:start + 2 + len(chunk)] = chunk
        directory = address(*directory_sectors[i // 8])
        entry = directory + (i % 8) * 32
        image[entry + 2] = 0x80 | FILE_TYPES[row['type']]
        image[entry + 3:entry + 5] = bytes(chain[0])
        image[entry + 5:entry + 21] = name_bytes(row['name'])
        image[entry + 30:entry + 32] = row['blocks'].to_bytes(2, 'little')
    for i, loc in enumerate(directory_sectors):
        start = address(*loc)
        following = directory_sectors[i + 1] if i + 1 < len(directory_sectors) else (0, 255)
        image[start:start + 2] = bytes(following)
    bam = address(18, 0)
    image[bam:bam + 4] = bytes((18, 1, 0x41, 0))
    for track, count in SECTORS.items():
        if track > tracks:
            break
        free = [sector for sector in range(count) if (track, sector) not in used]
        offset = bam + bam_entry_offset(track)
        image[offset] = len(free)
        bitmap = sum(1 << sector for sector in free)
        image[offset + 1:offset + 4] = bitmap.to_bytes(3, 'little')
    image[bam + 0x90:bam + 0xa0] = name_bytes(manifest['disk_name'])
    image[bam + 0xa0:bam + 0xab] = b'\xa0\xa0' + manifest.get('disk_id', '00').encode() + b'\xa02A\xa0\xa0\xa0\xa0'
    return bytes(image)


def inspect(image):
    """Read directory and files from disk bytes; verify allocation independently."""
    tracks = next((t for t, (size, _) in GEOMETRIES.items() if size == len(image)), None)
    if tracks is None:
        raise ValueError('Expected a plain 35-track or 40-track D64 without an error map')
    data_blocks = GEOMETRIES[tracks][1]
    bam = read_sector(image, 18, 0)
    if bam[:3] != bytes((18, 1, 0x41)):
        raise ValueError('Unexpected BAM/first-directory header')
    bam_used = set()
    free_data_blocks = 0
    for track, count in SECTORS.items():
        if track > tracks:
            break
        offset = bam_entry_offset(track)
        bits = int.from_bytes(bam[offset + 1:offset + 4], 'little')
        if bits >> count:
            raise ValueError(f'BAM has nonexistent free sectors on track {track}')
        if bits.bit_count() != bam[offset]:
            raise ValueError(f'BAM free count/bitmap disagree on track {track}')
        for sector in range(count):
            if not bits & (1 << sector):
                bam_used.add((track, sector))
        if track != 18:
            free_data_blocks += bits.bit_count()
    seen = {(18, 0)}
    loc = (bam[0], bam[1])
    files = []
    while loc[0]:
        if loc[0] != 18 or loc in seen:
            raise ValueError('Directory outside track 18 or cyclic')
        seen.add(loc)
        directory = read_sector(image, *loc)
        for entry in range(8):
            row = directory[entry * 32:(entry + 1) * 32]
            if not row[2]:
                continue
            if not row[2] & 0x80 or row[2] & 0x0f not in FILE_TYPES.values():
                raise ValueError('Non-closed or unsupported visible file type')
            file_loc = tuple(row[3:5])
            data = bytearray()
            chain = []
            while file_loc[0]:
                if file_loc in seen or file_loc[0] == 18:
                    raise ValueError('Crosslinked/cyclic file, or data on directory track')
                seen.add(file_loc)
                chain.append(file_loc)
                sector = read_sector(image, *file_loc)
                if sector[0]:
                    data.extend(sector[2:])
                else:
                    if not 1 <= sector[1] <= 255:
                        raise ValueError('Invalid final-sector byte count')
                    data.extend(sector[2:sector[1] + 1])
                file_loc = tuple(sector[:2])
            block_count = int.from_bytes(row[30:32], 'little')
            if not chain or block_count != len(chain):
                raise ValueError('Directory block count does not match actual file chain')
            decoded_name = row[5:21].rstrip(b'\xa0').decode('ascii')
            name_bytes(decoded_name)
            if any(x['name'] == decoded_name for x in files):
                raise ValueError('Duplicate visible directory name')
            files.append({'name': decoded_name,
                          'type': next(k for k, v in FILE_TYPES.items() if v == row[2] & 0x0f),
                          'blocks': block_count, 'size': len(data),
                          'sha256': digest(data), 'data': bytes(data),
                          'start': list(chain[0])})
        loc = tuple(directory[:2])
    if seen != bam_used:
        raise ValueError(f'BAM differs from referenced allocation: extra={len(bam_used-seen)}, '
                         f'unmarked={len(seen-bam_used)}')
    if sum(f['blocks'] for f in files) + free_data_blocks != data_blocks:
        raise ValueError(f'Data-block accounting does not total {data_blocks}')
    return files, free_data_blocks


def verify_selection(image, selected):
    files, free = inspect(image)
    if len(files) != len(selected):
        raise ValueError('Unexpected visible file count')
    for actual, expected in zip(files, selected):
        for key in ('name', 'type', 'blocks', 'size', 'sha256', 'data'):
            if actual[key] != expected[key]:
                raise ValueError(f'Disk readback mismatch: {expected["name"]}: {key}')
    return files, free


def c1541_verify(executable, image_path, selected):
    logs = []
    with tempfile.TemporaryDirectory(prefix='d64_readback_') as temporary:
        arguments = [str(executable), '-attach', str(image_path), '-list']
        outputs = []
        for i, row in enumerate(selected):
            target = Path(temporary) / f'file_{i:03d}.bin'
            # c1541 converts host lowercase letters to unshifted PETSCII A-Z.
            # Our restricted names are stored as those PETSCII bytes directly.
            source_name = row['name'].lower() + ',' + row['type'][0].lower()
            arguments.extend(['-read', source_name, str(target)])
            outputs.append(target)
        result = subprocess.run(arguments, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        logs.append({'argv': arguments, 'returncode': result.returncode, 'output': result.stdout})
        if result.returncode:
            raise RuntimeError(f'c1541 failed: {result.stdout}')
        for row, target in zip(selected, outputs):
            if not target.is_file() or target.read_bytes() != row['data']:
                raise ValueError(f'Independent c1541 readback differs for {row["name"]}')
    return logs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('selection', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--reserve-blocks', type=int, default=0)
    parser.add_argument('--interleave', type=int, default=10)
    parser.add_argument('--tracks', type=int, choices=(35, 40), default=35,
                        help='40 explicitly selects a nonstandard extended image with SpeedDOS BAM')
    parser.add_argument('--c1541', type=Path, help='Optional independent VICE c1541 reader')
    parser.add_argument('--force', action='store_true')
    args = parser.parse_args()
    manifest, selected = load_selection(args.selection)
    image = build(manifest, selected, args.reserve_blocks, args.interleave, args.tracks)
    files, free = verify_selection(image, selected)
    output = args.output.resolve()
    if output.exists() and not args.force:
        raise SystemExit(f'Output exists; choose another path or explicitly use --force: {output}')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(image)
    external = c1541_verify(args.c1541, output, selected) if args.c1541 else None
    report = {'scope': manifest.get('scope', 'Explicit files only; no program executability claim'),
              'selection': str(args.selection.resolve()), 'image': str(output),
              'image_size': len(image), 'image_sha256': digest(image),
              'tracks': args.tracks, 'standard_35_track_image': args.tracks == 35,
              'bam_extension': 'SpeedDOS, T18/S0 offset $C0, five 4-byte entries' if args.tracks == 40 else None,
              'total_data_blocks': GEOMETRIES[args.tracks][1],
              'directory_files': len(files), 'unique_contents': len({f['sha256'] for f in files}),
              'total_file_bytes': sum(f['size'] for f in files),
              'used_data_blocks': GEOMETRIES[args.tracks][1] - free, 'free_data_blocks': free,
              'future_reserve_blocks': args.reserve_blocks,
              'free_after_future_reserve': free - args.reserve_blocks,
              'readback_all_bytes_equal': True, 'bam_and_chains_valid': True,
              'c1541_all_bytes_equal': bool(external), 'c1541_log': external,
              'files': [{k: v for k, v in f.items() if k != 'data'} for f in files]}
    output.with_suffix('.json').write_text(json.dumps(report, indent=2) + '\n')
    listing = '\n'.join(f'{f["blocks"]:3d} "{f["name"]}" {f["type"]}' for f in files)
    output.with_suffix('.dir.txt').write_text(f'0 "{manifest["disk_name"]}" {manifest.get("disk_id", "00")} 2A\n{listing}\n{free} BLOCKS FREE.\n')
    print(json.dumps({k: report[k] for k in ('image', 'directory_files', 'unique_contents',
          'total_file_bytes', 'used_data_blocks', 'free_data_blocks',
          'readback_all_bytes_equal', 'c1541_all_bytes_equal')}, indent=2))


if __name__ == '__main__':
    main()
