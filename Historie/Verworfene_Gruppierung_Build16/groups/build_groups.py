"""Build normal visible B-disk Dali group files from already patched payloads."""
from pathlib import Path
import hashlib
import json

sha = lambda data: hashlib.sha256(data).hexdigest()
blocks = lambda size: (size + 253) // 254

def build_groups(here, build, mapping, payloads, individual_paths, command, verify):
    layout = json.loads((here / 'groups/layout.json').read_text())
    originals = {m['name']: m for m in mapping if m['side'] == 'B'}
    assigned = [name for group in layout['files'] for name in group['members']]
    assert len(assigned) == len(set(assigned)) == len(originals) == 51
    assert set(assigned) == set(originals)
    output = build / 'grouped_segments'
    output.mkdir(exist_ok=True)
    packer = here.parent / 'dali_capacity/vendor-dali-v03/dali'
    manifest, selection = [], []
    for group in layout['files']:
        name, kind, members = group['name'], group['kind'], group['members']
        components = []
        holes = []
        if kind == 'original':
            assert len(members) == 1
            member = members[0]
            start = originals[member]['start']
            data = payloads[member]
            path = individual_paths[member]
            offsets = {member: 0}
            verification = None
        elif kind == 'direct_fill':
            start = min(originals[m]['start'] for m in members)
            end = max(originals[m]['expected_build_end_exclusive'] for m in members)
            data = bytearray(end - start)
            coverage = bytearray(end - start)
            offsets = {}
            for member in members:
                offset = originals[member]['start'] - start
                raw = payloads[member]
                assert not any(coverage[offset:offset+len(raw)])
                data[offset:offset+len(raw)] = raw
                coverage[offset:offset+len(raw)] = bytes([1]) * len(raw)
                offsets[member] = offset
            i = 0
            while i < len(coverage):
                if coverage[i]: i += 1; continue
                j = i + 1
                while j < len(coverage) and not coverage[j]: j += 1
                holes.append([start+i, start+j])
                i = j
            assert holes == group['expected_holes']
            data = bytes(data)
        elif kind == 'scatter':
            start = group['stage_start']
            offsets = {}
            parts = []
            offset = 0
            for member in members:
                offsets[member] = offset
                parts.append(payloads[member])
                offset += len(payloads[member])
            data = b''.join(parts)
            assert start == 0x1600 and start + len(data) <= 0x178f
        else:
            raise ValueError(kind)
        if kind != 'original':
            prg = output / (name + '.prg')
            path = output / (name + '.lz')
            temporary = output / (name + '.pending.lz')
            prg.write_bytes(start.to_bytes(2, 'little') + data)
            temporary.unlink(missing_ok=True)
            try:
                log = command([packer, '-o', temporary, prg])
                packed = temporary.read_bytes()
                verification = verify(packed, data, start)
                assert verification['equal']
            except Exception:
                temporary.unlink(missing_ok=True)
                raise
            temporary.replace(path)
            (output / (name + '.pack.log')).write_text(log)
        packed = path.read_bytes()
        packed_start = int.from_bytes(packed[:2], 'little')
        end = start + len(data)
        assert int.from_bytes(packed[2:4], 'big') == start
        assert packed_start + len(packed) - 2 == end
        assert not (start < 0xe000 and end > 0xd000)
        assert not (packed_start < 0xe000 and end > 0xd000)
        for member in members:
            record = originals[member]
            raw = payloads[member]
            offset = offsets[member]
            assert data[offset:offset+len(raw)] == raw
            assert sha(raw) == record['expected_build_sha256']
            record['disk_file'] = name
            record['disk_group_kind'] = kind
            record['group_output_start'] = start
            record['staged_start'] = start + offset
            record['scatter_required'] = kind == 'scatter'
            components.append({'original_name': member, 'source': record['filename'],
                               'final_start': record['start'],
                               'final_end_exclusive': record['expected_build_end_exclusive'],
                               'bytes': len(raw), 'sha256': sha(raw),
                               'group_offset': offset, 'staged_start': start+offset})
        manifest.append({'disk_name': name, 'kind': kind, 'original_members': members,
                         'packed_path': str(path.resolve()), 'packed_bytes': len(packed),
                         'packed_blocks': blocks(len(packed)), 'packed_sha256': sha(packed),
                         'packed_load_start': packed_start, 'output_start': start,
                         'output_end_exclusive': end, 'unpacked_bytes': len(data),
                         'unpacked_sha256': sha(data), 'components': components,
                         'zero_filled_holes': holes, 'hole_action': group.get('hole_action'),
                         'codec_verification': verification,
                         'native_verified': False})
        selection.append((name, path))
    assert len(manifest) == layout['expected_b_files'] == 42
    assert sum(g['packed_blocks'] for g in manifest) == layout['expected_b_blocks'] == 590
    result = {'build': 16, 'format': layout['file_format'],
              'files': manifest, 'file_count': len(manifest),
              'used_blocks': sum(g['packed_blocks'] for g in manifest),
              'original_segment_count': len(originals),
              'all_original_payloads_preserved_exactly': True,
              'native_verified': False, 'full_playthrough': False}
    (build / 'b_group_manifest.json').write_text(json.dumps(result, indent=2) + '\n')
    return selection, result, layout
