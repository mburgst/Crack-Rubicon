#!/usr/bin/env python3
"""Build the pinned Dali v0.3 copy without changing its C/assembly sources."""
from pathlib import Path
import hashlib
import json
import re
import subprocess

HERE = Path(__file__).resolve().parent
SRC = HERE / 'vendor-dali-v03'
ACME = HERE / 'build_tools/acme/usr/bin/acme'

def main():
    calls = []
    def run(argv):
        p = subprocess.run([str(x) for x in argv], cwd=SRC, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        calls.append({'argv':[str(x) for x in argv], 'returncode':p.returncode, 'output':p.stdout})
        p.check_returncode()
        return p.stdout
    for mode, array in [('small','decruncher_small'), ('fast','decruncher')]:
        stem = 'sfx_' + mode
        run([ACME, '-f', 'cbm', *(['-DSFX_FAST=1'] if mode=='fast' else []),
             '-l', stem+'.lst', '-o', stem, 'sfx.asm'])
        labels = re.findall(r'\b(DALI_\w+)\s*=\s*\$([0-9a-fA-F]+)', (SRC/(stem+'.lst')).read_text())
        data = (SRC/stem).read_bytes()
        header = ''.join(f'#define {k} 0x{v}\n' for k,v in labels)
        header += f'static const char {array}[] = {{\n'
        header += '\n'.join('    '+','.join(f'0x{x:02x}' for x in data[i:i+16])+',' for i in range(0,len(data),16))
        (SRC/(stem+'.h')).write_text(header+'\n};\n')
    run(['make', 'dali', 'V=1'])
    p = subprocess.run([str(SRC/'dali')], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    results = {'version':'Dali v0.3 bundled with Krill repository revision 194',
               'source_sha256':hashlib.sha256((SRC/'dali.c').read_bytes()).hexdigest(),
               'binary_sha256':hashlib.sha256((SRC/'dali').read_bytes()).hexdigest(),
               'help':p.stdout, 'calls':calls,
               'header_generation':'Equivalent ACME label and binary-to-C-header conversion implemented in Python; source files unchanged.'}
    (HERE/'build-results.json').write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps({k:results[k] for k in ['version','source_sha256','binary_sha256']},indent=2))

if __name__=='__main__':
    main()
