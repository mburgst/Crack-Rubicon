#!/usr/bin/env python3
"""Inspect a closed native run; never contact an emulator or change evidence.

This supplements the route auditor with cold-start, actual CPU checkpoint,
input-roundtrip and highscore-commit checks. Visual review and release
acceptance remain separate decisions made by Root.
"""
from collections import Counter, defaultdict, deque
from pathlib import Path
import hashlib
import json
import re
import shlex
import struct
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
ROOT = PROJECT.parent
RUN = PROJECT / 'integration_final17/playthrough17_native'
sys.path.insert(0, str(ROOT / 'tools'))
from vice_input import modules

MEDIA = {
    'a': '7a4c667b83dfcdce8c09806ff5a7c8fc81283df9ef63438ac4b6996610b44e4a',
    'b': '38fb978b32704fec31125e625e143b1645856e59cc409bfcf88528d8f767229f',
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def regline(response):
    found = [line for line in response.splitlines() if line.startswith('.;')]
    assert len(found) == 1, response
    return found[0]


def registers(response):
    line = regline(response)
    fields = line.split()
    return {'line': line, 'pc': int(fields[0][2:], 16),
            'a': int(fields[1], 16), 'x': int(fields[2], 16),
            'y': int(fields[3], 16), 'sp': int(fields[4], 16),
            'clock': int(fields[-1]), 'p': int(fields[7], 2)}


def inspect_snapshot(path):
    raw = path.read_bytes()
    table = {item['name']: item for item in modules(raw)}
    start = table['C64MEM']['payload_offset'] + 4
    ram = raw[start:start + 65536]
    assert len(ram) == 65536
    clock, a, x, y, sp, pc, flags = struct.unpack_from(
        '<QBBBBHB', raw, table['MAINCPU']['payload_offset'])
    joystick = {}
    for name, item in table.items():
        if name.startswith('JOYSTICK'):
            start = item['payload_offset']
            joystick[name] = raw[start:start + item['payload_size']].hex()
    return {'path': str(path), 'sha256': sha(path), 'clock': clock,
            'pc': pc, 'a': a, 'x': x, 'y': y, 'sp': sp, 'p': flags,
            'level_index': ram[0xcfe9], 'phase': ram[2],
            'callback': int.from_bytes(ram[0xfc37:0xfc39], 'little'),
            'energy': ram[0x33], 'lives': ram[0x4b], 'death': ram[0x49],
            'invincible_raw': ram[0x12fb], 'menu_flags_raw': ram[0x3b9],
            'joystick_modules': joystick, '_ram': ram}


def public(state):
    return {key: value for key, value in state.items() if key != '_ram'}


def main():
    # The route's owner closes and summarizes the session first.
    assert (RUN / 'result.json').is_file(), 'Wait for the completed run result'
    manifest = json.loads((RUN / 'run_manifest.json').read_text())
    raw = rows(RUN / 'emulator.monitor.jsonl')
    route = rows(RUN / 'session.monitor.jsonl')
    log = (RUN / 'emulator.log').read_text(errors='replace')
    assert 'Main CPU: starting at ($FFFC).' in log
    assert 'Main CPU: RESET.' in log
    command_line = log.split('Main: command line was: ', 1)[1].split(
        'Main: VICE system file directory:', 1)[0]
    assert str(RUN / 'side-a.d64') in command_line
    assert '-keybuf load"*",8,1' in command_line
    assert '-drive8truedrive' in command_line and '+virtualdev8' in command_line
    assert '-pal' in command_line and '-snapshot' not in command_line
    assert '$fd73' in raw[0]['response'].lower()
    media = []
    for side, digest in MEDIA.items():
        for path in (RUN / f'side-{side}.d64',
                     PROJECT / f'integration_final17/build/rubicon_{side}_candidate.d64'):
            assert sha(path) == digest
            media.append({'path': str(path), 'sha256': digest})
        assert manifest['images'][side]['sha256'] == digest
    controller = PROJECT / 'integration_final17/gameplay_controller.py'
    assert sha(controller) == manifest['controller']['sha256']

    queues = defaultdict(deque)
    audit_paths = []
    audited_keyboard_events = []
    for directory in ('input-state', 'keyboard-input'):
        path = RUN / directory / 'inputs.jsonl'
        audit_paths.append(path)
        for audit in rows(path):
            assert audit['all_other_snapshot_bytes_equal']
            assert audit['cpu_registers_and_time_equal']
            if directory == 'keyboard-input':
                audited_keyboard_events.append(audit['keys'])
            else:
                pressed = audit['pressed_mask']
                assert audit['port'] == 2 and audit['changed_module'] == 'JOYSTICK0'
                assert 0 <= pressed <= 31 and pressed & 3 != 3 and pressed & 12 != 12
            queues[audit['target']].append(audit)
    restored = Counter()
    prior_clock = -1
    register_count = 0
    allowed_words = {'', 'm', 'r', 'z', 'dump', 'undump', 'screenshot',
                     'break', 'delete', 'resourceset', 'detach', 'attach', 'quit'}
    commands = Counter()
    dump_positions = defaultdict(list)
    for index, item in enumerate(raw):
        command = item['command']
        parts = shlex.split(command)
        word = parts[0] if parts else ''
        assert word in allowed_words, command
        commands[word or '<initial prompt>'] += 1
        if word == 'r':
            assert parts == ['r']
            state = registers(item['response'])
            assert state['clock'] >= prior_clock
            prior_clock = state['clock']
            register_count += 1
        elif word == 'm':
            assert 2 <= len(parts) <= 3
            assert all(re.fullmatch(r'\$[0-9a-fA-F]+', p) for p in parts[1:])
        elif word == 'resourceset':
            assert parts in (['resourceset', 'JoyPort1Device', '1'],
                             ['resourceset', 'JoyPort2Device', '1'])
        elif word == 'break':
            assert len(parts) == 3 and parts[1] == 'exec'
            assert re.fullmatch(r'\$[0-9a-fA-F]{4}', parts[2])
        elif word == 'attach':
            assert parts == ['attach', str(RUN / 'side-b.d64'), '8']
        elif word == 'detach':
            assert parts == ['detach', '8']
        elif word == 'dump':
            dump_positions[parts[1]].append(index)
        elif word == 'undump':
            assert len(parts) == 2 and queues[parts[1]], command
            audit = queues[parts[1]].popleft()
            assert raw[index - 2]['command'] == raw[index + 1]['command'] == 'r'
            assert shlex.split(raw[index - 1]['command']) == ['dump', audit['source']]
            assert regline(raw[index - 2]['response']) == audit['cpu_register_line']
            assert regline(raw[index + 1]['response']) == audit['cpu_register_line']
            restored[parts[1]] += 1
    assert not any(queues.values()), 'Unmatched input audit'

    keys = [json.loads(row['response'])['keys'] for row in route
            if row['command'] == 'keyboard_keys']
    assert keys == [[[7, 4]], [], [[0, 5]], []], keys
    assert audited_keyboard_events == keys
    all_states = sorted((inspect_snapshot(path) for path in RUN.glob('*.vsf')),
                        key=lambda state: state['clock'])
    states = [s for s in all_states if re.match(r'^\d{3}_', Path(s['path']).name)]
    auxiliary_states = [s for s in all_states if s not in states]
    # The inherited boss controller additionally saves hp_* progress dumps.
    # Those do not issue a same-cycle register read and are not used as the
    # named final-boss, transition, ending or menu acceptance checkpoints.
    assert all(Path(s['path']).name.startswith('hp_') for s in auxiliary_states)
    for state in states:
        positions = dump_positions[state['path']]
        assert len(positions) == 1
        before = raw[positions[0] - 1]
        assert before['command'] == 'r'
        actual = registers(before['response'])
        assert all(state[key] == actual[key]
                   for key in ('pc', 'clock', 'a', 'x', 'y', 'sp', 'p'))

    def first(predicate, after=-1):
        matches = [s for s in states if s['clock'] > after and predicate(s)]
        assert matches, 'Required actual saved checkpoint missing'
        return matches[0]

    extension_path = PROJECT / 'integration_final17/build/hotkeys.bin'
    extension = extension_path.read_bytes()
    assert sha(extension_path) == '09f3c21223e5cde9becd19b80cade9295e9572dda70120063e18bd8a01dec662'

    def gameplay_state(state):
        assert state['invincible_raw'] == 1 and state['menu_flags_raw'] == 0
        assert state['lives'] == 3 and state['energy'] == 28 and state['death'] == 0
        assert state['_ram'][0x1300:0x1439] == extension[5:]

    route_dumps = {shlex.split(row['command'])[1]: index
                   for index, row in enumerate(route)
                   if row['command'].startswith('dump ')}
    initial_active = first(lambda s: s['level_index'] == 0 and
                           '_level1_start' in Path(s['path']).stem)
    gameplay_state(initial_active)
    assert initial_active['callback'] == 0x177d
    defeats = []
    definitions = [(0, 8, 0x180c, 0xf9, False), (1, 7, 0x175e, 0xf7, False),
                   (2, 9, 0x1d02, 0xf0, False), (3, 7, 0x1b57, 0xf8, True),
                   (4, 3, 0x1936, 0xf1, True)]
    last_clock = initial_active['clock']
    prior_route_line = route_dumps[initial_active['path']]
    for level, phase, callback, address, underflow in definitions:
        def matches(s):
            value = s['_ram'][address]
            return ((s['level_index'], s['phase'], s['callback']) ==
                    (level, phase, callback) and
                    (value >= 128 if underflow else value == 0))
        defeated = first(matches, last_clock)
        gameplay_state(defeated)
        defeated_route_line = route_dumps[defeated['path']]
        positive_budgets = []
        for index in range(prior_route_line, defeated_route_line):
            item = route[index]
            if item['command'] != 'observe':
                continue
            observed = json.loads(item['response'])
            if (observed['level_index'], observed['phase'], observed['callback']) != (level, phase, callback):
                continue
            value = bytes.fromhex(observed['zero_page_hex'])[address]
            if 0 < value < 128:
                positive_budgets.append({'route_line': index + 1, 'counter': value})
        assert positive_budgets, 'No actual positive end-boss budget observed before defeat'
        row = {'level': level + 1, 'defeat': public(defeated),
               'counter_address': address, 'counter': defeated['_ram'][address],
               'earlier_positive_budget': positive_budgets[0]}
        last_clock = defeated['clock']
        if level < 4:
            ready = first(lambda s: s['pc'] == 0x05fb and s['level_index'] == level + 1,
                          last_clock)
            gameplay_state(ready)
            active = first(lambda s: s['level_index'] == level + 1 and
                           f'_level{level + 2}_start' in Path(s['path']).stem,
                           ready['clock'])
            gameplay_state(active)
            row.update(next_level_ready=public(ready), next_level_active=public(active))
            last_clock = active['clock']
            prior_route_line = route_dumps[active['path']]
        defeats.append(row)

    ending_start = first(lambda s: s['pc'] == 0x5e00 and s['level_index'] == 5,
                         last_clock)
    assert ending_start['_ram'][0x5e00:0x5e06] == bytes.fromhex('78a90b8d11d0')
    ending = []
    last_clock = ending_start['clock']
    for pc in (0x5e99, 0x5ea4, 0x5ead, 0x5eb6, 0x5ebf):
        state = first(lambda s: s['pc'] == pc, last_clock)
        assert state['_ram'][pc - 3:pc] == bytes.fromhex('20d55e')
        ending.append(public(state))
        last_clock = state['clock']
    assert all(int(value, 16) == 0 for value in ending[-1]['joystick_modules'].values())
    name_prompt = first(lambda s: s['pc'] == 0x111a, last_clock)
    assert name_prompt['_ram'][0x111a:0x111d] == bytes.fromhex('4c1a11')
    accepted = first(lambda s: s['pc'] == 0x1a2b, name_prompt['clock'])
    name = [15, 11, 0, 24, 4, 17, 36]
    assert list(accepted['_ram'][9:16]) == name
    destination = int.from_bytes(accepted['_ram'][5:7], 'little')
    committed = first(lambda s: s['pc'] == 0x111d, accepted['clock'])
    assert list(committed['_ram'][destination:destination + 7]) == name
    menu_first = first(lambda s: s['pc'] == 0x119d, committed['clock'])
    menu_idle = first(lambda s: s['pc'] == 0x119d and s['p'] & 2,
                      menu_first['clock'])
    # More than a stopped instruction/IRQ roundtrip: the owner performs at
    # least 100000 normal neutral instructions before revisiting the menu.
    assert menu_idle['clock'] - menu_first['clock'] >= 100000
    assert all(int(value, 16) == 0 for value in menu_idle['joystick_modules'].values())
    assert menu_idle['_ram'][0x119d:0x11a2] == bytes.fromhex('f0034c2c12')
    first_menu_line = dump_positions[menu_first['path']][0]
    idle_menu_line = dump_positions[menu_idle['path']][0]
    neutral_menu_slices = []
    for index in range(first_menu_line + 1, idle_menu_line):
        item = raw[index]
        parts = shlex.split(item['command'])
        if (len(parts) == 2 and parts[0] == 'z' and parts[1].startswith('$')
                and int(parts[1][1:], 16) >= 100000
                and '(Stop on ' not in item['response']):
            neutral_menu_slices.append({'raw_line': index + 1,
                                        'command': item['command']})
    assert neutral_menu_slices, 'No uninterrupted normal menu slice captured'

    paths = [RUN / 'result.json', RUN / 'run_manifest.json',
             RUN / 'emulator.monitor.jsonl', RUN / 'session.monitor.jsonl',
             RUN / 'emulator.log', controller, ROOT / 'tools/vice_input.py',
             extension_path, *audit_paths]
    result = {
        'scope': 'Root read-only inspection of actual closed-run evidence; no emulator execution or additional gameplay test',
        'success': True, 'build': 17,
        'visual_review_and_release_acceptance': 'Separate Root decisions, not implied by this script',
        'fresh_reset_and_basic_disk_start': True,
        'media': media, 'raw_command_counts': dict(commands),
        'nondecreasing_register_clock_observations': register_count,
        'input_restores_matched_one_to_one_to_audits': dict(restored),
        'keyboard_events': keys, 'keyboard_events_equal_actual_input_audits': True,
        'gameplay_trainer_scope': 'F3 ON once, menu flags 0; no F1 or arrow skip',
        'initial_active_level1': public(initial_active),
        'five_actual_final_boss_defeats_and_transitions': defeats,
        'ending_entry': public(ending_start), 'five_actual_picture_return_checkpoints': ending,
        'highscore_prompt': public(name_prompt),
        'name_fire_accepted': public(accepted),
        'selected_name_indices': name, 'original_commit_destination': destination,
        'committed_name_at_original_destination': name,
        'name_commit_completed': public(committed),
        'menu_return': public(menu_first), 'neutral_menu_loop': public(menu_idle),
        'neutral_menu_uninterrupted_instruction_slices': neutral_menu_slices,
        'all_named_checkpoint_cpu_states_bound_to_actual_monitor_records': True,
        'snapshots': [public(state) for state in states],
        'auxiliary_controller_snapshots_not_used_as_cpu_checkpoint_proof':
            [public(state) for state in auxiliary_states],
        'inspector_development_note': 'The first read-only inspection incorrectly required an immediate r command before auxiliary hp_* dumps as well. Those eight progress dumps have no same-cycle register read. The scope was corrected to all 74 named acceptance checkpoints, each still fully compared against its immediate actual register record. No emulator rerun or evidence mutation occurred.',
        'evidence': [{'path': str(path), 'sha256': sha(path)} for path in paths],
        'limitations': ['Screenshots still require visual review',
                        'One route with F3, not an untrained Build17 completion',
                        'No physical C64 or NTSC coverage',
                        'Intermediate opponents may follow original escape gates; route notes retain these details'],
    }
    target = HERE / 'native_run_review.json'
    target.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'success': True, 'report': str(target),
                      'snapshots': len(states), 'input_audits': sum(restored.values()),
                      'final_bosses': 5, 'ending_picture_returns': 5,
                      'original_highscore_commit_and_idle_menu': True}, indent=2))


if __name__ == '__main__':
    main()
