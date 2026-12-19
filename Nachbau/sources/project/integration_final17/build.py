#!/usr/bin/env python3
"""Build a two-sided standard DOS Rubicon integration candidate.

This is a candidate build, not a claim of full game verification.
All source originals and extracted segments remain unchanged.
"""
from pathlib import Path
import hashlib,json,re,subprocess,sys
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parent
ROOT=PROJECT.parent
BUILD=HERE/'build'
BUILD_NUMBER=17
BUILD.mkdir(exist_ok=True)
sys.path.insert(0,str(PROJECT/'directory_build'))
import build_d64

PATCHES={
    's1_02_segment_03_0506_1000.bin': [{
        'address':0x0910,
        'before':'d0 e2',
        'after':'a0 00',
        'reason':'Remove the CIA2 timer-difference dependency on respawn. Produce Y=0 and retain the original STY $1206 success path, preserving the real current/saved script phase and normal life decrement.',
        'original_success_cycles':2,
        'replacement_cycles':2,
        'evidence':'respawn_diagnosis/timing_detail/result.json',
    }],
    's2_05_segment_01_1000_12fb.bin': [{
        'address':0x1138,
        'before':'b1 d0 c9 d0 f0 01 8a',
        'after':'a9 d0 c9 d0 ea ea ea',
        'reason':'Remove CIA1 serial-register dependency that changes renderer BNE opcode $FC4A to BMI when $DC0C is not $D0. Always produce the successful original result.',
        'original_success_cycles':10,
        'replacement_cycles':10,
        'evidence':'graphics_diagnosis/fc4a_fresh_candidate/result.json',
    }, {
        'address':0x1015,
        'before':'e9 02',
        'after':'a9 00',
        'reason':'Remove the later CIA2 timer-difference dependency. Retain SEC, always produce the valid original result A=0/C=1 and clear $1013 through the original success path. The failed path otherwise writes $B0 through $F9/$FA after128 samples.',
        'original_success_cycles':2,
        'replacement_cycles':2,
        'evidence':'../integration/loadcall_audit/natural_level1_exit_candidate06/result.json',
    }],
    's2_12_segment_00_1642_3000.bin': [{
        'address':0x1f72,
        'before':'b1 fb',
        'after':'a9 7a',
        'reason':'After the normal second-level mine phase, the original reads the former decoder byte at $0300. Preserve its observed original value $7A so the intended $2220 callback remains active and the original $D0 store, LSR, CMP and return path run unchanged.',
        'original_success_cycles':5,
        'replacement_cycles':2,
        'timing_note':'Three cycles shorter at this one initialization point; no additional stack use. Success register/flag result and $D0 match the original path. Native scene transition requires separate verification.',
        'evidence':'../integration/gameplay_telemetry/static_level2/executed_0300_check/finding.json',
    }, {
        'address':0x25f2,
        'before':'b1 d0',
        'after':'a9 90',
        'reason':'After the normal first boss of level2, the original reads the former decoder byte at $01CA through $D0/$D1=$01C5 and Y=5. Preserve its original value $90 so the existing comparison takes its valid path instead of incrementing the direct-death flag $37.',
        'original_success_cycles':5,
        'replacement_cycles':2,
        'timing_note':'Three cycles shorter at this check; no added stack use. Original comparison, success flags and ordinary hazard processing remain intact.',
        'evidence':'../integration/gameplay_telemetry/static_level2/executed_09_01ca_check/result.json',
    }, {
        'address':0x2071,
        'before':'b9',
        'after':'71',
        'reason':'Update the original six-byte checksum expectation for the repaired $25F2..$25F7 code. The original B1 D0 C9 90 D0 0F sums to $B9; A9 90 C9 90 D0 0F sums to $71 modulo256. Keep the normal checksum calculation and mine-phase initialization.',
        'original_success_cycles':2,
        'replacement_cycles':2,
        'evidence':'../integration/gameplay_candidate10_level2_mines_replay/result.json',
    }],
    's2_14_segment_00_15ed_3000.bin': [{
        'address':0x2568,
        'before':'b1 72',
        'after':'a9 f0',
        'reason':'C2 reads the original loader byte at $0140 using the fixed $2F37/$2F38 pointer and Y=0. Supply the original $F0 so the existing comparison skips its conditional unrelated-memory store. Normal climbing and collision processing remain in place.',
        'original_success_cycles':5,
        'replacement_cycles':2,
        'evidence':'../integration/loadcall_audit/later_byte_preparation/audit.json',
        'evidence_scope':'Bounded original-source dataflow and two original RAM captures. No native C2 failure or success claimed by this build; actual execution remains to be captured.',
    }, {
        'address':0x2672,
        'before':'f1 f6',
        'after':'e9 85',
        'reason':'C2 initializer $295E sets $F6/$F7=$01FF and Y=0 before LDA#$85; SEC; SBC($F6),Y. Subtract the original loader byte $85 immediately, preserving the original successful arithmetic flags and skipping the mutation of collision code $2F39/$2F3A.',
        'original_success_cycles':5,
        'replacement_cycles':2,
        'evidence':'../integration/loadcall_audit/later_byte_preparation/audit.json',
        'evidence_scope':'Bounded original-source dataflow and two original RAM captures. Separate C2 checksum review found no direct or concretely resolved check of these code ranges; unresolved external/indirect paths are not excluded.',
    }]
}

# The adapter always loads the normal visible files. At the end of logical02
# or A2 it conditionally applies these small patches to the unpacked RAM.
# No duplicate packed segments are placed on either disk.
TRAINER_RAM_PATCHES=[
    {
        'option':'energy','selector':'02','flag':0x80,
        'source':'s1_02_segment_03_0506_1000.bin',
        'address':0x0736,
        'before':'a4 35 f0 55 a4 33 88 d0 07',
        'after':'a9 00 85 35 85 36 4c 8f 07',
        'reason':'Consume pending damage without reducing energy or changing its display. The separate direct-death path through $37 is retained. The existing respawn repair is retained.',
    },
    {
        'option':'jetpack','selector':'A2','flag':0x40,
        'source':'s2_10_segment_00_156e_3000.bin',
        'address':0x253b,
        'before':'db','after':'da',
        'reason':'At the completed phase-3 transition $DA is zero. Preserve that completed-state value instead of remaining kills $DB, allowing the ordinary jetpack pickup. Same opcode length and timing as the successful original path.',
    },
]

def sha(b): return hashlib.sha256(b).hexdigest()
def command(argv):
    p=subprocess.run(list(map(str,argv)),cwd=HERE,capture_output=True,text=True)
    if p.returncode: raise RuntimeError(f'{argv}\n{p.stdout}\n{p.stderr}')
    return p.stdout+p.stderr
def assemble(name,address):
    cfg=BUILD/(name+'.cfg')
    cfg.write_text(f'MEMORY {{ RAM: start=${address:04x}, size=${0x10000-address:04x}, file=%O; }}\nSEGMENTS {{ CODE: load=RAM, type=rw; }}\n')
    command([ROOT/'tools/cc65/usr/bin/ca65',HERE/(name+'.s'),'-o',BUILD/(name+'.o'),'-l',BUILD/(name+'.lst')])
    command([ROOT/'tools/cc65/usr/bin/ld65','-C',cfg,'-o',BUILD/(name+'.bin'),'-Ln',BUILD/(name+'.lbl'),BUILD/(name+'.o')])
    return (BUILD/(name+'.bin')).read_bytes()

def read_labels(path):
    return {name:int(address,16) for address,name in
            re.findall(r'al ([0-9a-fA-F]+) \.([^\s]+)',path.read_text())}

# The extra code is part of the existing logical05 second segment. Its
# initialized state is reloaded for every new game and survives level loads.
# No additional trainer files, resident stack use, or hidden sectors.
hotkey_objects=[]
for relative in ('keyboard_skip/hotkeys_core','invulnerability/invulnerability'):
    source=HERE/(relative+'.s')
    obj=BUILD/(source.stem+'.o')
    command([ROOT/'tools/cc65/usr/bin/ca65',source,'-o',obj,'-l',BUILD/(source.stem+'.lst')])
    hotkey_objects.append(obj)
hotkey_cfg=BUILD/'hotkeys.cfg'
hotkey_cfg.write_text('MEMORY { RAM: start=$12fb, size=$0273, file=%O; }\nSEGMENTS { HOTKEYS: load=RAM, type=rw; }\n')
command([ROOT/'tools/cc65/usr/bin/ld65','-C',hotkey_cfg,'-o',BUILD/'hotkeys.bin',
         '-Ln',BUILD/'hotkeys.lbl',*hotkey_objects])
hotkey_code=(BUILD/'hotkeys.bin').read_bytes()
hotkey_labels=read_labels(BUILD/'hotkeys.lbl')
assert hotkey_labels['hotkeys_start']==0x12fb
assert hotkey_labels['invulnerability_end']==0x12fb+len(hotkey_code)<=0x156e
assert hotkey_code[:5]==bytes(5)
extension_source='s2_05_segment_01_1000_12fb.bin'
extension_record={'segment':extension_source,'start':0x12fb,
                  'end_exclusive':0x12fb+len(hotkey_code),'bytes':len(hotkey_code),
                  'sha256':sha(hotkey_code),'symbols':hotkey_labels,
                  'purpose':'Edge-triggered LEFT ARROW/F1/F3 and flag-controlled hazard guards',
                  'additional_disk_files':0}
PATCHES['s1_02_segment_03_0506_1000.bin'].append({
    'address':0x0ad3,'before':'20 45 05',
    'after':(b'\x20'+hotkey_labels['hotkeys_scan'].to_bytes(2,'little')).hex(' '),
    'reason':'Use the existing JSR frame for keyboard hotkeys and tail-call original pause input at $0545.',
    'evidence':'keyboard_skip/ANALYSIS.txt'})
invulnerability_spec=json.loads((HERE/'invulnerability/patch_sites.json').read_text())
for site in invulnerability_spec['sites']:
    source=PROJECT/site['source']['path']
    assert sha(source.read_bytes())==site['source']['sha256']
    patch=b'\x4c'+hotkey_labels[site['target']].to_bytes(2,'little')+bytes.fromhex(site['padding'])
    assert len(patch)==len(bytes.fromhex(site['expected']))
    PATCHES.setdefault(source.name,[]).append({
        'address':site['pc'],'before':bytes.fromhex(site['expected']).hex(' '),
        'after':patch.hex(' '),'reason':site['purpose'],
        'flag_address':hotkey_labels['invulnerable_flag'],
        'evidence':'invulnerability/patch_sites.json'})

# Build the single independent DOCS PRG used by both BASIC and the boot menu.
command([sys.executable,HERE/'docs/build_docs.py'])

adapter=assemble('adapter',0x031c)
adapter_labels={name:int(address,16) for address,name in
                re.findall(r'al ([0-9a-fA-F]+) \.([^\s]+)',(BUILD/'adapter.lbl').read_text())}
energy_spec=next(s for s in TRAINER_RAM_PATCHES if s['option']=='energy')
energy_offset=adapter_labels['energy_patch']-0x031c
assert adapter[energy_offset:energy_offset+9]==bytes.fromhex(energy_spec['after'])
assert adapter[adapter_labels['counts']-0x031c+1]==0x84
assert b'\xbd'+adapter_labels['energy_patch'].to_bytes(2,'little')+bytes.fromhex('9d 36 07') in adapter
jet_spec=next(s for s in TRAINER_RAM_PATCHES if s['option']=='jetpack')
jet_offset=adapter_labels['patch_jetpack']-0x031c
assert adapter[jet_offset:jet_offset+5]==b'\xa9'+bytes.fromhex(jet_spec['after'])+b'\x8d'+jet_spec['address'].to_bytes(2,'little')
resident=(PROJECT/'dali_capacity/resident_builds/compact_noio_compdonly/loader-c64.prg').read_bytes()
assert int.from_bytes(resident[:2],'little')==0x0123 and len(resident)==507
low=b'\x4c\x1c\x03'+resident[2:]+adapter
assert 0x120+len(low)<=0x03ba
(BUILD/'low_resident.bin').write_bytes(low)
stage2=assemble('stage2',0xe000)
assert 0x100<len(stage2)<=0x200
boot=assemble('boot',0x0801)
(BUILD/'RUBICON_unpacked.prg').write_bytes(b'\x01\x08'+boot)
boot_pack_log=command([PROJECT/'dali_capacity/vendor-dali-v03/dali','--sfx','0x080d',
                       '--01','0x37','--cli','-o',BUILD/'RUBICON.prg',BUILD/'RUBICON_unpacked.prg'])
(BUILD/'boot_pack.log').write_text(boot_pack_log)

entry=bytearray((HERE/'entry_reference/entry_ram.bin').read_bytes())
assert len(entry)==65536
base_patch_records=[]
base_spec=HERE/'diskchange/base_patches.json'
assert base_spec.is_file()
base_specs=[base_spec]
for spec in base_specs:
    proposal=json.loads(spec.read_text())
    if 'source_sha256' in proposal:
        assert proposal['source_sha256']==sha((HERE/'entry_reference/entry_ram.bin').read_bytes())
    if 'guards' in proposal:
        guards=proposal['guards']
        if 'loaded_segment' in guards:
            assert guards['loaded_segment']==adapter_labels['loaded_segment']
            offset=guards['loaded_segment']-0x031c
            assert adapter[offset:offset+3]==bytes.fromhex(guards['original_loaded_instruction'])
    for patch in proposal['patches']:
        address=patch['address']
        before=bytes.fromhex(patch['before']);after=bytes.fromhex(patch['after'])
        assert len(before)==len(after) and entry[address:address+len(before)]==before
        entry[address:address+len(after)]=after
        base_patch_records.append(patch)
assert entry[0x1cc7:0x1cca]==bytes.fromhex('20 20 01')
base=b'\xba\x03'+entry[0x03ba:0xd000]
(BUILD/'BASE.prg').write_bytes(base)
pack_log=command([PROJECT/'dali_capacity/vendor-dali-v03/dali','-o',BUILD/'BASE.lz',BUILD/'BASE.prg'])
(BUILD/'base_pack.log').write_text(pack_log)
segments=json.loads((PROJECT/'decoded_segments/manifest.json').read_text())['files']
selections={s:{'disk_name':'RUBICON '+s,'disk_id':'RU','scope':'Integration candidate; not yet a verified full crack','files':[]} for s in ('A','B')}
def add(side,name,path):
    data=path.read_bytes()
    selections[side]['files'].append({'name':name,'type':'PRG','path':str(path.resolve()),'sha256':sha(data)})
add('A','RUBICON',BUILD/'RUBICON.prg')
add('A','BASE',BUILD/'BASE.lz')
add('A','DOCS',HERE/'docs/build/DOCS.prg')
mapping=[]
patch_records=[]
for logical in segments:
    idx=int(logical['label'][-2:]); side='A' if logical['label'].startswith('s1') else 'B'
    selector=f'0{idx}' if idx<=8 else chr(ord('A')+(idx-9)//2)+str(1+(idx-9)%2)
    for seg in logical['segments']:
        name=f"{selector}-{seg['index']}"
        path=PROJECT/'dali_capacity/packed_segments'/Path(seg['filename']).with_suffix('.lz')
        expected_sha=seg['sha256']
        expected_size=seg['size']
        if seg['filename'] in PATCHES:
            source=PROJECT/'decoded_segments'/seg['filename']
            original=source.read_bytes()
            assert sha(original)==seg['sha256']
            patched=bytearray(original)
            for patch in PATCHES[seg['filename']]:
                offset=patch['address']-seg['start']
                before=bytes.fromhex(patch['before']);after=bytes.fromhex(patch['after'])
                assert len(before)==len(after) and patched[offset:offset+len(before)]==before
                patched[offset:offset+len(before)]=after
                patch_records.append(dict(segment=seg['filename'],source_sha256=seg['sha256'],**patch))
            if seg['filename']=='s2_12_segment_00_1642_3000.bin':
                checksum=sum(patched[0x25f2-seg['start']:0x25f8-seg['start']])&255
                expected=patched[0x2071-seg['start']]
                assert checksum==expected, 'Level2 mine-entry checksum no longer matches its repaired code'
                patch_records[-1]['code_checksum_verification']={'start':0x25f2,'end_exclusive':0x25f8,'expected_byte_address':0x2071,'actual_sum':checksum,'expected_sum':expected,'equal':True}
            if seg['filename']==extension_source:
                assert seg['start']+len(patched)==extension_record['start']
                patched.extend(hotkey_code)
                expected_size=len(patched)
            folder=BUILD/'patched_segments';folder.mkdir(exist_ok=True)
            prg=folder/Path(seg['filename']).with_suffix('.prg')
            prg.write_bytes(seg['start'].to_bytes(2,'little')+patched)
            path=prg.with_suffix('.lz')
            log=command([PROJECT/'dali_capacity/vendor-dali-v03/dali','-o',path,prg])
            path.with_suffix('.pack.log').write_text(log)
            sys.path.insert(0,str(PROJECT/'dali_capacity'))
            from verify_6510 import verify
            verification=verify(path.read_bytes(),bytes(patched),seg['start'])
            assert verification['equal']
            expected_sha=sha(patched)
            patch_records[-1]['patched_sha256']=expected_sha
            patch_records[-1]['dali_codec_verification']=verification
        add(side,name,path)
        mapping.append(dict(side=side,name=name,disk_file=name,
                            logical=logical['label'],expected_build_sha256=expected_sha,
                            expected_build_size=expected_size,
                            expected_build_end_exclusive=seg['start']+expected_size,**seg))
reports={}
trainer_records=[]
for spec in TRAINER_RAM_PATCHES:
    seg=next(s for f in segments for s in f['segments'] if s['filename']==spec['source'])
    original=(PROJECT/'decoded_segments'/seg['filename']).read_bytes()
    assert sha(original)==seg['sha256']
    raw=bytearray(original)
    for patch in PATCHES.get(seg['filename'],[]):
        offset=patch['address']-seg['start']
        before=bytes.fromhex(patch['before']); after=bytes.fromhex(patch['after'])
        assert raw[offset:offset+len(before)]==before
        raw[offset:offset+len(before)]=after
    untrained_sha=sha(raw)
    offset=spec['address']-seg['start']
    before=bytes.fromhex(spec['before']); after=bytes.fromhex(spec['after'])
    assert len(before)==len(after) and raw[offset:offset+len(before)]==before
    raw[offset:offset+len(before)]=after
    trainer_records.append(dict(spec,source_sha256=seg['sha256'],untrained_build_sha256=untrained_sha,
                                trained_ram_sha256=sha(raw),
                                application='After all normal segments of this logical load return successfully',
                                additional_disk_files=0,additional_disk_blocks=0))
for side,selection in selections.items():
    path=BUILD/f'selection_{side.lower()}.json'
    path.write_text(json.dumps(selection,indent=2)+'\n')
    manifest, selected=build_d64.load_selection(path)
    disk=build_d64.build(manifest,selected,tracks=35)
    files,free=build_d64.verify_selection(disk,selected)
    target=BUILD/f'rubicon_{side.lower()}_candidate.d64'
    target.write_bytes(disk)
    reports[side]={'image':str(target),'sha256':sha(disk),'tracks':35,'bytes':len(disk),'files':len(files),'used_blocks':664-free,'free_blocks':free}
assert len(mapping)==56
assert sum(r['files'] for r in reports.values())==len(mapping)+3==59
assert reports['B']['sha256']=='38fb978b32704fec31125e625e143b1645856e59cc409bfcf88528d8f767229f'
(BUILD/'segment_mapping.json').write_text(json.dumps(mapping,indent=2)+'\n')
(BUILD/'patch_manifest.json').write_text(json.dumps(patch_records,indent=2)+'\n')
(BUILD/'trainer_manifest.json').write_text(json.dumps(trainer_records,indent=2)+'\n')
(BUILD/'hotkey_extension.json').write_text(json.dumps(extension_record,indent=2)+'\n')
(BUILD/'base_patch_manifest.json').write_text(json.dumps(base_patch_records,indent=2)+'\n')
result={'build_number':BUILD_NUMBER,'candidate_only':True,'full_playthrough':False,'loader':'Krill r194, Dali v0.3, IRQ loading','trainers':{'default':'all_off','flags_address':0x03b9,'lives':1,'jetpack':64,'energy':128,'ram_patches':trainer_records,'additional_disk_files':0,'additional_disk_blocks':0},'low_start':0x120,'low_end_exclusive':0x120+len(low),'adapter_bytes':len(adapter),'boot_bytes':len(boot)+2,'base_packed_bytes':(BUILD/'BASE.lz').stat().st_size,'disks':reports}
result['hotkeys']=extension_record
result['docs']={'name':'DOCS','standalone_basic_load':True,'menu_key':'D',
                'bytes':(HERE/'docs/build/DOCS.prg').stat().st_size,
                'sha256':sha((HERE/'docs/build/DOCS.prg').read_bytes())}
result['automatic_diskchange']={'krill_method':'retry loadcompd with side-specific filename',
                                'base_patches':base_patch_records,'native_verified':False}
result['boot_unpacked_bytes']=len(boot)+2
result['boot_bytes']=(BUILD/'RUBICON.prg').stat().st_size
result['segment_layout']={'grouped_files':False,'original_segment_files':56,
                          'logical02_files':['02-0','02-1','02-2','02-3'],
                          'scatter_helpers':False,'extra_segment_scatter_copy':False}
result['stage2']={'start':0xe000,'bytes':len(stage2),
                  'copied_pages':2,'copied_end_exclusive':0xe200}
(BUILD/'build_result.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
