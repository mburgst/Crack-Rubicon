#!/usr/bin/env python3
"""Read-only G64 inventory and extraction of ordinary CBM DOS sector chains.

This is a diagnostic parser, not an image converter. It does not erase anomalous
tracks, interpret protection systems, or claim that a decoded D64 is equivalent
to the source image. Bit positions and raw GCR anomalies remain in the report.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import struct
from pathlib import Path

GCR = (0x0A,0x0B,0x12,0x13,0x0E,0x0F,0x16,0x17,
       0x09,0x19,0x1A,0x1B,0x0D,0x1D,0x1E,0x15)
UNGCR = {v:k for k,v in enumerate(GCR)}

def xor(data):
    r=0
    for b in data:r^=b
    return r

def decoded(bits, pos, count):
    """Decode count bytes at the bit immediately following a sync run."""
    result=bytearray(); invalid=[]; n=len(bits)
    for i in range(count):
        v=0
        for half in range(2):
            p=pos+10*i+5*half
            code=int(''.join(bits[(p+j)%n] for j in range(5)),2)
            digit=UNGCR.get(code)
            if digit is None:
                invalid.append({'byte':i,'nibble':half,'code':code})
                digit=0
            v=(v<<4)|digit
        result.append(v)
    return bytes(result),invalid

def sync_ends(bits):
    n=len(bits)
    ends=[]
    for p in range(n):
        if bits[p]!='0' or bits[(p-1)%n]!='1':continue
        run=0
        while run<n and bits[(p-run-1)%n]=='1':run+=1
        if run>=10:ends.append((p,run))
    return ends

def petscii_name(b):
    return ''.join(chr(c) if 32<=c<127 else f'\\x{c:02x}' for c in b.rstrip(b'\xa0'))

def inventory(path:Path, out:Path):
    data=path.read_bytes()
    if data[:8]!=b'GCR-1541':raise ValueError('Not a G64 image')
    ver,tracks,maxlen=struct.unpack_from('<BBH',data,8)
    if len(data)<12+tracks*8:raise ValueError('Truncated offset/speed tables')
    offsets=struct.unpack_from('<'+'I'*tracks,data,12)
    speeds=struct.unpack_from('<'+'I'*tracks,data,12+tracks*4)
    report={'source':str(path),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),
            'version':ver,'track_entries':tracks,'max_track_length':maxlen,
            'scope':'Standard CBM GCR only; unknown records and physical anomalies are not normalized.',
            'tracks':[]}
    sectors={}
    for ti,(off,sp) in enumerate(zip(offsets,speeds)):
        if not off:continue
        if off+2>len(data):raise ValueError(f'Track {ti} offset outside file')
        size=struct.unpack_from('<H',data,off)[0]
        raw=data[off+2:off+2+size]
        if len(raw)!=size:raise ValueError(f'Track {ti} truncated')
        bits=''.join(f'{x:08b}' for x in raw)
        entry={'physical_track':1+ti/2,'offset':off,'length':size,
               'speed_zone':sp if sp<=3 else None,'speed_map_offset':sp if sp>3 else None,
               'sha256':hashlib.sha256(raw).hexdigest(),'records':[]}
        for p,run in sync_ends(bits):
            ident,invalid=decoded(bits,p,1)
            rec={'bit_position':p,'sync_bits':run,'decoded_identifier':ident[0]}
            count=8 if ident[0]==8 else 260 if ident[0]==7 else 16
            b,bad=decoded(bits,p,count)
            rec['invalid_gcr_nibbles']=len(bad)
            rec['prefix_hex']=b[:16].hex()
            if bad:rec['invalid_gcr_first']=bad[:12]
            if ident[0]==8:
                rec.update(kind='header',sector=b[2],track=b[3],disk_id_hex=b[4:6].hex(),
                           checksum_valid=(b[1]==xor(b[2:6])),trailer_hex=b[6:8].hex())
            elif ident[0]==7:
                rec.update(kind='data',checksum_valid=(b[257]==xor(b[1:257])),
                           data_sha256=hashlib.sha256(b[1:257]).hexdigest(),trailer_hex=b[258:260].hex())
                rec['_bytes']=b[1:257]
            else:rec['kind']='unknown'
            entry['records'].append(rec)
        rr=entry['records']
        for i,rec in enumerate(rr):
            if rec['kind']!='data':continue
            prev=rr[(i-1)%len(rr)]
            if prev['kind']=='header':
                rec['preceding_header']={'track':prev['track'],'sector':prev['sector'],
                                         'bit_distance':(rec['bit_position']-prev['bit_position'])%len(bits)}
                valid=rec['checksum_valid'] and prev['checksum_valid'] and not rec['invalid_gcr_nibbles'] and not prev['invalid_gcr_nibbles']
                if valid and prev['track']==entry['physical_track']:
                    key=(prev['track'],prev['sector'])
                    sectors.setdefault(key,[]).append(rec['_bytes'])
            del rec['_bytes']
        entry['standard_headers']=sum(r['kind']=='header' and r.get('checksum_valid',False) and not r['invalid_gcr_nibbles'] for r in rr)
        entry['standard_data_blocks']=sum(r['kind']=='data' and r.get('checksum_valid',False) and not r['invalid_gcr_nibbles'] for r in rr)
        report['tracks'].append(entry)
    canonical={}
    report['ambiguous_sectors']=[]
    for key,variants in sectors.items():
        unique=set(variants)
        if len(unique)==1:canonical[key]=variants[0]
        else:report['ambiguous_sectors'].append({'track':key[0],'sector':key[1],
                           'variants':len(unique),'hashes':[hashlib.sha256(v).hexdigest() for v in unique]})
    report['standard_sector_count']=len(canonical)
    out.mkdir(parents=True,exist_ok=True)
    secdir=out/'sectors';secdir.mkdir(exist_ok=True)
    for (t,s),raw in canonical.items():(secdir/f't{t:02d}s{s:02d}.bin').write_bytes(raw)
    def chain(t,s):
        seen=set(); payload=bytearray(); visited=[]
        while t:
            key=(t,s)
            if key in seen:raise ValueError(f'Loop in DOS chain at {key}')
            seen.add(key);visited.append(list(key))
            if key not in canonical:raise ValueError(f'Missing/unreliable sector {key}')
            b=canonical[key]
            if b[0]:payload.extend(b[2:])
            else:
                if b[1]<1:raise ValueError(f'Invalid final byte count at {key}')
                payload.extend(b[2:b[1]+1])
            t,s=b[:2]
        return bytes(payload),visited
    if (18,0) in canonical:
        bam=canonical[(18,0)]
        report['disk_name']=petscii_name(bam[0x90:0xa0])
        report['bam_disk_id_hex']=bam[0xa2:0xa4].hex()
    report['directory']=[]
    t,s=18,1;seen=set()
    while t and (t,s) not in seen and (t,s) in canonical:
        seen.add((t,s));b=canonical[(t,s)]
        for j in range(8):
            e=b[j*32:(j+1)*32]
            if not e[2]:continue
            f={'type':e[2],'name':petscii_name(e[5:21]),'start_track':e[3],
               'start_sector':e[4],'blocks':int.from_bytes(e[30:32],'little'),
               'directory_track':t,'directory_sector':s,'entry':j}
            try:
                raw,ch=chain(e[3],e[4]);f['chain']=ch;f['bytes']=len(raw)
                f['sha256']=hashlib.sha256(raw).hexdigest()
                safe=''.join(c if c.isalnum() or c in '_-.' else '_' for c in f['name'])
                fname=f"file_{len(report['directory']):02d}_{safe}.prg"
                (out/fname).write_bytes(raw);f['extracted_file']=fname
                if len(raw)>=2:f['load_address']=int.from_bytes(raw[:2],'little')
            except ValueError as ex:f['extraction_error']=str(ex)
            report['directory'].append(f)
        t,s=b[:2]
    (out/'inventory.json').write_text(json.dumps(report,indent=2)+'\n')
    return report

def main():
    p=argparse.ArgumentParser();p.add_argument('g64',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();r=inventory(a.g64,a.output)
    print(json.dumps({k:r[k] for k in ('source','bytes','sha256','version','track_entries','standard_sector_count','ambiguous_sectors','directory')},indent=2))
if __name__=='__main__':main()
