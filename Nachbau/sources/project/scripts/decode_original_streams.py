#!/usr/bin/env python3
"""Execute the locally captured 6502 data decoder on archived payload streams.

This extracts data for a format/size comparison. It does not modify the source
images or produce a playable game. The serial transport entry points supply
the already extracted stream; the captured decoder instructions are unchanged.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT.parent / 'tools' / 'python_modules'))
from py65.devices.mpu6502 import MPU

def sha(data):
    return hashlib.sha256(data).hexdigest()

class TracedMemory(list):
    def __init__(self, initial):
        super().__init__(initial)
        self.cpu = None
        self.output_writes = []
    def __setitem__(self, address, value):
        if isinstance(address, int) and self.cpu is not None:
            pc = self.cpu.pc
            # MPU advances PC beyond the opcode before executing STA (zp),Y.
            if self[(pc - 1) & 0xffff] == 0x91 and self[pc] == 0x7a:
                self.output_writes.append((address, value))
        return super().__setitem__(address, value)

def decode(source, base, out, label):
    payload = source.read_bytes()
    # Preserve exactly the captured decoder and its lookup table. Other memory
    # is zero initially so accidental dependencies are not silently inherited.
    mem = TracedMemory([0] * 65536)
    mem[0x120:0x338] = base[0x120:0x338]
    cpu = MPU(memory=mem, pc=0x1fd)
    mem.cpu = cpu
    cpu.sp = 0xf0
    cpu.p = cpu.UNUSED | cpu.INTERRUPT
    cpu.stPushWord(0xdead - 1)
    pos = 0
    eof_reads = 0
    segments = []
    current = None
    instructions = 0
    transport_calls = 0
    while cpu.pc != 0xdead:
        if instructions > 20_000_000:
            raise ValueError(f'{label}: decoder instruction budget exhausted at {cpu.pc:04x}, input {pos}/{len(payload)}')
        if cpu.pc == 0x123:
            # Transport setup returns without changing the decoder inputs.
            transport_calls += 1
            cpu.pc = (cpu.stPopWord() + 1) & 0xffff
            continue
        if cpu.pc == 0x147:
            if pos < len(payload):
                cpu.a = payload[pos]
                pos += 1
                # Normal transport ends with CMP #$AC, including escaped $AC.
                difference = (cpu.a - 0xac) & 255
                cpu.p &= ~(cpu.CARRY | cpu.ZERO | cpu.NEGATIVE)
                if cpu.a >= 0xac: cpu.p |= cpu.CARRY
                if cpu.a == 0xac: cpu.p |= cpu.ZERO
                cpu.p |= difference & cpu.NEGATIVE
            else:
                eof_reads += 1
                if eof_reads > 8:
                    raise ValueError(f'{label}: unexpected repeated EOF')
                cpu.a = 0x80
                mem[0x71] = 0x80
                cpu.p = (cpu.p & ~(cpu.CARRY | cpu.ZERO | cpu.NEGATIVE)) | cpu.NEGATIVE
            cpu.pc = (cpu.stPopWord() + 1) & 0xffff
            continue
        if cpu.pc == 0x20e and mem[0x71] < 128:
            if current is not None:
                raise ValueError(f'{label}: overlapping segment framing')
            current = {'index':len(segments), 'stream_offset_after_header':pos,
                       'end_exclusive':mem[0x7a] | mem[0x7b] << 8,
                       'initial_remaining':mem[0x7c] | mem[0x7d] << 8,
                       'initial_bit_buffer':mem[0x79], 'writes_before':len(mem.output_writes)}
        if cpu.pc == 0x216:
            if current is None: raise ValueError(f'{label}: decoder return without header')
            start = mem[0x7a] | mem[0x7b] << 8
            end = current['end_exclusive']
            count = (end - start) & 65535
            addresses = [(start + i) & 65535 for i in range(count)]
            raw = bytes(mem[a] for a in addresses)
            writes = mem.output_writes[current.pop('writes_before'):]
            expected = set(addresses)
            observed = {a for a, _ in writes}
            if expected != observed or len(writes) != count:
                raise ValueError(f'{label}: output-write coverage mismatch: expected={count}, writes={len(writes)}, unique={len(observed)}')
            filename = f'{label}_segment_{current["index"]:02d}_{start:04x}_{end:04x}.bin'
            out.mkdir(parents=True, exist_ok=True)
            (out / filename).write_bytes(raw)
            (out / filename.replace('.bin', '.prg')).write_bytes(bytes([start & 255, start >> 8]) + raw)
            current.update(start=start, size=count, filename=filename, sha256=sha(raw),
                           stream_offset_after_return=pos, writes_verified=True)
            segments.append(current)
            current = None
        pc = cpu.pc
        opcode = mem[pc]
        # Reject accidental execution outside the captured decoder.
        if not (0x1fd <= pc < 0x338):
            raise ValueError(f'{label}: unexpected execution at ${pc:04x}, opcode ${opcode:02x}')
        if cpu.disassemble[opcode][0] == '???':
            raise ValueError(f'{label}: unsupported opcode ${opcode:02x} at ${pc:04x}')
        cpu.step()
        instructions += 1
    if current is not None or pos != len(payload):
        raise ValueError(f'{label}: incomplete decode: pending={current is not None}, consumed={pos}/{len(payload)}')
    return {'label':label, 'source':str(source), 'source_size':len(payload),
            'source_sha256':sha(payload), 'bytes_consumed':pos, 'eof_reads':eof_reads,
            'instructions':instructions, 'transport_calls':transport_calls,
            'segments':segments,
            'scope':'Captured original data decoder executed with an offline transport; native cross-check still required.'}

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, default=PROJECT / 'decoded_segments')
    ap.add_argument('--only', help='one label such as s1_01 or s2_03')
    args = ap.parse_args()
    basepath = PROJECT / 'analysis' / 'original_side_b_request_ram.bin'
    base = basepath.read_bytes()
    if len(base) != 65536: raise ValueError('Expected complete captured RAM')
    chosen = [('s1',i) for i in (1,2)] + [('s2',i) for i in range(3,19)]
    report = {'decoder_source':str(basepath),'decoder_sha256':sha(base[0x1fd:0x338]),
              'py65_version':'1.2.0','files':[],'errors':[],'native_crosscheck':False}
    args.output.mkdir(parents=True, exist_ok=True)
    for side, index in chosen:
        label = f'{side}_{index:02d}'
        if args.only and args.only != label: continue
        source = PROJECT / 'analysis_disk' / 'loader_files' / side / f'index_{index:02d}.bin'
        try:
            row = decode(source, base, args.output, label)
            report['files'].append(row)
            print(json.dumps({'file':label,'input':row['source_size'],'segments':[(s['start'],s['end_exclusive'],s['size']) for s in row['segments']]}),flush=True)
        except Exception as error:
            report['errors'].append({'file':label,'error':str(error)})
            print(json.dumps(report['errors'][-1]),flush=True)
    (args.output / 'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    raise SystemExit(bool(report['errors']))

if __name__ == '__main__':
    main()
