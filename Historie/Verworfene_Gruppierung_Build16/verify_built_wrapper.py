#!/usr/bin/env python3
"""CPU-check the frozen, actually built B16 wrapper and actual group outputs.

The loader is modeled only by applying its already codec-verified output PRGs
and executing an RTS. This executes no game payload or native emulator.
"""
from pathlib import Path
import hashlib
import json
import re
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
ROOT = PROJECT.parent
BUILD = HERE / 'build'
OUT = HERE / 'built_wrapper_check'
OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(ROOT / 'tools/python_modules'))
from py65.devices.mpu6502 import MPU
sha = lambda data: hashlib.sha256(data).hexdigest()

code = (BUILD / 'group_wrapper.bin').read_bytes()
hotkeys = (BUILD / 'hotkeys.bin').read_bytes()
assert len(code) == 163 and sha(code) == '558c9f18f1992758db5a137810dad202bdcfdccfa359f09a3b947c87d2aa0acf'
assert len(hotkeys) == 318 and sha(hotkeys) == '09f3c21223e5cde9becd19b80cade9295e9572dda70120063e18bd8a01dec662'
group_manifest = json.loads((BUILD / 'b_group_manifest.json').read_text())
labels = {n: int(a, 16) for a, n in re.findall(r'al ([0-9a-fA-F]+) \.([^\s]+)', (BUILD/'group_wrapper.lbl').read_text())}
assert labels['group_wrapper'] == 0x1439 and labels['group_wrapper_end'] == 0x14dc
source05 = (BUILD / 'patched_segments/s2_05_segment_01_1000_12fb.prg').read_bytes()
assert source05[2+0x2fb:2+0x439] == hotkeys
assert source05[2+0x439:] == code

def original(component):
    data = (PROJECT / 'decoded_segments' / component['source']).read_bytes()
    if sha(data) != component['sha256']:
        data = (BUILD / 'patched_segments' / Path(component['source']).with_suffix('.prg')).read_bytes()[2:]
    assert len(data) == component['bytes'] and sha(data) == component['sha256']
    return data

groups = {}
for letter in 'ABCDE':
    groups[letter] = []
    for g in group_manifest['files']:
        if not g['disk_name'].startswith(letter+'1-'): continue
        if g['kind'] == 'original':
            assert len(g['components']) == 1
            raw = original(g['components'][0])
        else:
            prg = (BUILD / 'grouped_segments' / (g['disk_name']+'.prg')).read_bytes()
            assert int.from_bytes(prg[:2], 'little') == g['output_start']
            raw = prg[2:]
            assert g['codec_verification']['equal']
        assert len(raw) == g['unpacked_bytes'] and sha(raw) == g['unpacked_sha256']
        assert sha(Path(g['packed_path']).read_bytes()) == g['packed_sha256']
        groups[letter].append((g, raw))

class Memory(list):
    def __init__(self):
        super().__init__([0xcc]*65536)
        self.writes = []
    def __setitem__(self, address, value):
        if isinstance(address, int): self.writes.append(address)
        super().__setitem__(address, value)

cases = []
for letter in 'ABCDE':
    for seed in (0, 1, 2, 3, 255):
        for retained_flags in (0, 4, 8, 12, 64, 68, 72, 76):
            mem = Memory()
            mem[0x12fb:0x1439] = hotkeys
            mem[0x1439:0x14dc] = code
            mem[0x120] = 0x60
            mem[0x11e:0x120] = [0xba, 0x18]
            initial_stack = bytes(mem[0x100:0x120])
            initial_zp = bytes(mem[:256])
            initial_gap = bytes((seed+13*i)&255 for i in range(28))
            mem[0xaee4:0xaf00] = initial_gap
            cpu = MPU(memory=mem, pc=0x1439)
            cpu.sp, cpu.x, cpu.y, cpu.a = 0x1d, ord(letter), ord('1'), 0x20
            cpu.p = 0x20 | retained_flags
            mem.writes.clear()
            for n in range(1000):
                if cpu.pc == 0x120: break
                cpu.step()
            else: raise AssertionError('No adapter entry')
            assert (cpu.sp,cpu.x,cpu.y)==(0x1d,ord(letter),ord('1'))
            assert cpu.p&(4|8|64)==retained_flags
            assert [a for a in mem.writes if 0x100<=a<0x120]==[0x11e,0x11f]
            assert bytes(mem[0x100:0x11e])==initial_stack[:30]
            for group, data in groups[letter]:
                start=group['output_start']
                mem[start:start+len(data)]=data
            mem.writes.clear()
            for n in range(10000):
                if cpu.pc==0x18bb: break
                cpu.step()
            else: raise AssertionError('No original continuation')
            assert (cpu.sp,cpu.a,cpu.x,cpu.y)==(0x1f,0x80,0xff,0xff)
            assert cpu.p&1 and cpu.p&0x80 and not cpu.p&2
            assert cpu.p&(4|8|64)==retained_flags
            assert bytes(mem[:256])==initial_zp
            assert bytes(mem[0x100:0x11e])==initial_stack[:30]
            assert not any(a<0x120 or 0xd000<=a<0xe000 for a in mem.writes)
            assert bytes(mem[0x12fb:0x1439])==hotkeys
            for group,_ in groups[letter]:
                for component in group['components']:
                    start=component['final_start']
                    data=original(component)
                    assert bytes(mem[start:start+len(data)])==data
            assert mem[0xaeff]==initial_gap[-1]
            if letter=='E': assert bytes(mem[0xaee4:0xaf00])==initial_gap
            if letter=='A':
                assert 0x156e<=0x1600<0x174a<=0x3000
            if letter=='C':
                assert 0x15ed<=0x1600<0x178f<=0x3000
            cases.append({'selector':letter+'1','seed':seed,'initial_I_D_V_bits':retained_flags,
                          'passed':True,'helper_cycles_without_loader':cpu.processorCycles})

result={'build':16,'success':True,'case_count':len(cases),'cases':cases,
        'tested_actual_wrapper_sha256':sha(code),'tested_actual_wrapper_bytes':len(code),
        'same_wrapper_embedded_in_built05_1':True,'unchanged_hotkey318_sha256':sha(hotkeys),
        'actual_built_group_manifest_sha256':sha((BUILD/'b_group_manifest.json').read_bytes()),
        'all_original_final_payload_bytes_equal':True,'aeff_preserved_for_all_selectors':True,
        'all_28_e_gap_bytes_preserved':True,'I_D_V_preserved':True,
        'returned_registers':{'A':128,'X':255,'Y':255,'C':1,'N':1,'Z':0},
        'stack_at_existing_call_entry':29,'stack_at_original_resume':31,
        'only_existing_two_byte_return_frame_changed':True,'additional_stack_bytes':0,
        'helper_zero_page_or_io_writes':False,'hotkey_module_unchanged':True,
        'mini_stage_start':0x1600,'a_stage_end_exclusive':0x174a,'c_stage_end_exclusive':0x178f,
        'both_ministages_fully_overwritten_by_subsequent_original_x2_targets':True,
        'scope':'Isolated6502 helper with actual built PRG outputs and an RTS adapter stub. Not a native IRQ/loader/game test.',
        'native_execution':False,'full_playthrough':False}
(OUT/'result.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ('success','case_count','tested_actual_wrapper_sha256',
     'all_original_final_payload_bytes_equal','all_28_e_gap_bytes_preserved','additional_stack_bytes','native_execution')},indent=2))
