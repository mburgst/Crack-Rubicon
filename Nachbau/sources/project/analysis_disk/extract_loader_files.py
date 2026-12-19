#!/usr/bin/env python3
"""Extract encrypted sector chains using only observed drive-code operations.

Derived from the local original_getready_drive_ram.bin:
  $0582: directory table read, track18 sector5
  $0541: key-sector immediate operands
  $054c/$056d: key normalization
  $055b/$0560/$056d: sector XOR and link normalization
  $04db..$0533: stream payload and end length

No C64 depacking, code patching, or protection bypass is performed here.
"""
import argparse
import hashlib
import json
from pathlib import Path

def sha(b):return hashlib.sha256(b).hexdigest()
def valid_ts(t,s):return 1<=t<=35 and 0<=s<(21 if t<=17 else 19 if t<=24 else 18 if t<=30 else 17)

def extract(secdir,drive,out):
    ram=drive.read_bytes()
    if len(ram)!=2048 or ram[0x541]!=0xa9 or ram[0x543]!=0xa2:
        raise ValueError('Expected observed drive code not found')
    if ram[0x582:0x589]!=bytes.fromhex('a9 12 a2 05 20 b4 05'):
        raise ValueError('Observed directory-read sequence changed')
    kt,ks=ram[0x542],ram[0x544]
    def sector(t,s):
        if not valid_ts(t,s):raise ValueError(f'Link outside standard geometry: T{t} S{s}')
        p=secdir/f't{t:02d}s{s:02d}.bin'
        if not p.exists():raise ValueError(f'No validated sector T{t} S{s}')
        return p.read_bytes()
    rawkey=sector(kt,ks)
    key=bytes([ram[0x300]])+bytes(x^rawkey[0] for x in rawkey[1:])
    if key!=ram[0x300:0x400]:raise ValueError('Derived key does not match captured drive RAM')
    table=sector(18,5)
    report={'source_sector_directory':str(secdir),'drive_dump':str(drive),'drive_dump_sha256':sha(ram),
            'key_track':kt,'key_sector':ks,'key_sha256':sha(key),'key_verified_against_drive_ram':True,
            'directory_sector_sha256':sha(table),'scope':'Decoded sector streams; still C64-packed, not a crack.',
            'directory_entries':[],'letter_mapping':[],'files':[]}
    out.mkdir(parents=True,exist_ok=True)
    (out/'decoded_key.bin').write_bytes(key);(out/'file_table_t18s05.bin').write_bytes(table)
    known={}
    for i in range(32):
        t,s=table[16+i],table[48+i]
        e={'index':i,'track':t,'sector':s,'numeric_id':f'0{i}' if i<10 else None,
           'placeholder_like':(t,s)==(1,1)}
        if (t,s) in known:e['file']=known[(t,s)];report['directory_entries'].append(e);continue
        dest=bytearray();seen=[];error=None;start=(t,s)
        try:
            while t:
                if (t,s) in seen:raise ValueError(f'Circular file chain at T{t} S{s}')
                seen.append((t,s));raw=sector(t,s)
                dec=bytearray(x^y for x,y in zip(raw,key))
                for j in range(1,256):dec[j]^=dec[0]
                dec[0]&=63
                if dec[0]:dest.extend(dec[2:])
                else:
                    if dec[1]<1:raise ValueError('Invalid final byte count')
                    dest.extend(dec[2:dec[1]+1])
                t,s=dec[:2]
        except ValueError as exc:error=str(exc)
        name=f'index_{i:02d}'+('.partial' if error else '')+'.bin'
        (out/name).write_bytes(dest);e['file']=name;known[start]=name
        f={'file':name,'first_index':i,'start_track':start[0],'start_sector':start[1],
           'bytes':len(dest),'sha256':sha(dest),'complete_chain':error is None,
           'chain':seen,'first_32_bytes_hex':dest[:32].hex()}
        if error:f['error']=error
        report['files'].append(f);report['directory_entries'].append(e)
    for i in range(16):
        ix=table[i]
        if ix>=32:continue
        for second,delta in [('1',0),('2',1)]:
            if ix+delta>=32:continue
            e=report['directory_entries'][ix+delta]
            report['letter_mapping'].append({'id':chr(65+i)+second,'index':ix+delta,'file':e['file'],
                                             'placeholder_like':e['placeholder_like'],
                                             'note':'Mechanically decoded selector; use by game not established.'})
    (out/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    return report

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('sectors',type=Path);ap.add_argument('drive_dump',type=Path);ap.add_argument('output',type=Path);a=ap.parse_args()
    r=extract(a.sectors,a.drive_dump,a.output)
    print(json.dumps({'key_verified':r['key_verified_against_drive_ram'],'files':[{k:v for k,v in f.items() if k!='chain'} for f in r['files']],
                      'letter_mapping':[x for x in r['letter_mapping'] if not x['placeholder_like']]},indent=2))
