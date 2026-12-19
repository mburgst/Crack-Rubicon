#!/usr/bin/env python3
"""Read every visible PRG with c1541 and validate private 35-track images."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
exe=Path(os.environ.get('RUBICON_C1541',str(ROOT/'tools/vice-headless/usr/bin/c1541')))
out=HERE/'directory_check';out.mkdir(exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
report={'scope':'Normal DOS directory/readback and validation of both exact current D64s','success':False,'disks':[]}
for side in ('a','b'):
    selection=json.loads((HERE/'build'/f'selection_{side}.json').read_text())
    source=HERE/'build'/f'rubicon_{side}_candidate.d64';disk=out/source.name
    shutil.copyfile(source,disk);before=disk.read_bytes();assert len(before)==174848
    folder=out/side;folder.mkdir(exist_ok=True)
    args=[str(exe),'-attach',str(disk),'-list']
    # c1541 converts lowercase host text to the unshifted PETSCII letters
    # used by these C64 filenames. Uppercase host text selects shifted codes.
    for f in selection['files']:args+=['-read',f['name'].lower(),str(folder/(f['name']+'.prg'))]
    args+=['-validate','-@']
    p=subprocess.run(args,capture_output=True,text=True)
    (out/f'{side}_c1541.txt').write_text(p.stdout+p.stderr)
    assert p.returncode==0,p.stdout+p.stderr
    rows=[]
    for f in selection['files']:
        actual=(folder/(f['name']+'.prg')).read_bytes();expected=Path(f['path']).read_bytes()
        assert actual==expected,f['name']
        rows.append({'name':f['name'],'bytes':len(actual),'sha256':sha(actual),'exact_readback':True})
    assert disk.read_bytes()==before,'DOS validation changed the generated image'
    assert '00, OK,00,00' in p.stdout or '00, OK, 00, 00' in p.stdout,p.stdout
    report['disks'].append({'side':side.upper(),'image_sha256':sha(before),'tracks':35,'bytes':len(before),
        'files':rows,'dos_validate_ok':True,'image_unchanged_after_validate':True})
report['success']=True
(out/'result.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'success':True,'file_count':sum(len(d['files']) for d in report['disks']),
                  'image_hashes':[d['image_sha256'] for d in report['disks']]},indent=2))
