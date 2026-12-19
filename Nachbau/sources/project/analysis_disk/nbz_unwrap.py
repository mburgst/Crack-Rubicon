#!/usr/bin/env python3
"""Bounded Python reader for the generic nibtools/Geelnard LZ stream.

The generic format was read only from LZ_Uncompress and _LZ_ReadVarSize in
rittwage/nibtools, commit 29a3017b348e3acdf045e9341383bc0d7c03b52a.
This implementation is independent diagnostic code and never repairs bytes.
"""
import argparse
import hashlib
import json
from pathlib import Path

def decompress(src, limit=2*1024*1024):
    if not src:raise ValueError('Empty stream')
    marker=src[0];pos=1;out=bytearray()
    def var():
        nonlocal pos
        n=0
        for _ in range(5):
            if pos>=len(src):raise ValueError('Truncated varint')
            b=src[pos];pos+=1;n=(n<<7)|(b&127)
            if b<128:return n
        raise ValueError('Oversized varint')
    while pos<len(src):
        b=src[pos];pos+=1
        if b!=marker:out.append(b)
        else:
            if pos>=len(src):raise ValueError('Truncated marker')
            if src[pos]==0:out.append(marker);pos+=1
            else:
                length=var();offset=var()
                if not offset or offset>len(out):raise ValueError('Invalid LZ history offset')
                if len(out)+length>limit:raise ValueError('Output exceeds limit')
                for _ in range(length):out.append(out[-offset])
        if len(out)>limit:raise ValueError('Output exceeds limit')
    return bytes(out)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('source',type=Path);ap.add_argument('output',type=Path);a=ap.parse_args()
    src=a.source.read_bytes();dst=decompress(src)
    if not dst.startswith(b'MNIB-1541-RAW'):raise ValueError('Decoded stream lacks MNIB-1541-RAW signature')
    if (len(dst)-256)%8192:raise ValueError('Unexpected NIB record size')
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(dst)
    print(json.dumps({'source':str(a.source),'source_sha256':hashlib.sha256(src).hexdigest(),
         'output':str(a.output),'output_sha256':hashlib.sha256(dst).hexdigest(),
         'bytes':len(dst),'header_hex':dst[:32].hex(),'track_records':(len(dst)-256)//8192},indent=2))
if __name__=='__main__':main()
