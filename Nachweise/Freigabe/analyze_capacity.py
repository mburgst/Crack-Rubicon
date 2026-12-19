#!/usr/bin/env python3
"""Compute disk capacity from the existing exact DOS readback records."""
from pathlib import Path
import hashlib
import json

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
SOURCE = PROJECT / 'integration_final17/directory_check/result.json'
BUILD = PROJECT / 'integration_final17/build/build_result.json'
GROUPED = PROJECT / 'integration_grouped16/build/build_result.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    readback = json.loads(SOURCE.read_text())
    built = json.loads(BUILD.read_text())
    grouped = json.loads(GROUPED.read_text())
    assert readback['success'] and built['build_number'] == 17
    rows = []
    for disk in readback['disks']:
        assert disk['tracks'] == 35 and disk['bytes'] == 174848
        files = [dict(file, blocks=(file['bytes'] + 253) // 254)
                 for file in disk['files']]
        assert all(file['exact_readback'] for file in files)
        used = sum(file['blocks'] for file in files)
        assert used == built['disks'][disk['side']]['used_blocks']
        rows.append({'side': disk['side'],
                     'image_sha256': disk['image_sha256'],
                     'file_count': len(files),
                     'file_bytes': sum(file['bytes'] for file in files),
                     'used_data_blocks': used,
                     'free_data_blocks': 664 - used,
                     'files': files})
    total_bytes = sum(row['file_bytes'] for row in rows)
    total_blocks = sum(row['used_data_blocks'] for row in rows)
    result = {
        'build': 17,
        'scope': 'Arithmetic for the existing already-compressed files, not a proof that every conceivable new compression or redesign is impossible.',
        'sources': [{'path': str(path), 'sha256': sha(path)}
                    for path in (SOURCE, BUILD, GROUPED)],
        'data_bytes_per_dos_block': 254,
        'standard_35_track_data_blocks': 664,
        'standard_35_track_file_payload_capacity_bytes': 664 * 254,
        'disks': rows,
        'total_current_file_bytes': total_bytes,
        'total_current_allocated_data_blocks': total_blocks,
        'excess_allocated_blocks_over_one_disk': total_blocks - 664,
        'total_last_block_slack_bytes': total_blocks * 254 - total_bytes,
        'theoretical_blocks_for_concatenating_current_bytes_without_new_overhead': (total_bytes + 253) // 254,
        'current_file_bytes_exceed_one_disk_payload_by': total_bytes - 664 * 254,
        'rejected_grouping': {
            'observed_saved_blocks_by_side': {
                side: built['disks'][side]['used_blocks'] - grouped['disks'][side]['used_blocks']
                for side in ('A', 'B')},
            'additional_helper_bytes': {'A': 186, 'B': 163},
            'decision': 'Rejected: small net disk saving required additional copying and memory preservation; user requested substantial savings without added complexity or runtime copying.',
        },
        'retained_boot_compression': {
            'raw_bytes': 14176, 'raw_blocks': 56,
            'dali_sfx_bytes': 7444, 'dali_sfx_blocks': 30,
            'saved_blocks': 26,
        },
        'conclusion': 'The final files require two normal 35-track disks. Concatenation of these unchanged compressed bytes cannot fit one disk, even with all per-file slack removed. No grouping helpers are included in Build17.',
    }
    (HERE / 'capacity_analysis.json').write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({key: value for key, value in result.items()
                      if key not in ('disks', 'sources')}, indent=2))


if __name__ == '__main__':
    main()
