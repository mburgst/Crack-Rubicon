#!/usr/bin/env python3
"""Set external C64 input state through VICE's existing snapshot modules.

Keyboard input edits only KEYBOARD 1.1. Normal joystick Port2 input uses the
empirically verified VICE3.9 restore-index mapping from JOYSTICK0 1.2. CPU,
RAM, CIA, VIC, drive, disk and every non-input snapshot byte remain unchanged.
Apply while paused; media must already be attached because undump does not
attach images. See per-call audits for the exact changed module.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import struct

KEYS = {'SPACE': (7, 4), 'Y': (3, 1), 'N': (4, 7), 'RETURN': (0, 1),
        'RUNSTOP': (7, 7), 'LEFTSHIFT': (1, 7), 'RIGHTSHIFT': (6, 4)}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def modules(data):
    if data[:19] != b'VICE Snapshot File\x1a':
        raise ValueError('Not a VICE snapshot')
    if data[21:37].rstrip(b'\0') not in (b'C64', b'C64SC'):
        raise ValueError('Only C64/C64SC snapshots are supported')
    offset = 37
    if data[offset:offset + 13] == b'VICE Version\x1a':
        offset += 21
    rows = []
    while offset < len(data):
        if offset + 22 > len(data):
            raise ValueError('Truncated module header')
        name = data[offset:offset + 16].split(b'\0', 1)[0].decode('ascii')
        major, minor, size = struct.unpack_from('<BBI', data, offset + 16)
        if size < 22 or offset + size > len(data):
            raise ValueError(f'Invalid size of {name}')
        rows.append({'name': name, 'major': major, 'minor': minor,
                     'offset': offset, 'size': size, 'payload_offset': offset + 22,
                     'payload_size': size - 22,
                     'sha256': sha(data[offset:offset + size])})
        offset += size
    if offset != len(data):
        raise ValueError('Module boundaries do not cover the snapshot')
    return rows


def key_coordinates(keys):
    coords = []
    for key in keys:
        if isinstance(key, str):
            name = key.upper()
            if name not in KEYS:
                raise ValueError(f'Unknown named key: {key}; use a (row,column) tuple for another C64 key')
            coord = KEYS[name]
        else:
            coord = tuple(key)
        if len(coord) != 2 or not all(isinstance(x, int) and 0 <= x < 8 for x in coord):
            raise ValueError('C64 matrix coordinates must be row/column 0..7')
        if coord not in coords:
            coords.append(coord)
    return coords


def keyboard_snapshot(source, target, keys=()):
    """Write a new snapshot with exactly these external keyboard keys held."""
    source, target = Path(source), Path(target)
    if source.resolve() == target.resolve():
        raise ValueError('Input snapshot is immutable; use a different output path')
    before = source.read_bytes()
    records = modules(before)
    # VICE3.9 has a joystick snapshot read-index mismatch. A KEYBOARD-only
    # roundtrip is therefore supported with neutral ordinary sticks or none.
    for port in (0, 1):
        joysticks = [r for r in records if r['name'] == f'JOYPORT{port}']
        if joysticks:
            device = before[joysticks[0]['payload_offset']]
            if device not in (0, 1):
                raise ValueError('Keyboard-only input requires normal joystick device1 or no device; disable IO-Sim37 first')
        for stick in (r for r in records if r['name'] == f'JOYSTICK{port}'):
            if any(before[stick['payload_offset']:stick['offset'] + stick['size']]):
                raise ValueError('Release normal joysticks before a KEYBOARD-only roundtrip (VICE3.9 restore-index limitation)')
    matches = [r for r in records if r['name'] == 'KEYBOARD']
    if len(matches) != 1:
        raise ValueError('Exactly one KEYBOARD module is required')
    keyboard = matches[0]
    if (keyboard['major'], keyboard['minor'], keyboard['payload_size']) != (1, 1, 96):
        raise ValueError('Expected KEYBOARD 1.1: 16 row dwords and 8 column dwords')
    coordinates = key_coordinates(keys)
    rows, columns = [0] * 16, [0] * 8
    for row, column in coordinates:
        rows[row] |= 1 << column
        columns[column] |= 1 << row
    payload = struct.pack('<24I', *(rows + columns))
    start = keyboard['payload_offset']; end = start + keyboard['payload_size']
    after = before[:start] + payload + before[end:]
    assert len(after) == len(before)
    assert before[:start] == after[:start] and before[end:] == after[end:]
    after_records = modules(after)
    unchanged = []
    for a, b in zip(records, after_records):
        assert (a['name'], a['offset'], a['size']) == (b['name'], b['offset'], b['size'])
        if a['name'] != 'KEYBOARD':
            assert a['sha256'] == b['sha256']
            unchanged.append({'name': a['name'], 'offset': a['offset'], 'sha256': a['sha256']})
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(after)
    return {'kind': 'external_keyboard_state_only', 'source': str(source.resolve()),
            'target': str(target.resolve()), 'source_sha256': sha(before), 'target_sha256': sha(after),
            'keyboard_module_version': '1.1', 'keys': [list(c) for c in coordinates],
            'changed_byte_offsets': [i for i, (a, b) in enumerate(zip(before, after)) if a != b],
            'all_other_snapshot_bytes_equal': True, 'unchanged_modules': unchanged}


def _input_paths(folder, tag, keep_snapshots):
    folder = Path(folder).resolve(); folder.mkdir(parents=True, exist_ok=True)
    source = folder / (f'{tag}_before.vsf' if keep_snapshots else 'vice_input_before.vsf')
    target = folder / (f'{tag}_input.vsf' if keep_snapshots else 'vice_input_next.vsf')
    if keep_snapshots:
        if source.exists() or target.exists():
            raise ValueError('Use a fresh tag to retain each input audit')
    else:
        source.unlink(missing_ok=True); target.unlink(missing_ok=True)
    return folder, source, target


def _cpu_register_line(vice):
    text = vice.command('r')
    rows = [s for s in text.splitlines() if s.startswith('.;')]
    if len(rows) != 1:
        raise RuntimeError(f'Unexpected register response: {text}')
    return rows[0]


def _apply(vice, transform, value, folder, tag, keep_snapshots):
    folder, source, target = _input_paths(folder, tag, keep_snapshots)
    before_registers = _cpu_register_line(vice)
    reply = vice.snapshot(source)
    if 'ERROR' in reply or not source.exists():
        raise RuntimeError(reply)
    report = transform(source, target, value)
    reply = vice.command(f'undump "{target}"')
    if 'ERROR' in reply:
        raise RuntimeError(reply)
    after_registers = _cpu_register_line(vice)
    if before_registers != after_registers:
        raise RuntimeError('CPU registers/time changed during input-only roundtrip')
    report.update(tag=tag, snapshots_retained=keep_snapshots,
                  cpu_registers_and_time_equal=True, cpu_register_line=before_registers)
    with (folder / 'inputs.jsonl').open('a') as f:
        f.write(json.dumps(report) + '\n')
    if keep_snapshots:
        (folder / f'{tag}_audit.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


def keyboard(vice, keys, folder, tag='keyboard', keep_snapshots=True):
    """At the current paused time, press/release keys and restore the same state.

    The caller must select ordinary joystick devices or no device when needed;
    IO-Sim37 clamps its digital values to five bits and disturbs CIA key scans.
    This function does not change those resources or any non-keyboard module.
    Normal joysticks must be neutral because VICE3.9 restores them with a
    shifted index. keep_snapshots=False reuses two temporary files and appends
    the complete input/hash/module audit to inputs.jsonl.
    """
    return _apply(vice, keyboard_snapshot, keys, folder, tag, keep_snapshots)


def joystick_snapshot(source, target, pressed=0):
    """Set normal physical Port2 input using VICE3.9's observed restore mapping.

    VICE3.9 writes JOYSTICKn from value[n] but restores it into value[n+1].
    Thus JOYSTICK0 is the input module for physical Port2. This is existing
    emulator behaviour, verified against native CIA reads, not an emulator
    modification. Port1 is deliberately unsupported.
    """
    if not isinstance(pressed, int) or not 0 <= pressed <= 31:
        raise ValueError('Use five normal joystick bits: up1/down2/left4/right8/fire16')
    if pressed & 3 == 3 or pressed & 12 == 12:
        raise ValueError('Opposite physical joystick directions are not supported')
    source, target = Path(source), Path(target)
    if source.resolve() == target.resolve():
        raise ValueError('Use a separate output snapshot')
    before = source.read_bytes(); records = modules(before)
    if before[37:50] != b'VICE Version\x1a' or tuple(before[50:52]) != (3, 9):
        raise ValueError('Normal Port2 snapshot mapping is verified only for VICE3.9')
    for port in (0, 1):
        device = next((m for m in records if m['name'] == f'JOYPORT{port}'), None)
        if device is None or before[device['payload_offset']] != 1:
            raise ValueError('Set JoyPort1Device and JoyPort2Device to normal joystick1 before using this helper')
    matches = [r for r in records if r['name'] == 'JOYSTICK0']
    if len(matches) != 1:
        raise ValueError('Expected one JOYSTICK0 module')
    stick = matches[0]
    if (stick['major'], stick['minor'], stick['payload_size']) != (1, 2, 2):
        raise ValueError('Expected JOYSTICK0 version1.2, one uint16')
    if any(before[stick['payload_offset']:stick['offset'] + stick['size']]):
        raise ValueError('Physical Port1 must be neutral; its restore mapping is unsupported')
    start=stick['payload_offset'];end=start+2
    after=before[:start]+struct.pack('<H',pressed)+before[end:]
    assert before[:start]==after[:start] and before[end:]==after[end:]
    after_records=modules(after); unchanged=[]
    for a,b in zip(records,after_records):
        assert (a['name'],a['offset'],a['size'])==(b['name'],b['offset'],b['size'])
        if a['name']!='JOYSTICK0':
            assert a['sha256']==b['sha256']
            unchanged.append({'name':a['name'],'offset':a['offset'],'sha256':a['sha256']})
    target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(after)
    return {'kind':'external_normal_joystick_port2_state_only',
            'source':str(source.resolve()),'target':str(target.resolve()),
            'source_sha256':sha(before),'target_sha256':sha(after),
            'port':2,'pressed_mask':pressed,'changed_module':'JOYSTICK0',
            'restore_mapping':'VICE3.9 JOYSTICK0 -> physical Port2; empirically verified',
            'changed_byte_offsets':[i for i,(a,b) in enumerate(zip(before,after)) if a!=b],
            'all_other_snapshot_bytes_equal':True,'unchanged_modules':unchanged}


def joystick(vice, pressed, folder, tag='joystick', keep_snapshots=True):
    """Set ordinary Port2 joystick state without changing CPU/RAM/non-input data."""
    return _apply(vice, joystick_snapshot, pressed, folder, tag, keep_snapshots)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('target', type=Path)
    parser.add_argument('--key', action='append', default=[], choices=sorted(KEYS))
    args = parser.parse_args()
    print(json.dumps(keyboard_snapshot(args.source, args.target, args.key), indent=2))


if __name__ == '__main__':
    main()
