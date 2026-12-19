#!/usr/bin/env python3
"""Read-only qualification of one continuous Build16 run's existing evidence.

This script never starts or contacts VICE. It does not manufacture a final
acceptance: visual review and the independent native group check remain named
inputs to the parent agent's release decision.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    run = args.run.resolve()
    rows = [json.loads(line) for line in (run / 'session.monitor.jsonl').read_text().splitlines()]
    observations = []
    gameplay_keys = []
    forbidden = []
    external_restores = []
    breakpoints = []
    saved = []
    for number, row in enumerate(rows, 1):
        command = row['command']
        word = command.split(' ', 1)[0]
        if word == 'undump':
            external_restores.append({'line': number, 'command': command})
        if word in {'>', 'fill', 'move', 'g', 'goto', 'reset', 'load', 'bload', 'autostart'} or command.startswith('r '):
            forbidden.append({'line': number, 'command': command})
        if command == 'keyboard_keys':
            keys = json.loads(row['response'])['keys']
            gameplay_keys.append({'line': number, 'keys': keys})
            if [0, 4] in keys or [7, 1] in keys:
                forbidden.append({'line': number, 'command': command, 'keys': keys})
        if command.startswith('break exec '):
            breakpoints.append(command)
        if command.startswith('dump '):
            saved.append(command)
        if command == 'observe':
            state = json.loads(row['response'])
            state['_line'] = number
            observations.append(state)

    def genuine_gameplay(s):
        # The ending/highscore reuse zero page; they are not gameplay lives/HP.
        return 0 <= s['level_index'] <= 4 and s['callback'] >= 0x1500

    game = [s for s in observations if genuine_gameplay(s)]
    encountered = []
    for state in game:
        if not encountered or encountered[-1] != state['level_index']:
            encountered.append(state['level_index'])
    deaths = [s['_line'] for s in game if s['death']]
    lives = sorted({s['lives'] for s in game})
    bosses = {}
    definitions = [(0, 8, 0x180c, 0xf9, False), (1, 7, 0x175e, 0xf7, False),
                   (2, 9, 0x1d02, 0xf0, False), (3, 7, 0x1b57, 0xf8, True),
                   (4, 3, 0x1936, 0xf1, True)]
    for level, phase, callback, address, underflow in definitions:
        evidence = []
        for state in game:
            if (state['level_index'], state['phase'], state['callback']) != (level, phase, callback):
                continue
            value = bytes.fromhex(state['zero_page_hex'])[address]
            if (value >= 128) if underflow else (value == 0):
                evidence.append({'line': state['_line'], 'counter': value})
        bosses[str(level + 1)] = {'observed': bool(evidence), 'callback': hex(callback),
                                 'counter_address': hex(address),
                                 'defeat_requires_underflow': underflow,
                                 'first_evidence': evidence[0] if evidence else None}

    audits = []
    for directory in ('input-state', 'keyboard-input'):
        path = run / directory / 'inputs.jsonl'
        if path.exists():
            audits.extend(json.loads(line) for line in path.read_text().splitlines())
    audit_failures = [index for index, audit in enumerate(audits)
                      if not audit.get('all_other_snapshot_bytes_equal')
                      or not audit.get('cpu_registers_and_time_equal')]
    manifest_path = run / 'run_manifest.json'
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    media = {}
    for side in ('a', 'b'):
        path = run / f'side-{side}.d64'
        if path.exists():
            got = sha(path)
            expected = manifest.get('images', {}).get(side, {}).get('sha256')
            media[side] = {'sha256': got, 'expected': expected, 'unchanged': got == expected}
    internal_restores = []
    raw_monitor = run / 'emulator.monitor.jsonl'
    if raw_monitor.exists():
        for number, line in enumerate(raw_monitor.read_text().splitlines(), 1):
            command = json.loads(line)['command']
            if not command.startswith('undump '):
                continue
            permitted = any(str(run / directory / 'vice_input_next.vsf') in command
                            for directory in ('input-state', 'keyboard-input'))
            internal_restores.append({'line': number, 'ordinary_input_path': permitted})
    files = {p.name: {'sha256': sha(p), 'bytes': p.stat().st_size}
             for p in sorted(run.glob('*.vsf'))}
    report = {
        'scope': 'Read-only transcript/media/input audit; visual and native-group acceptance separate',
        'release_acceptance': 'Not decided by this transcript audit; see the run result and root acceptance',
        'root_acceptance_required': True,
        'run': str(run), 'transcript_sha256': sha(run / 'session.monitor.jsonl'),
        'observations': len(observations), 'ordered_gameplay_level_runs': encountered,
        'all_five_levels_in_order': encountered == [0, 1, 2, 3, 4],
        'final_boss_defeats': bosses, 'observed_gameplay_death_lines': deaths,
        'observed_gameplay_lives': lives, 'ordinary_input_audits': len(audits),
        'input_audit_failures': audit_failures, 'external_gameplay_restores': external_restores,
        'forbidden_route_commands_or_keys': forbidden, 'keyboard_input_events': gameplay_keys,
        'internal_restore_count': len(internal_restores),
        'all_internal_restores_are_audited_input_paths': all(x['ordinary_input_path'] for x in internal_restores),
        'private_media': media, 'read_only_execution_breakpoints': breakpoints,
        'evidence_snapshot_count': len(files), 'evidence_snapshots': files,
        'checks_do_not_imply': ['Visual correctness', 'No unobserved event between samples',
                               'A trainer-OFF Build16 completion', 'Independent full route replay'],
    }
    output = args.output or run / 'transcript_audit.json'
    output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ('release_acceptance', 'all_five_levels_in_order',
                    'final_boss_defeats', 'observed_gameplay_lives', 'ordinary_input_audits',
                    'input_audit_failures', 'external_gameplay_restores',
                    'forbidden_route_commands_or_keys', 'private_media')}, indent=2))


if __name__ == '__main__':
    main()
