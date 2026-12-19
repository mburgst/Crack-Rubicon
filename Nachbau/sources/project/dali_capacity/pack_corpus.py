#!/usr/bin/env python3
"""Reproduce Dali size measurements without executing any corpus payload.

Default: validate the existing files, hashes and recorded codec roundtrips,
then rebuild the capacity summary, nested measurement containers and explicit
DOS file selection.  --repack reruns the pinned compressor and actual 6510
codec on all segment files, whole logical containers and opaque start chunks.
This tool does not interpret initialization data or modify program code.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
DATA = PROJECT / 'decoded_segments'
PACKER = HERE / 'vendor-dali-v03/dali'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def blocks(size):
    return (size + 253) // 254


def save(name, value):
    (HERE / name).write_text(json.dumps(value, indent=2) + '\n')


def read(name):
    return json.loads((HERE / name).read_text())


def run_pack(source, output, raw, target, allow_raw=False):
    """Publish only accepted, byte-exact Dali output; delete failed output."""
    from verify_6510 import verify
    if not raw or target < 0x500 or target + len(raw) > 65536:
        raise ValueError('Input must fit the isolated codec address space')
    if len(raw) > 32768:
        # The measured largest container is 36,018 bytes and also fits.  The
        # pinned C packer has fixed 64 KiB buffers, so leave an explicit cap.
        if len(raw) > 40000:
            raise ValueError('Unmeasured input size exceeds this wrapper cap')
    if source.read_bytes() != target.to_bytes(2, 'little') + raw:
        raise ValueError(f'PRG header or payload mismatch: {source}')
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix('.pending.lz')
    temporary.unlink(missing_ok=True)
    argv = [str(PACKER), '-o', str(temporary), str(source)]
    p = subprocess.run(argv, capture_output=True, text=True)
    result = {'returncode': p.returncode, 'stdout': p.stdout,
              'stderr': p.stderr, 'argv': argv}
    if p.returncode:
        temporary.unlink(missing_ok=True)
        if not allow_raw:
            raise RuntimeError(f'Dali rejected {source}: {p.stdout}{p.stderr}')
        output.unlink(missing_ok=True)
        result.update(raw_fallback=True, file_bytes=source.stat().st_size,
                      blocks=blocks(source.stat().st_size))
        return result
    packed = temporary.read_bytes()
    try:
        roundtrip = verify(packed, raw, target)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    temporary.replace(output)
    result.update(packed_file=str(output), packed_file_bytes=len(packed),
                  packed_blocks=blocks(len(packed)), packed_sha256=digest(packed),
                  packed_load_address=int.from_bytes(packed[:2], 'little'),
                  target_address=target, dali_roundtrip=roundtrip)
    return result


def repack(manifest):
    rows = []
    whole = []
    for logical in manifest['files']:
        container = bytearray(b'RRAW\x01' + bytes([len(logical['segments'])]))
        for segment in logical['segments']:
            source = DATA / segment['filename']
            raw = source.read_bytes()
            target = segment['start']
            if digest(raw) != segment['sha256'] or len(raw) != segment['size']:
                raise ValueError(f'Source manifest mismatch: {source}')
            if target + len(raw) != segment['end_exclusive']:
                raise ValueError('Source address range mismatch')
            prg = source.with_suffix('.prg')
            out = HERE / 'packed_segments' / source.with_suffix('.lz').name
            result = run_pack(prg, out, raw, target)
            rows.append(dict(label=logical['label'], index=segment['index'],
                start=target, end_exclusive=target + len(raw), raw_size=len(raw),
                source_sha256=digest(raw), source_prg=str(prg),
                raw_file_bytes=len(raw) + 2, raw_blocks=blocks(len(raw) + 2),
                **result))
            container += target.to_bytes(2, 'little')
            container += len(raw).to_bytes(2, 'little') + raw
        folder = HERE / 'whole_logical_containers'
        folder.mkdir(exist_ok=True)
        source = folder / (logical['label'] + '.prg')
        source.write_bytes(b'\x00\x10' + container)
        result = run_pack(source, source.with_suffix('.lz'), bytes(container), 0x1000)
        whole.append(dict(label=logical['label'], segment_count=len(logical['segments']),
            raw_data_bytes=sum(x['size'] for x in logical['segments']),
            container_bytes=len(container), required_contiguous_buffer_bytes=len(container),
            returncode=result['returncode'], stdout=result['stdout'], stderr=result['stderr'],
            packed_file_bytes=result['packed_file_bytes'], packed_blocks=result['packed_blocks'],
            packed_file=result['packed_file'], sha256=result['packed_sha256'],
            roundtrip=result['dali_roundtrip']))
        print(f"Packed and codec-verified {logical['label']}", flush=True)
    save('compression-results.json', {
        'scope': 'Dali codec only; original decoding provenance and game integration are separate.',
        'source_manifest_sha256': digest((DATA / 'manifest.json').read_bytes()),
        'segments': rows, 'all_56_codec_roundtrips_passed': len(rows) == 56 and
        all(row['dali_roundtrip']['equal'] for row in rows)})
    save('whole-container-results.json', {
        'scope': 'Capacity alternative only; requires contiguous buffer and scatter integration.',
        'format': 'RRAW magic4, version1, count1; target_le16,size_le16,raw_bytes per segment; outer test PRG address $1000.',
        'logical_files': whole, 'total_blocks': sum(x['packed_blocks'] for x in whole),
        'total_bytes': sum(x['packed_file_bytes'] for x in whole),
        'max_contiguous_buffer': max(x['container_bytes'] for x in whole)})
    source = PROJECT / 'analysis_disk/loader_files/s1/index_00.bin'
    raw = source.read_bytes()
    folder = HERE / 'start_stream_measurement'
    folder.mkdir(exist_ok=True)
    chunks = []
    for index, offset in enumerate(range(0, len(raw), 32768)):
        chunk = raw[offset:offset + 32768]
        prg = folder / f'chunk_{index:02d}.prg'
        prg.write_bytes(b'\x00\x20' + chunk)
        result = run_pack(prg, prg.with_suffix('.lz'), chunk, 0x2000, allow_raw=True)
        row = dict(chunk=index, offset=offset, raw_bytes=len(chunk), raw_sha256=digest(chunk),
                   returncode=result['returncode'], output=result['stdout'] + result['stderr'])
        if result.get('raw_fallback'):
            row.update(raw_fallback=True, file_bytes=len(chunk) + 2,
                       blocks=blocks(len(chunk) + 2))
        else:
            row.update(packed_file_bytes=result['packed_file_bytes'],
                       packed_blocks=result['packed_blocks'], packed_sha256=result['packed_sha256'],
                       roundtrip=result['dali_roundtrip'])
        chunks.append(row)
    save('start-stream-results.json', {
        'source': str(source), 'source_bytes': len(raw), 'source_sha256': digest(raw),
        'scope': 'All bytes measured as opaque data, in 32 KiB chunks; no initialization semantics inferred.',
        'chunks': chunks, 'sum_payload_bytes': sum(x.get('packed_file_bytes', x.get('file_bytes', 0)) for x in chunks),
        'sum_file_blocks': sum(x.get('packed_blocks', x.get('blocks', 0)) for x in chunks),
        'roundtrip_complete': True})


def analyze(manifest):
    measured = read('compression-results.json')
    grouped = defaultdict(list)
    duplicates = defaultdict(list)
    source_by_key = {(f['label'], s['index']): s
                     for f in manifest['files'] for s in f['segments']}
    selection = []
    for row in measured['segments']:
        segment = source_by_key.pop((row['label'], row['index']))
        raw = (DATA / segment['filename']).read_bytes()
        prg = (DATA / segment['filename']).with_suffix('.prg').read_bytes()
        packed = Path(row['packed_file']).read_bytes()
        assert digest(raw) == segment['sha256'] == row['source_sha256']
        assert prg == segment['start'].to_bytes(2, 'little') + raw
        assert len(raw) == segment['size'] == row['raw_size']
        assert digest(packed) == row['packed_sha256']
        assert len(packed) == row['packed_file_bytes']
        assert blocks(len(packed)) == row['packed_blocks']
        assert row['dali_roundtrip']['equal']
        assert row['dali_roundtrip']['actual_sha256'] == digest(raw)
        assert int.from_bytes(packed[2:4], 'big') == segment['start']
        assert int.from_bytes(packed[:2], 'little') + len(packed) - 2 == segment['end_exclusive']
        grouped[row['label']].append(row)
        duplicates[digest(raw)].append(dict(label=row['label'], index=row['index']))
        selection.append({'name': row['label'].replace('_', '').upper() + f".{row['index']:02d}",
                          'type': 'PRG', 'path': str(Path(row['packed_file']).relative_to(HERE)),
                          'sha256': digest(packed)})
    assert not source_by_key
    save('segments-directory-selection.json', {
        'disk_name': 'DALI DATA ONLY', 'disk_id': 'DC',
        'scope': 'Non-booting packed data set; no game integration claim.', 'files': selection})
    for side in (1, 2):
        save(f'segments-side{side}-selection.json', {
            'disk_name': f'DALI DATA SIDE {side}', 'disk_id': f'D{side}',
            'scope': '35-track, non-booting packed data set; no game integration claim.',
            'files': [row for row in selection if row['name'].startswith(f'S{side}')]})
    nested_rows = []
    folder = HERE / 'nested_logical_containers'
    folder.mkdir(exist_ok=True)
    for label, rows in grouped.items():
        # A visible SEQ file; the nested PRGs each retain both their headers.
        container = bytearray(b'RDLZ\x01' + bytes([len(rows)]))
        for row in rows:
            packed = Path(row['packed_file']).read_bytes()
            container += b'\x01' + len(packed).to_bytes(2, 'little') + packed
        (folder / (label + '.seq')).write_bytes(container)
        nested_rows.append({'label': label, 'segment_count': len(rows),
            'packed_payload_bytes': sum(x['packed_file_bytes'] for x in rows),
            'container_bytes': len(container), 'blocks': blocks(len(container)),
            'sha256': digest(container),
            'prg_envelope_blocks': blocks(len(container) + 2)})
    save('nested-container-results.json', {
        'format': 'RDLZ magic4, version1, count1; method1 (1=Dali), length_le16, full nested Dali PRG per segment.',
        'scope': 'Byte-preserving capacity envelope only; needs a container reader.',
        'logical_files': nested_rows,
        'total_file_bytes': sum(x['container_bytes'] for x in nested_rows),
        'total_blocks': sum(x['blocks'] for x in nested_rows),
        'total_prg_envelope_blocks': sum(x['prg_envelope_blocks'] for x in nested_rows)})
    whole = read('whole-container-results.json')
    for row in whole['logical_files']:
        packed = Path(row['packed_file']).read_bytes()
        assert digest(packed) == row['sha256']
        assert len(packed) == row['packed_file_bytes']
        assert row['roundtrip']['equal']
    start = read('start-stream-results.json')
    source = Path(start['source']).read_bytes()
    assert len(source) == start['source_bytes'] and digest(source) == start['source_sha256']
    rebuilt = bytearray()
    for row in start['chunks']:
        prg = (HERE / 'start_stream_measurement' / f"chunk_{row['chunk']:02d}.prg").read_bytes()
        raw = prg[2:]
        assert digest(raw) == row['raw_sha256'] and len(raw) == row['raw_bytes']
        assert row['offset'] == len(rebuilt)
        rebuilt.extend(raw)
        if not row.get('raw_fallback'):
            packed = (HERE / 'start_stream_measurement' / f"chunk_{row['chunk']:02d}.lz").read_bytes()
            assert digest(packed) == row['packed_sha256']
            assert row['roundtrip']['equal'] and row['roundtrip']['actual_sha256'] == digest(raw)
    assert bytes(rebuilt) == source
    totals = {key: sum(row[key] for row in measured['segments']) for key in
              ['raw_size', 'raw_file_bytes', 'raw_blocks', 'packed_file_bytes', 'packed_blocks']}
    layouts = [
        ('separate_segments', totals['packed_blocks']),
        ('nested_logical_files', sum(x['blocks'] for x in nested_rows)),
        ('whole_logical_containers', whole['total_blocks']),
    ]
    budgets = []
    for name, count in layouts:
        for include_start in (False, True):
            for tracks, available in ((35, 664), (40, 749)):
                for reserve in (32, 48):
                    used = count + (start['sum_file_blocks'] if include_start else 0) + reserve
                    budgets.append({'layout': name, 'tracks': tracks,
                        'available_data_blocks': available, 'payload_blocks': count,
                        'opaque_start_stream_blocks': start['sum_file_blocks'] if include_start else 0,
                        'additional_loader_boot_reserve_blocks': reserve,
                        'total_used_blocks': used, 'remaining_blocks': available - used,
                        'fits_capacity_only': used <= available})
    summary = {
        'scope': 'Measured codec preservation and disk capacity; no game/IRQ-loader integration or completion claim.',
        'target_geometry_tracks': 35,
        'target_disk_count': 2,
        'track40_status': 'Completed historical experiment only; explicitly excluded from the requested deliverable.',
        'source_manifest_current_sha256': digest((DATA / 'manifest.json').read_bytes()),
        'source_manifest_at_codec_validation_sha256': measured['source_manifest_sha256'],
        'all_current_segment_bytes_match_validated_corpus': True,
        'all_segment_output_and_packed_ranges_outside_d000_dfff': all(
            not (row['start'] < 0xe000 and row['end_exclusive'] > 0xd000)
            and not (row['packed_load_address'] < 0xe000
                     and row['packed_load_address'] + row['packed_file_bytes'] - 2 > 0xd000)
            for row in measured['segments']),
        'segment_count': len(measured['segments']), 'logical_file_count': len(grouped),
        'totals': totals, 'exact_raw_segment_duplicates': [v for v in duplicates.values() if len(v) > 1],
        'nested_container_blocks': sum(x['blocks'] for x in nested_rows),
        'whole_container_blocks': whole['total_blocks'],
        'whole_container_max_output_buffer_bytes': whole['max_contiguous_buffer'],
        'opaque_start_stream_blocks': start['sum_file_blocks'],
        'two_standard_disk_budget': [
            {'side': side, 'segment_blocks': sum(row['packed_blocks'] for row in measured['segments']
                                               if row['label'].startswith(f's{side}_')),
             'opaque_start_stream_blocks': start['sum_file_blocks'] if side == 1 else 0,
             'additional_boot_loader_reserve_blocks': 48,
             'remaining_blocks': 664 - 48 - (start['sum_file_blocks'] if side == 1 else 0)
                 - sum(row['packed_blocks'] for row in measured['segments']
                       if row['label'].startswith(f's{side}_'))}
            for side in (1, 2)],
        'reserve_interpretation': 'Track18 is already excluded. Installer PRG 7009 bytes=28 blocks, speed-resident PRG744 bytes=3 blocks. Reserve32 leaves only1 block for other boot/adapter files; reserve48 leaves17.',
        'budgets': budgets,
        'resident_builds': read('resident-build-results.json'),
        'generic_installer_stack_test': read('installer_audit/results.json'),
        'track40_native_test': read('track40_test/test-results.json')}
    save('capacity-results.json', summary)
    print(json.dumps({k: summary[k] for k in ['segment_count', 'logical_file_count', 'totals',
         'exact_raw_segment_duplicates', 'nested_container_blocks', 'whole_container_blocks',
         'opaque_start_stream_blocks']}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repack', action='store_true', help='Re-run compressor and all codec roundtrips')
    args = parser.parse_args()
    manifest = json.loads((DATA / 'manifest.json').read_text())
    if args.repack:
        repack(manifest)
    analyze(manifest)


if __name__ == '__main__':
    main()
