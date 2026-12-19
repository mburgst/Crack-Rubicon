#!/usr/bin/env python3
"""Validate Dali v0.3 in-place files using its actual 6510 depacker.

This executes only the generic Dali codec, never the unpacked payload. The
caller supplies expected bytes and an address. The payload is treated as data.
"""
from pathlib import Path
import hashlib
import re
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'tools/python_modules'))
from py65.devices.mpu6502 import MPU
SOURCE=HERE/'vendor-dali-v03/dzx0_dali.asm'
ACME=HERE/'build_tools/acme/usr/bin/acme'
WORK=HERE/'codec_verifier'

def verify(packed,expected,target):
    if not 0<=target<65536 or target+len(expected)>65536:
        raise ValueError('Expected output wraps 16-bit memory')
    if target<0x500:
        raise ValueError('This isolated codec harness reserves $0000-$04ff')
    source=int.from_bytes(packed[:2],'little')
    if int.from_bytes(packed[2:4],'big')!=target:
        raise ValueError('Unexpected Dali destination header')
    if source+len(packed)-2!=target+len(expected):
        raise ValueError('In-place packed endpoint does not match raw endpoint')
    WORK.mkdir(exist_ok=True)
    asm=SOURCE.read_text()
    asm=re.sub(r'^INPLACE\s*=\s*0$','INPLACE = 1',asm,flags=re.M)
    asm=re.sub(r'^SETUP_LZ_DST\s*=\s*0$','SETUP_LZ_DST = 1',asm,flags=re.M)
    (WORK/'configured_depacker.asm').write_text(asm)
    runner=f'''!cpu 6510
* = $0200
entry:
    sei
    cld
    lda #$35
    sta $01
    ldx #${source&255:02x}
    lda #${source>>8:02x}
    jsr depack
success:
    jmp success
* = $0300
depack:
!source "configured_depacker.asm"
depack_end:
'''
    (WORK/'runner.asm').write_text(runner)
    p=subprocess.run([str(ACME),'-f','cbm','-l','runner.labels','-o','runner.prg','runner.asm'],cwd=WORK,capture_output=True,text=True)
    p.check_returncode()
    labels={k:int(v,16) for k,v in re.findall(r'\b([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*\$([a-fA-F0-9]+)',(WORK/'runner.labels').read_text())}
    memory=[0]*65536
    for blob in [(WORK/'runner.prg').read_bytes(),packed]:
        addr=int.from_bytes(blob[:2],'little');memory[addr:addr+len(blob)-2]=blob[2:]
    cpu=MPU(memory=memory,pc=labels['entry']); lax=0
    for steps in range(4000000):
        if cpu.pc==labels['success']:break
        op=memory[cpu.pc]
        if op==0xa7:
            cpu.a=cpu.x=memory[memory[(cpu.pc+1)&65535]]
            cpu.FlagsNZ(cpu.a);cpu.pc=(cpu.pc+2)&65535;cpu.processorCycles+=3;lax+=1
        elif cpu.disassemble[op][0]=='???':
            raise RuntimeError(f'Unsupported opcode {op:02x} at {cpu.pc:04x}')
        else:cpu.step()
    else:raise RuntimeError('Codec instruction limit reached')
    got=bytes(memory[target:target+len(expected)])
    result={'equal':got==expected,'actual_sha256':hashlib.sha256(got).hexdigest(),
            'cpu_instructions':steps,'cpu_cycles':cpu.processorCycles,'lax_zp_count':lax,
            'scope':'Generic Dali codec only; payload never executed; flat 64KiB RAM, no VIC/CIA/IRQ or bank switching validation.'}
    if not result['equal']:raise AssertionError(result)
    return result

if __name__=='__main__':
    import argparse,json
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('packed',type=Path);ap.add_argument('raw',type=Path);ap.add_argument('target',type=lambda x:int(x,0));a=ap.parse_args()
    print(json.dumps(verify(a.packed.read_bytes(),a.raw.read_bytes(),a.target),indent=2))
