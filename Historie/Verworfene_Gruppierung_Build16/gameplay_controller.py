#!/usr/bin/env python3
"""Build16 normal-device1 controller for a fresh continuous playthrough.

Reads the same joystick/step/cmd JSON requests as vice_session.py, but uses
the audited external joystick snapshot helper. The full emulator transcript
includes internal input roundtrips; session.monitor.jsonl contains only
intentional route commands and can be consumed by export_route.py.
External snapshot restore and game-memory/CPU writes are not accepted.
The inherited game-specific controllers are unchanged. Added commands only
observe position gates, wait at execution checkpoints, save evidence, and
attach/detach the normal disk image during the initial side change.
"""
from pathlib import Path
import argparse
import json
import math
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from vice_session import ViceSession
from vice_input import joystick, keyboard


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=6596)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('vice_args', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    out = args.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    trace_path = out / 'session.monitor.jsonl'
    if trace_path.exists():
        raise FileExistsError('Choose a new output folder; route transcripts are immutable')
    extra = args.vice_args[1:] if args.vice_args[:1] == ['--'] else args.vice_args
    with ViceSession(extra, args.port, out / 'emulator.log') as vice, trace_path.open('w') as trace:
        serial = 0
        current = None

        def record(command, response):
            trace.write(json.dumps({'command': command, 'response': response}) + '\n')
            trace.flush()

        def configure():
            vice.command('resourceset "JoyPort1Device" "1"')
            vice.command('resourceset "JoyPort2Device" "1"')

        def advance(count, timeout=30):
            result = vice.step(count, timeout)
            record(f'z ${count:x}', result)
            return result

        def observe():
            result = vice.command('m $0000 $00ff')
            data = bytearray(256)
            covered = set()
            for row in result.splitlines():
                match = re.match(r'^>C:([0-9a-fA-F]{4})\s+(.*)$', row)
                if match:
                    address = int(match[1], 16)
                    values = re.findall(r'\b[0-9a-fA-F]{2}\b', match[2])[:16]
                    for index, value in enumerate(values):
                        if address + index < 256:
                            data[address + index] = int(value, 16)
                            covered.add(address + index)
            if len(covered) != 256:
                raise RuntimeError('Incomplete read-only zero-page observation')
            state = {'phase': data[2], 'energy': data[0x33], 'lives': data[0x4b],
                     'death': data[0x49], 'camera_lock': data[0x0c],
                     'camera_column': data[0x0d], 'player_x': data[0xfe],
                     'player_y': data[0xff], 'zero_page_hex': data.hex()}
            for first, last, key in ((0xcfe9, 0xcfe9, 'level_index'),
                                     (0xfc37, 0xfc38, 'callback')):
                response = vice.command(f'm ${first:04x} ${last:04x}')
                match = re.search(r'^>C:[0-9a-fA-F]{4}\s+([0-9a-fA-F ]+)',
                                  response, re.MULTILINE)
                if not match:
                    raise RuntimeError(f'Incomplete read-only {key} observation')
                values = re.findall(r'\b[0-9a-fA-F]{2}\b', match[1])[:last-first+1]
                if len(values) != last-first+1:
                    raise RuntimeError(f'Incomplete read-only {key} observation')
                state[key] = sum(int(value, 16) << (8 * index)
                                 for index, value in enumerate(values))
            record('observe', json.dumps(state))
            return state, data

        def evidence(tag):
            """Save the current state without advancing or restoring it."""
            if not re.fullmatch(r'[A-Za-z0-9_-]+', tag):
                raise ValueError('Evidence tag must be a simple filename stem')
            snapshot = out / f'{tag}.vsf'
            picture = out / f'{tag}.png'
            if snapshot.exists() or picture.exists():
                raise FileExistsError('Evidence checkpoints are immutable')
            registers = vice.command('r')
            record('r', registers)
            record(f'dump "{snapshot}"', vice.snapshot(snapshot))
            record(f'screenshot "{picture}" 2', vice.screenshot(picture))
            return {'registers': registers, 'snapshot': str(snapshot),
                    'screenshot': str(picture)}

        def until_pc(request):
            """Let real execution reach an address, using a read-only breakpoint."""
            target = request['until_pc']
            target = int(target, 0) if isinstance(target, str) else int(target)
            budget = int(request.get('budget', 60_000_000))
            if not 0 <= target <= 65535 or not 1 <= budget <= 200_000_000:
                raise ValueError('Use a valid address and a bounded instruction budget')
            command = f'break exec ${target:04x}'
            response = vice.command(command)
            record(command, response)
            match = re.search(r'BREAK:\s*(\d+)', response)
            if not match:
                raise RuntimeError('Could not install execution checkpoint: ' + response)
            checkpoint = int(match[1])
            used = 0
            registers = ''
            try:
                while used < budget:
                    count = min(1_000_000, budget - used)
                    advance(count)
                    used += count
                    registers = vice.command('r')
                    record('r', registers)
                    pc = re.search(r'\.;([0-9a-fA-F]+)\s', registers)
                    if not pc:
                        raise RuntimeError('Incomplete read-only CPU observation')
                    if int(pc[1], 16) == target:
                        result = {'reached': hex(target), 'registers': registers,
                                  'requested_instruction_budget_used': used,
                                  'scope': 'Natural execution stopped by a read-only breakpoint'}
                        if 'tag' in request:
                            result['evidence'] = evidence(request['tag'])
                        return result
                raise RuntimeError(f'Checkpoint ${target:04x} not reached within budget; state retained')
            finally:
                command = f'delete {checkpoint}'
                record(command, vice.command(command))

        def highscore_name(request):
            """Select the original seven-letter name using ordinary joystick input."""
            # The documented original PLAYER-space indices are the default.
            # These are observations/targets, never values written to game RAM.
            values = request.get('values', [15, 11, 0, 24, 4, 17, 36])
            if len(values) != 7 or any(not isinstance(v, int) or not 0 <= v < 40 for v in values):
                raise ValueError('Use seven original character-table indices0..39')
            registers = vice.command('r')
            record('r', registers)
            pc = re.search(r'\.;([0-9a-fA-F]+)\s', registers)
            if not pc or int(pc[1], 16) != 0x111a:
                raise ValueError('Name selection starts only at the naturally reached original $111A prompt')
            used = 0
            budget = 4_000_000
            set_input(0)

            def read_name():
                _, zp = observe()
                return list(zp[9:16]), zp[16], zp[17]

            def tick():
                nonlocal used
                if used >= budget:
                    raise RuntimeError('Name input budget expired; current state retained')
                advance(4000)
                used += 4000
                return read_name()

            def wait_delay():
                state = read_name()
                while state[2]:
                    state = tick()
                return state

            selected = []
            for index, target in enumerate(values):
                name, cursor, delay = wait_delay()
                if cursor != index:
                    raise RuntimeError('Unexpected original name-entry cursor')
                if name[index] != target:
                    up = (target - name[index]) % 40
                    down = (name[index] - target) % 40
                    set_input(1 if up <= down else 2)
                    while True:
                        name, cursor, delay = tick()
                        if cursor != index:
                            raise RuntimeError('Cursor moved during ordinary character selection')
                        if name[index] == target:
                            break
                    set_input(0)
                if name[:index + 1] != values[:index + 1]:
                    raise RuntimeError('Previously selected name character changed')
                event = {'index': index, 'value': target, 'name': name, 'instructions': used}
                record('highscore_character_selected', json.dumps(event))
                selected.append(event)
                if index < 6:
                    wait_delay()
                    set_input(8)
                    while True:
                        name, cursor, delay = tick()
                        if cursor == index + 1:
                            break
                        if cursor != index:
                            raise RuntimeError('Unexpected cursor advance')
                    set_input(0)
            name, cursor, delay = wait_delay()
            if name != values:
                raise RuntimeError('Original name buffer differs from selected target')
            return {'selected_name_indices': name, 'cursor': cursor,
                    'normal_input_events': selected, 'instructions': used,
                    'confirmation_pending': True,
                    'scope': 'Read-only name observations and ordinary joystick directions only'}

        def set_input(mask):
            nonlocal serial, current
            if mask == current:
                return {'pressed_mask': mask, 'unchanged_input': True}
            serial += 1
            audit = joystick(vice, mask, out / 'input-state',
                             f'input-{serial:06d}', keep_snapshots=False)
            current = mask
            result = {k: audit[k] for k in ('pressed_mask', 'changed_module',
                      'all_other_snapshot_bytes_equal', 'cpu_registers_and_time_equal')}
            record(f'input_mask {mask}', json.dumps(result))
            return result

        def blue_orb(request):
            """First-level phase6: observe the one ball and issue ordinary inputs."""
            budget = int(request.get('max_instructions', 6_000_000))
            minimum = int(request.get('min_energy', 6))
            used = 0
            attacks = 0
            state, zp = observe()

            def tick(count):
                nonlocal used, state, zp
                advance(count)
                used += count
                state, zp = observe()

            def stopped():
                return (state['phase'] != 6 or state['death']
                        or state['energy'] < minimum or used >= budget)

            def jump(attack):
                nonlocal attacks
                set_input(1)
                jump_steps = 0
                while state['player_y'] > 123 and jump_steps < 180_000 and not stopped():
                    tick(6000)
                    jump_steps += 6000
                if stopped():
                    return
                if state['player_y'] > 123:
                    raise RuntimeError('Observed jump did not reach the expected height')
                if attack:
                    set_input(16)
                    tick(40_000)
                    attacks += 1
                set_input(2)
                while state['player_y'] != 171 and jump_steps < 400_000 and not stopped():
                    tick(6000)
                    jump_steps += 6000
                if not stopped():
                    tick(6000)

            if state['phase'] != 6 or not 16 <= state['player_x'] <= 32:
                raise ValueError('Orb rule expects first-level phase6, facing right at X16..32')
            while not stopped():
                if state['player_y'] != 171:
                    set_input(2)
                    tick(6000)
                    continue
                hp = zp[0xf2]
                player_x = zp[0xfe]
                ball_x, ball_y, drift = zp[0xee], zp[0xef], (0, 1, 2, 1)[zp[0xed] & 3]
                reason = None
                attack = False
                wait = 12_000
                if zp[0xec]:
                    remaining_animation = zp[0xeb] + 5 * max(0, zp[0xec] - 1)
                    next_flight = max(0, math.ceil((zp[0xfc] + 24 - player_x - 4) / 3))
                    if hp and remaining_animation + next_flight >= 58:
                        reason, attack = 'attack_during_distant_explosion', True
                elif ball_x >= player_x - 5:
                    contact = max(0, math.ceil((ball_x - player_x - 4) / 3))
                    arrival_last = ball_y + (contact + 3) * drift
                    until_explosion = math.ceil((205 - ball_y) / drift) if drift else 999
                    if until_explosion <= contact:
                        next_flight = max(0, math.ceil((zp[0xfc] + 24 - player_x - 4) / 3))
                        if hp and until_explosion + 25 + next_flight >= 58:
                            reason, attack = 'attack_before_ball_explodes_clear_of_player', True
                    elif arrival_last <= 167:
                        if hp and contact >= 38:
                            reason, attack = 'attack_then_land_before_high_ball', True
                        else:
                            wait = min(30_000, max(6000, (contact + 4) * 6000))
                    else:
                        if contact > 17:
                            wait = min(30_000, (contact - 17) * 6000)
                        else:
                            reason = 'jump_over_low_ball'
                            attack = bool(hp)
                if reason:
                    record('decision', json.dumps({'routine': 'blue_orb', 'reason': reason,
                           'ball_x': ball_x, 'ball_y': ball_y, 'drift': drift,
                           'player_x': player_x, 'remaining_hits': hp}))
                    jump(attack)
                else:
                    set_input(2)
                    tick(wait)
            return {'routine': 'blue_orb', 'instructions': used, 'attacks': attacks,
                    'remaining_hits': zp[0xf2], 'state': state,
                    'scope': 'Read-only observations and normal joystick inputs; no state patches'}

        def vehicle_final_boss(request):
            """Level2 phase7 only: normal fire pulses and observed ground-ball jumps."""
            budget = int(request.get('max_instructions', 6_000_000))
            minimum = int(request.get('min_energy', 6))
            approach_target = request.get('approach_until_boss_x')
            if approach_target is not None:
                approach_target = int(approach_target)
                if not 0 <= approach_target <= 255:
                    raise ValueError('approach_until_boss_x must be 0..255')
            if not 1 <= budget <= 8_000_000 or not 0 <= minimum <= 255:
                raise ValueError('Use 1..8M instructions and min_energy 0..255')
            state, zp = observe()
            if (state['level_index'], state['phase'], state['callback']) != (1, 7, 0x175e):
                raise ValueError('Vehicle final-boss rule requires level_index=1, phase=7, callback=$175E')

            used = 0
            fire_on = False
            fire_remaining = 10_000
            up_held = False
            up_elapsed = 0
            jump_latched = False
            jump_requests = 0
            jumps_observed = 0
            approaching = False
            stop_reason = None

            def decision(reason):
                record('decision', json.dumps({
                    'routine': 'vehicle_final_boss', 'reason': reason,
                    'instructions': used, 'remaining_hits': zp[0xf7],
                    'energy': state['energy'], 'player_x': zp[0xfe],
                    'boss_x': zp[0xfd], 'camera_column': zp[0x0d],
                    'camera_lock': zp[0x0c], 'approaching': approaching,
                    'approach_until_boss_x': approach_target,
                    'ball_active': zp[0xf0], 'ball_x': zp[0xf1],
                    'jump_state_64': zp[0x64], 'fire_on': fire_on,
                    'up_held': up_held}))

            def should_stop():
                if state['death']:
                    return 'observed_death'
                if state['level_index'] != 1:
                    return 'observed_level_change'
                if state['phase'] != 7:
                    return 'observed_phase_change'
                if state['callback'] != 0x175e:
                    return 'observed_callback_change'
                if zp[0xf7] == 0:
                    return 'observed_counter_zero'
                if state['energy'] < minimum:
                    return 'observed_energy_threshold'
                if used >= budget:
                    return 'instruction_budget'
                return None

            decision('start_with_fire_released')
            try:
                while True:
                    stop_reason = should_stop()
                    if stop_reason:
                        break
                    approach_now = (approach_target is not None
                                    and zp[0x0c] == 0 and zp[0xfd] > approach_target)
                    if approach_now != approaching:
                        approaching = approach_now
                        decision('approach_start' if approaching else 'approach_stop')
                    jumping = zp[0x64] != 0
                    if up_held and jumping:
                        up_held = False
                        jumps_observed += 1
                        decision('release_up_after_observed_jump')
                    elif up_held and up_elapsed >= 24_000:
                        up_held = False
                        stop_reason = 'jump_not_observed_within_pulse'
                        break

                    distance = int(zp[0xf1]) - int(zp[0xfe])
                    if not up_held and not jumping and (zp[0xf0] == 0 or distance < 0):
                        jump_latched = False
                    if (not up_held and not jumping and not jump_latched
                            and zp[0xf0] != 0 and 0 <= distance <= 32):
                        up_held = True
                        up_elapsed = 0
                        jump_latched = True
                        jump_requests += 1
                        decision('up_for_approaching_ground_ball')

                    if fire_remaining == 0:
                        fire_on = not fire_on
                        fire_remaining = 40_000 if fire_on else 10_000
                        decision('fire_press' if fire_on else 'fire_release')
                    set_input((16 if fire_on else 0) | (1 if up_held else 0)
                              | (8 if approaching else 0))
                    count = min(6000, fire_remaining, budget - used)
                    if up_held:
                        count = min(count, 24_000 - up_elapsed)
                    advance(count)
                    used += count
                    fire_remaining -= count
                    if up_held:
                        up_elapsed += count
                    state, zp = observe()
                decision(stop_reason)
            finally:
                # Only external joystick input; no time advance at the boundary.
                set_input(0)
            return {'routine': 'vehicle_final_boss', 'instructions': used,
                    'stop_reason': stop_reason, 'jump_requests': jump_requests,
                    'jumps_observed': jumps_observed, 'remaining_hits': zp[0xf7],
                    'approach_until_boss_x': approach_target,
                    'final_input_mask': 0, 'state': state,
                    'scope': 'Read-only observations and normal Device1 Port2 input; no state patches; strategy not yet validated'}

        def level3_row8_boss(request):
            """Ordinary jumps after an observed passing ball; fire at row8 height."""
            budget = int(request.get('max_instructions', 4_000_000))
            minimum = int(request.get('min_energy', 10))
            used = 0
            shots = []
            state, zp = observe()
            if (state['level_index'] != 2 or state['phase'] != 6
                    or state['callback'] != 0x1f72
                    or not 16 <= state['player_x'] <= 32):
                raise ValueError('Row8 rule requires level3/phase6/1F72 at X16..32')

            def tick(count=3000):
                nonlocal used, state, zp
                advance(count)
                used += count
                state, zp = observe()

            def stopped():
                return (state['level_index'] != 2 or state['phase'] != 6
                        or state['callback'] != 0x1f72 or state['death']
                        or state['energy'] < minimum or zp[0xf7] == 0
                        or used >= budget)

            set_input(2)
            while not stopped():
                if zp[0x16] or state['player_y'] != 0xbb or zp[0x17] or zp[0x2c]:
                    tick()
                    continue
                ball_passed = zp[0xf4] != 0 and zp[0xf3] < state['player_x'] - 5
                long_pause = zp[0xf4] == 0 and zp[0xf2] == 0 and zp[0xf1] >= 28
                if not (ball_passed or long_pause):
                    tick()
                    continue
                start = used
                reason = 'observed_ball_left_of_player' if ball_passed else 'observed_long_ground_pause'
                set_input(1)
                while not stopped() and used - start < 260_000:
                    tick()
                    if state['player_y'] == 0x9b and zp[0x16] in (0x1c, 0x08) and zp[0x17] == 0:
                        break
                if stopped():
                    break
                if not (state['player_y'] == 0x9b and zp[0x16] in (0x1c, 0x08)):
                    set_input(0)
                    raise RuntimeError('The ordinary jump did not expose the expected row8 firing window')
                before = {'instructions': used, 'height': state['player_y'],
                          'jump_counter': zp[0x16], 'hp': zp[0xf7],
                          'ball_x': zp[0xf3], 'ball_y': zp[0xf4], 'reason': reason}
                record('row8_firing_window', json.dumps(before))
                set_input(16)
                fire_start = used
                while not stopped() and not zp[0x17] and used - fire_start < 36_000:
                    tick()
                if stopped():
                    break
                if not zp[0x17] or zp[0x2d] != 8:
                    set_input(0)
                    raise RuntimeError('The new ordinary shot was not observed with row8')
                before.update({'shot_row': zp[0x2d], 'shot_active': zp[0x17],
                               'creation_instructions': used})
                shots.append(before)
                record('row8_shot_observed', json.dumps(before))
                set_input(2)
                while not stopped() and (zp[0x16] or state['player_y'] != 0xbb):
                    tick()
            set_input(0)
            return {'used_instructions': used, 'observed_row8_shots': shots,
                    'state': state, 'hp': zp[0xf7],
                    'scope': 'Normal external joystick only; all conditions read without game-state edits'}

        def level3_wave(request):
            """Choose ordinary ground-shot heights and isolated jump dodges."""
            budget = int(request.get('max_instructions', 4_000_000))
            minimum = int(request.get('min_energy', 6))
            used = 0
            shots = []
            jumps = []
            state, zp = observe()
            if (state['level_index'] != 2 or state['phase'] != 8
                    or state['callback'] != 0x193f
                    or not 16 <= state['player_x'] <= 32 or zp[0x11] != 0
                    or 4 * state['camera_column'] + state['player_x'] >= 0x2e5):
                raise ValueError('Wave rule requires level3/phase8/193F, X16..32, facing right below the climb zone')

            def tick(count=3000):
                nonlocal used, state, zp
                advance(count)
                used += count
                state, zp = observe()

            def stopped():
                return (state['level_index'] != 2 or state['phase'] != 8
                        or state['callback'] != 0x193f or state['death']
                        or state['energy'] < minimum or used >= budget)

            set_input(2)
            while not stopped():
                if zp[0x16] or state['player_y'] != 0xbb:
                    tick()
                    continue
                px = state['player_x']
                targets = [(i, zp[0xf8+i], zp[0xf2+i]) for i in range(6)
                           if zp[0xf2+i] and zp[0xe7+i] == 0]
                unshootable_near = [(i, x, y) for i, x, y in targets
                    if 188 <= y <= 213 and not 193 <= y <= 210
                    and px - 4 <= x <= px + 28]
                upper_in_jump_path = [(i, x, y) for i, x, y in targets
                    if 130 <= y <= 187 and px - 8 <= x <= px + 80]
                if unshootable_near and not upper_in_jump_path and zp[0x2b] == 0:
                    event = {'instructions': used, 'targets': unshootable_near,
                             'player_x': px, 'energy': state['energy']}
                    record('wave8_normal_jump', json.dumps(event))
                    jumps.append(event)
                    set_input(1)
                    start = used
                    while not stopped() and zp[0x16] == 0 and used - start < 30_000:
                        tick()
                    set_input(2)
                    continue
                if zp[0x17] or zp[0x2c]:
                    tick()
                    continue
                candidates = sorted((x, i, y) for i, x, y in targets
                                    if x > px + 4 and 193 <= y <= 210)
                if not candidates:
                    tick()
                    continue
                tx, index, ty = candidates[0]
                row = 12 if ty <= 202 else 13
                if row == 12 and any(180 <= y <= 192 and px-8 <= x <= px+8
                                     for _, x, y in targets):
                    tick()
                    continue
                event = {'instructions': used, 'slot': index, 'target_x': tx,
                         'target_y': ty, 'expected_row': row}
                record('wave8_aim', json.dumps(event))
                set_input(16 if row == 12 else 18)
                start = used
                while not stopped() and not zp[0x17] and not zp[0x2c] and used - start < 36_000:
                    tick()
                if not stopped() and (zp[0x17] or zp[0x2c]):
                    event.update({'observed_row': zp[0x2d], 'shot_active': zp[0x17],
                                  'creation_instructions': used})
                    record('wave8_shot_observed', json.dumps(event))
                    shots.append(event)
                set_input(2)
            set_input(0)
            return {'used_instructions': used, 'observed_shots': shots,
                    'normal_jumps': jumps, 'state': state,
                    'scope': 'Ordinary external joystick, target observations only, no game-state edits'}

        def level4_columns(request):
            """D2 phase2: walk through observed inactive columns, normal charge fire."""
            budget = int(request.get('max_instructions', 3_000_000))
            minimum = int(request.get('min_energy', 12))
            if not 1 <= budget <= 8_000_000:
                raise ValueError('Use 1..8M instructions')
            state, zp = observe()
            if (state['level_index'], state['phase'], state['callback']) != (3, 2, 0x299a):
                raise ValueError('Column rule requires Level4 phase2/$299A')
            used = 0
            release = False
            last_motion = None
            while (used < budget and state['level_index'] == 3 and state['phase'] == 2
                   and state['callback'] == 0x299a and not state['death']
                   and state['energy'] >= minimum):
                px = zp[0xfe]
                # Slots behind the player are harmless for this forward crossing.
                ahead = [(zp[0xfb+i], i, zp[0xf3+i], zp[0xf6+i])
                         for i in range(3) if zp[0xfb+i] + 7 >= px]
                move = True
                reason = 'approach_or_clear'
                target = min(ahead) if ahead else None
                if target:
                    x, slot, active, timer = target
                    gap = x - px
                    if 8 < gap <= 14:
                        # Two ordinary input updates of margin beyond the 16-wide zone.
                        move = active == 0 and timer >= gap + 11
                        reason = 'inactive_crossing_window' if move else 'wait_outside_column'
                    elif -7 <= gap <= 8:
                        # Continue the committed ordinary crossing; stopping inside is worse.
                        reason = 'crossing_column'
                if release:
                    fire = False
                    if zp[0x88] == 0:
                        release = False
                elif zp[0x88] >= 30 and zp[0x17] == 0:
                    release = True
                    fire = False
                    record('column_normal_release', json.dumps({'instructions': used,
                           'charge': zp[0x88], 'player_x': px, 'camera': zp[0x0d]}))
                else:
                    fire = True
                mask = (8 if move else 0) | (16 if fire else 0)
                if (move, reason) != last_motion:
                    record('column_motion_decision', json.dumps({'instructions': used,
                           'move': move, 'reason': reason, 'column': target,
                           'player_x': px, 'energy': state['energy']}))
                    last_motion = (move, reason)
                set_input(mask)
                advance(3000)
                used += 3000
                state, zp = observe()
            set_input(0)
            return {'used_instructions': used, 'state': state,
                    'scope': 'Read-only phase/column observations and ordinary external input only'}

        def level4_final_boss(request):
            """D2 final boss: charge, ordinary side steps, right-facing release."""
            budget = int(request.get('max_instructions', 4_000_000))
            minimum = int(request.get('min_energy', 6))
            if not 1 <= budget <= 8_000_000:
                raise ValueError('Use 1..8M instructions')
            state, zp = observe()
            if ((state['level_index'], state['phase'], state['callback']) != (3, 7, 0x1b57)
                    or not zp[0x0c] or not 16 <= zp[0xfe] < zp[0xfd] <= 112):
                raise ValueError('Final-boss rule requires actual Level4 locked arena, player left of boss')
            used = 0
            target = None
            release = False
            events = []
            previous_hp = zp[0xf8]
            while (used < budget and state['level_index'] == 3 and state['phase'] == 7
                   and state['callback'] == 0x1b57 and not state['death']
                   and state['energy'] >= minimum and zp[0xf8] < 128 and not zp[0xf7]):
                px, bx, by = zp[0xfe], zp[0xf3], zp[0xf4]
                if zp[0xf8] != previous_hp:
                    event = {'instructions': used, 'from': previous_hp, 'to': zp[0xf8],
                             'energy': state['energy'], 'damage': zp[0x8c]}
                    events.append(event); record('d2_final_hit_observed', json.dumps(event))
                    previous_hp = zp[0xf8]
                if target is not None and abs(px - target) <= 1:
                    target = None
                if by and target is None:
                    drift = zp[0xed] if zp[0xed] < 128 else zp[0xed] - 256
                    until_contact = max(0, math.ceil((188 - by) / 3))
                    predicted = bx if zp[0xec] else bx - drift * until_contact
                    if px - 8 <= predicted <= px + 8 or (by >= 188 and px-8 <= bx <= px+8):
                        upper = min(88, zp[0xfd] - 12)
                        desired = predicted - 18 if px <= predicted else predicted + 18
                        target = max(16, min(upper, desired))
                        if abs(target - px) < 8:
                            other = predicted + 18 if desired < px else predicted - 18
                            target = max(16, min(upper, other))
                        record('d2_final_evade', json.dumps({'instructions': used,
                               'player_x': px, 'ball_x': bx, 'ball_y': by,
                               'predicted_x_at_standing_height': predicted,
                               'target_x': target, 'fade': zp[0xec]}))
                direction = 0
                if target is not None:
                    direction = 4 if target < px else 8
                threshold = 1 if zp[0xf8] == 0 else 30
                if direction:
                    mask = direction | 16
                    release = False
                elif zp[0x11] != 0:
                    # Down suppresses horizontal motion while ordinary Right turns the figure.
                    mask = 26
                    release = False
                elif release:
                    mask = 2
                    if zp[0x88] == 0:
                        release = False
                elif zp[0x88] >= threshold and zp[0x17] == 0:
                    mask = 2
                    release = True
                    record('d2_final_normal_release', json.dumps({'instructions': used,
                           'charge': zp[0x88], 'remaining_budget': zp[0xf8],
                           'player_x': px, 'boss_x': zp[0xfd]}))
                else:
                    mask = 18
                set_input(mask)
                advance(3000)
                used += 3000
                state, zp = observe()
            set_input(0)
            return {'used_instructions': used, 'observed_hits': events,
                    'remaining_budget': zp[0xf8], 'death_animation': zp[0xf7],
                    'state': state, 'scope': 'Read-only observations and ordinary joystick only'}

        def level5_first_boss(request):
            """E2 first boss: standing charge shots and early normal horizontal-ball jumps."""
            budget = int(request.get('max_instructions', 3_000_000))
            minimum = int(request.get('min_energy', 12))
            if not 1 <= budget <= 8_000_000:
                raise ValueError('Use 1..8M instructions')
            state, zp = observe()
            if ((state['level_index'], state['phase'], state['callback']) != (4, 0, 0x2bd4)
                    or not 16 <= zp[0xfe] <= 40 or zp[0x11]):
                raise ValueError('First-boss rule requires actual Level5 phase0, right-facing X16..40')
            used = 0
            release = False
            starting_jump = False
            previous_hp = zp[0xf5]
            hits = []
            jumps = []
            while (used < budget and state['level_index'] == 4 and state['phase'] == 0
                   and state['callback'] == 0x2bd4 and not state['death']
                   and state['energy'] >= minimum):
                hp = zp[0xf5]
                if hp != previous_hp:
                    event = {'instructions': used, 'from': previous_hp, 'to': hp,
                             'energy': state['energy'], 'row': zp[0x2d], 'damage': zp[0x8c]}
                    hits.append(event); record('e2_first_hit_observed', json.dumps(event))
                    previous_hp = hp
                active_boss = hp < 128
                grounded = zp[0x16] == 0 and zp[0xff] == 0xbb
                if starting_jump and not grounded:
                    starting_jump = False
                ball_close = zp[0xf1] and zp[0xfe]-5 <= zp[0xf0] <= zp[0xfe]+38
                if starting_jump and grounded and not ball_close:
                    # Initial scripted movement can defer normal input processing.
                    # Do not carry an obsolete Up request into the later active phase.
                    starting_jump = False
                    record('e2_first_cancel_stale_jump', json.dumps({'instructions': used,
                           'ball_x': zp[0xf0], 'ball_y': zp[0xf1]}))
                if grounded and ball_close and zp[0x2b] == 0 and not starting_jump:
                    starting_jump = True
                    release = False
                    event = {'instructions': used, 'player_x': zp[0xfe],
                             'ball_x': zp[0xf0], 'energy': state['energy']}
                    jumps.append(event); record('e2_first_normal_jump', json.dumps(event))
                if starting_jump:
                    mask = 1 | (16 if active_boss else 0)
                elif not active_boss:
                    mask = 0
                    release = False
                elif not grounded:
                    mask = 16
                    release = False
                elif release:
                    mask = 0
                    if zp[0x88] == 0:
                        release = False
                else:
                    threshold = 1 if hp == 0 else (18 if hp < 3 else 30)
                    if zp[0x88] >= threshold and zp[0x17] == 0:
                        release = True
                        mask = 0
                        record('e2_first_standing_release', json.dumps({'instructions': used,
                               'remaining_budget': hp, 'charge': zp[0x88], 'height': zp[0xff]}))
                    else:
                        mask = 16
                set_input(mask)
                advance(3000)
                used += 3000
                state, zp = observe()
            set_input(0)
            return {'used_instructions': used, 'observed_hits': hits, 'normal_jumps': jumps,
                    'state': state, 'scope': 'Read-only observations and ordinary joystick only'}

        def level5_second_boss(request):
            """Read actual projectiles/charge, issue ordinary charged jump shots only."""
            budget = int(request.get('max_instructions', 6_000_000))
            minimum = int(request.get('min_energy', 10))
            if not 1 <= budget <= 8_000_000:
                raise ValueError('Use 1..8M instructions')
            state, zp = observe()
            if (state['level_index'] != 4 or state['callback'] != 0x27a2
                    or not 16 <= zp[0xfe] <= 40 or zp[0x11]):
                raise ValueError('Requires actual E2 second boss, right-facing X16..40')
            used = 0; starting_jump = False; releasing = False
            previous_hp = zp[0xf7]; previous_energy = zp[0x33]
            hits = []; jumps = []; releases = []
            while (used < budget and state['level_index'] == 4
                    and state['callback'] == 0x27a2 and not state['death']
                    and not zp[0x37] and state['energy'] >= minimum):
                hp = zp[0xf7]
                if hp != previous_hp or zp[0x33] != previous_energy:
                    event = {'instructions': used, 'hp_from': previous_hp, 'hp_to': hp,
                        'energy_from': previous_energy, 'energy_to': zp[0x33],
                        'row': zp[0x2d], 'damage': zp[0x8c], 'player_y': zp[0xff],
                        'ball1': [zp[0xeb], zp[0xec], zp[0xe8], zp[0xe5]],
                        'ball2': [zp[0xf3], zp[0xf4], zp[0xf2]]}
                    hits.append(event); record('e2_second_observed_event', json.dumps(event))
                    print(json.dumps({'progress': event}), flush=True)
                    if hp != previous_hp:
                        path = out / f'hp_{hp:03d}_{used:07d}.vsf'
                        record(f'dump "{path}"', vice.snapshot(path))
                    previous_hp = hp; previous_energy = zp[0x33]
                grounded = zp[0x16] == 0 and zp[0xff] == 0xbb
                active_boss = zp[0xfa] == 0 and hp < 128
                dx1 = zp[0xeb] - zp[0xfe]
                dx2 = zp[0xf3] - zp[0xfe]
                threat1 = zp[0xe5] == 0 and -5 <= dx1 <= max(52, zp[0xe8] * 8 + 15)
                threat2 = -5 <= dx2 <= 30 and zp[0xf4] >= 0xb4
                ready = active_boss and zp[0x88] >= 30 and zp[0x17] == 0
                if starting_jump and not grounded:
                    starting_jump = False
                if starting_jump and grounded and not (ready or threat1 or threat2):
                    starting_jump = False
                if grounded and zp[0x2b] == 0 and not starting_jump and (ready or threat1 or threat2):
                    starting_jump = True
                    event = {'instructions': used, 'charge': zp[0x88], 'hp': hp,
                        'ball1': [zp[0xeb], zp[0xec], zp[0xe8], zp[0xe5]],
                        'ball2': [zp[0xf3], zp[0xf4], zp[0xf2]],
                        'reason': 'charged_attack' if ready else 'ordinary_projectile_avoidance'}
                    jumps.append(event); record('e2_second_normal_jump', json.dumps(event))
                if starting_jump:
                    mask = 1 | (16 if active_boss else 0)
                elif releasing:
                    mask = 0
                    if zp[0x88] == 0:
                        releasing = False
                elif active_boss and not grounded and zp[0xff] <= 0xa7 and ready:
                    releasing = True; mask = 0
                    event = {'instructions': used, 'hp': hp, 'height': zp[0xff], 'charge': zp[0x88]}
                    releases.append(event); record('e2_second_high_release', json.dumps(event))
                elif active_boss:
                    mask = 16
                else:
                    mask = 2 if grounded else 0
                set_input(mask); advance(3000); used += 3000
                state, zp = observe()
            set_input(0)
            return {'used_instructions': used, 'events': hits, 'normal_jumps': jumps,
                    'releases': releases, 'state': state,
                    'scope': 'Normal Device1 inputs and read-only observations; no game RAM or CPU edits'}

        def level5_arc_boss(request):
            """E2 phase2 only: observe both existing arcs before ordinary charged jumps."""
            budget = int(request.get('max_instructions', 3_000_000))
            minimum = int(request.get('min_energy', 10))
            if not 1 <= budget <= 8_000_000:
                raise ValueError('Use 1..8M instructions')
            state, zp = observe()
            if ((state['level_index'], state['phase'], state['callback']) != (4, 2, 0x223a)
                    or not 16 <= zp[0xfe] <= 40 or zp[0x11] or zp[0xfd] < 132):
                raise ValueError('Arc rule requires actual E2 phase2, right-facing X16..40, bossX>=132')
            # Heights observed natively in the selected E2 phase0 ordinary jump.
            # This predicts external-input choices; it never writes simulated values to VICE.
            heights = [187, 187, 182, 177, 173, 169, 165, 161, 158, 155,
                       152, 149, 146, 144, 142, 140, 139, 138, 137, 137,
                       137, 138, 139, 140, 142, 144, 146, 149, 152, 155,
                       158, 161, 165, 169, 173, 177, 182, 187, 187, 187, 187]
            used = 0
            jumping_request = False
            release = False
            previous_hp = zp[0xf1]
            hits = []

            def forecast():
                balls = []
                for offset in (0, 2):
                    velocity = zp[0xe3+offset]
                    balls.append({'x': zp[0xec+offset], 'y': zp[0xed+offset],
                        'vx': zp[0xe4+offset],
                        'vy': velocity if velocity < 128 else velocity - 256,
                        'timer': zp[0xe0+offset], 'fade': zp[0xe8+offset],
                        'fade_timer': zp[0xe7+offset], 'inactive': False})
                jump_scores = [0, 0, 0]
                ground_score = 0
                urgent = 0
                px = zp[0xfe]
                for frame in range(40):
                    for ball in balls:
                        if ball['inactive'] or not ball['y']:
                            continue
                        if px - 7 <= ball['x'] <= px + 7:
                            if 178 <= ball['y'] <= 222:
                                ground_score += 1
                                urgent += int(frame <= 12)
                            for delay in range(3):
                                height = heights[max(0, frame-delay)]
                                if height - 9 <= ball['y'] <= height + 35:
                                    jump_scores[delay] += 1
                    for ball in balls:
                        if ball['inactive']:
                            continue
                        ball['timer'] = (ball['timer'] - 1) & 255
                        if ball['timer'] == 0:
                            ball['timer'] = 4
                            ball['vy'] -= 1
                        if ball['fade']:
                            ball['fade_timer'] -= 1
                            if ball['fade_timer'] <= 0:
                                ball['fade_timer'] = 5
                                ball['fade'] -= 1
                                if not ball['fade']:
                                    # At X<=40, a fresh normal spawn at bossX>=132
                                    # cannot enter this 40-update horizontal horizon.
                                    ball['inactive'] = True
                        else:
                            carry = int(ball['x'] >= ball['vx'])
                            ball['x'] = (ball['x'] - ball['vx']) & 255
                            ball['y'] = (ball['y'] - ball['vy'] - (1-carry)) & 255
                            if ball['y'] >= 208:
                                ball['fade'] = 8
                                ball['fade_timer'] = 4
                return max(jump_scores), ground_score, urgent

            while (used < budget and state['level_index'] == 4 and state['phase'] == 2
                   and state['callback'] == 0x223a and not state['death']
                   and state['energy'] >= minimum):
                if zp[0xfd] < 132 or not 16 <= zp[0xfe] <= 40:
                    raise RuntimeError('Observed positions left the prepared arc-prediction scope')
                hp = zp[0xf1]
                active = hp < 128
                if hp != previous_hp:
                    event = {'instructions': used, 'from': previous_hp, 'to': hp,
                             'energy': state['energy'], 'row': zp[0x2d], 'damage': zp[0x8c]}
                    hits.append(event); record('e2_arc_hit_observed', json.dumps(event))
                    previous_hp = hp
                grounded = zp[0x16] == 0 and zp[0xff] == 0xbb
                threshold = 1 if hp == 0 else 30
                if jumping_request and not grounded:
                    jumping_request = False
                if grounded:
                    jump_score, ground_score, urgent = forecast()
                    wants_attack = active and zp[0x88] >= threshold and zp[0x17] == 0
                    should_jump = ((wants_attack and jump_score == 0)
                                   or (urgent and jump_score <= ground_score))
                    if should_jump and zp[0x2b] == 0 and not jumping_request:
                        jumping_request = True
                        record('e2_arc_normal_jump', json.dumps({'instructions': used,
                               'charge': zp[0x88], 'jump_contact_score': jump_score,
                               'ground_contact_score': ground_score, 'urgent': urgent,
                               'balls': list(zp[0xec:0xf0])}))
                    elif jumping_request and not should_jump:
                        jumping_request = False
                if jumping_request:
                    mask = 1 | (16 if active else 0)
                    release = False
                elif not active:
                    mask = 0
                    release = False
                elif release:
                    mask = 0
                    if zp[0x88] == 0:
                        release = False
                elif (zp[0x88] >= threshold and zp[0x17] == 0 and zp[0x16]
                      and 158 <= zp[0xff] <= 169):
                    mask = 0
                    release = True
                    record('e2_arc_normal_release', json.dumps({'instructions': used,
                           'charge': zp[0x88], 'height': zp[0xff], 'jump': zp[0x16],
                           'remaining_budget': hp}))
                else:
                    mask = 16
                set_input(mask)
                advance(3000)
                used += 3000
                state, zp = observe()
            set_input(0)
            return {'used_instructions': used, 'observed_hits': hits, 'state': state,
                    'scope': 'Read-only arc estimates select ordinary external joystick inputs only'}

        def level5_alternating_input(request):
            """Actual E2 phase3 approach/handhold callbacks; never a phase-select shortcut."""
            budget = int(request.get('max_instructions', 2_000_000))
            minimum = int(request.get('min_energy', 1))
            if not 1 <= budget <= 8_000_000:
                raise ValueError('Use 1..8M instructions')
            state, zp = observe()
            callbacks = (0x1ce3, 0x2017)
            if (state['level_index'] != 4 or state['phase'] != 3
                    or state['callback'] not in callbacks):
                raise ValueError('Alternation requires actual E2 phase3 approach/handhold callback')
            used = 0
            accepted = []
            previous = None
            stop_reason = None
            while (used < budget and state['level_index'] == 4 and state['phase'] == 3
                   and state['callback'] in callbacks and not state['death']
                   and state['energy'] >= minimum):
                if zp[0xf1]:
                    if zp[0x7b] == 0 or zp[0x7a] not in (0, 1):
                        stop_reason = 'observed_expired_handhold'
                        break
                    if previous is not None and zp[0x7a] != previous:
                        event = {'instructions': used, 'state': zp[0x7a], 'timer': zp[0x7b],
                                 'camera': zp[0x0d], 'player_x': zp[0xfe]}
                        accepted.append(event); record('e2_alternation_accepted', json.dumps(event))
                    previous = zp[0x7a]
                    mask = 4 if zp[0x7a] == 0 else 8
                else:
                    mask = 8
                    previous = None
                set_input(mask)
                advance(3000)
                used += 3000
                state, zp = observe()
            set_input(0)
            return {'used_instructions': used, 'accepted_switches': accepted,
                    'stop_reason': stop_reason, 'state': state,
                    'scope': 'Alternating ordinary Left and Right; no simultaneous opposing inputs or state edits'}

        configure()
        print(json.dumps({'ready': True, 'input_method': 'normal-device1'}), flush=True)
        for line in sys.stdin:
            try:
                request = json.loads(line)
                if request.get('quit'):
                    break
                if 'joystick' in request:
                    result = set_input(int(request['joystick']))
                elif 'keys' in request:
                    set_input(0)
                    serial += 1
                    audit = keyboard(vice, request['keys'], out / 'keyboard-input', f'key-{serial:06d}', keep_snapshots=False)
                    result = {'keys': audit['keys'], 'all_other_snapshot_bytes_equal': audit['all_other_snapshot_bytes_equal'], 'cpu_registers_and_time_equal': audit['cpu_registers_and_time_equal']}
                    record('keyboard_keys', json.dumps(result))
                elif 'step' in request:
                    count = int(request['step'])
                    result = advance(count, request.get('timeout', 30))
                elif request.get('observe'):
                    result, _ = observe()
                elif 'checkpoint' in request:
                    result = evidence(request['checkpoint'])
                elif 'until_pc' in request:
                    result = until_pc(request)
                elif request.get('highscore_name'):
                    result = highscore_name(request)
                elif request.get('blue_orb'):
                    result = blue_orb(request)
                elif request.get('vehicle_final_boss'):
                    result = vehicle_final_boss(request)
                elif request.get('level3_row8_boss'):
                    result = level3_row8_boss(request)
                elif request.get('level3_wave'):
                    result = level3_wave(request)
                elif request.get('level4_columns'):
                    result = level4_columns(request)
                elif request.get('level4_final_boss'):
                    result = level4_final_boss(request)
                elif request.get('level5_first_boss'):
                    result = level5_first_boss(request)
                elif request.get('level5_second_boss'):
                    result = level5_second_boss(request)
                elif request.get('level5_arc_boss'):
                    result = level5_arc_boss(request)
                elif request.get('level5_alternating_input'):
                    result = level5_alternating_input(request)
                elif 'pattern' in request:
                    pattern = request['pattern']
                    repeat = int(request.get('repeat', 1))
                    if not 1 <= repeat <= 100 or not isinstance(pattern, list) or not pattern:
                        raise ValueError('Use1..100 repeats of a nonempty ordinary input pattern')
                    if sum(int(a['instructions']) for a in pattern) * repeat > 8_000_000:
                        raise ValueError('Keep one bounded pattern request below8M instructions')
                    state, zp = observe()
                    completed = 0
                    stop_reason = None

                    def should_stop():
                        if state['death']:
                            return 'observed_death'
                        if 'while_phase' in request and state['phase'] != int(request['while_phase']):
                            return 'observed_phase_change'
                        if 'while_level' in request and state['level_index'] != int(request['while_level']):
                            return 'observed_level_change'
                        if 'while_callback' in request:
                            expected = request['while_callback']
                            expected = int(expected, 0) if isinstance(expected, str) else int(expected)
                            if state['callback'] != expected:
                                return 'observed_callback_change'
                        if 'min_energy' in request and state['energy'] < int(request['min_energy']):
                            return 'observed_energy_threshold'
                        if 'stop_camera_at' in request and state['camera_column'] >= int(request['stop_camera_at']):
                            return 'observed_camera_target'
                        if 'stop_counter_zero' in request and zp[int(request['stop_counter_zero'])] == 0:
                            return 'observed_counter_zero'
                        if 'stop_counter_negative' in request and zp[int(request['stop_counter_negative'])] >= 128:
                            return 'observed_counter_underflow'
                        if 'stop_player_x_at_least' in request and state['player_x'] >= int(request['stop_player_x_at_least']):
                            return 'observed_player_x_target'
                        if 'stop_player_x_at_most' in request and state['player_x'] <= int(request['stop_player_x_at_most']):
                            return 'observed_player_x_target'
                        if 'stop_player_y' in request and state['player_y'] == int(request['stop_player_y']):
                            return 'observed_player_y_target'
                        if 'stop_zp' in request and all(zp[int(address, 0)] == int(value)
                                for address, value in request['stop_zp'].items()):
                            return 'observed_zero_page_target'
                        return None

                    for _ in range(repeat):
                        stop_reason = should_stop()
                        if stop_reason:
                            break
                        for action in pattern:
                            set_input(int(action['joystick']))
                            advance(int(action['instructions']))
                            state, zp = observe()
                            stop_reason = should_stop()
                            if stop_reason:
                                break
                        if stop_reason:
                            break
                        completed += 1
                    result = {'completed_patterns': completed, 'stop_reason': stop_reason,
                              'state': state}
                elif 'cmd' in request:
                    command = request['cmd'].strip()
                    word = command.split(' ', 1)[0]
                    if (word not in {'dump', 'screenshot', 'm', 'd', 'r', 'bank', 'delete', 'attach', 'detach'}
                            or (word == 'r' and command != 'r') or '\n' in command or ';' in command):
                        raise ValueError('Only monitor reads, evidence saves, checkpoint clearing and disk attachment are supported')
                    result = vice.command(command, request.get('timeout', 10))
                    record(command, result)
                else:
                    raise ValueError('Expected joystick, step, cmd, or quit')
                print(json.dumps({'ok': True, 'response': result}), flush=True)
            except Exception as error:
                print(json.dumps({'ok': False, 'error': str(error)}), flush=True)


if __name__ == '__main__':
    main()
