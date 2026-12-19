#!/usr/bin/env python3
"""Stage a self-contained source rebuild of the fixed Build16 images.

The original Build13 package and live Build15/16 folders are read only.
This stages sources and an integrity manifest; it makes no gameplay claim.
"""
from pathlib import Path
import hashlib
import json
import shutil

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
SOURCE = PROJECT / 'integration_grouped16'
OLD = PROJECT / 'release_staging_13/package'
PACKAGE = HERE / 'reproduction'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')


def copy_file(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Source template changed: ' + old[:100])
    return text.replace(old, new)


def main():
    if PACKAGE.exists():
        raise FileExistsError('Refusing to replace an existing staged reproduction')
    built = json.loads((SOURCE / 'build/build_result.json').read_text())
    assert built['build_number'] == 16
    for side in ('A', 'B'):
        row = built['disks'][side]
        p = SOURCE / 'build' / f'rubicon_{side.lower()}_candidate.d64'
        assert p.stat().st_size == row['bytes'] == 174848
        assert sha(p) == row['sha256'] and row['tracks'] == 35
    PACKAGE.mkdir(parents=True)
    for name in ('inputs', 'third_party', 'licenses'):
        if (OLD / name).is_dir():
            shutil.copytree(OLD / name, PACKAGE / name)
    for name in ('dali_capacity', 'directory_build', 'analysis_disk', 'scripts'):
        shutil.copytree(OLD / 'sources/project' / name,
                        PACKAGE / 'sources/project' / name)
    shutil.copytree(OLD / 'sources/tools', PACKAGE / 'sources/tools')
    for name in ('verify_package.py', 'THIRD_PARTY_NOTICES.md'):
        copy_file(OLD / name, PACKAGE / name)
    target = PACKAGE / 'sources/project/integration_grouped16'
    roots = ('build.py', 'boot.s', 'stage2.s', 'adapter.s', 'trainer_config.inc',
             'engine_group.s', 'group_wrapper.s')
    for name in roots:
        copy_file(SOURCE / name, target / name)
    suffixes = {'.py', '.s', '.inc', '.json', '.cfg'}
    for name in ('keyboard_skip', 'invulnerability', 'docs', 'disc_a_packing',
                 'diskchange', 'groups'):
        folder = SOURCE / name
        for p in sorted(folder.rglob('*')):
            relative = p.relative_to(folder)
            if p.is_file() and p.suffix in suffixes and not any(
                    part in ('build', '__pycache__') for part in relative.parts):
                copy_file(p, target / name / relative)
    copy_file(PROJECT / 'integration_hotkeys/verify_directory.py',
              target / 'verify_directory.py')
    entry = PACKAGE / 'inputs/entry_reference/entry_ram.bin'
    assert sha(entry) == sha(SOURCE / 'entry_reference/entry_ram.bin')
    expected_file = PACKAGE / 'inputs/reference_build/expected.json'
    expected = json.loads(expected_file.read_text())
    for side in ('A', 'B'):
        name = f'rubicon_{side.lower()}_candidate.d64'
        copy_file(SOURCE / 'build' / name, PACKAGE / 'images' / name)
        expected['images'][name] = {'sha256': built['disks'][side]['sha256'],
                                    'bytes': 174848}
    write_json(expected_file, expected)

    code = (OLD / 'rebuild.py').read_text()
    code = code.replace('Build 13', 'Build 16').replace('Build13', 'Build16')
    code = code.replace('integration_trainers', 'integration_grouped16')
    code = code.replace('fresh 58-file DOS readback', 'fresh visible-file DOS readback')
    code = replace_once(code, "assert built['build_number'] == 13",
                         "assert built['build_number'] == 16")
    counts = [built['disks'][s]['used_blocks'] for s in ('A', 'B')]
    code = replace_once(code, "== [151, 593]", '== ' + repr(counts))
    start = code.index("    run('verify_adapter',")
    end = code.index('    directory_report = None', start)
    code = code[:start] + code[end:]
    total_files = sum(built['disks'][s]['files'] for s in ('A', 'B'))
    code = replace_once(code, "== 58\n", f'== {total_files}\n')
    code = replace_once(code, "        'build': '13',", "        'build': '16',")
    code = replace_once(code,
        "        'adapter_verification': {k: adapter_report[k] for k in ('success', 'scope', 'adapter_sha256', 'case_count', 'selector_count')},\n",
        "        'adapter_verification': 'Covered by separate native Build16 evidence; clean rebuild verifies exact image bytes',\n")
    (PACKAGE / 'rebuild.py').write_text(code)
    (PACKAGE / 'README_DE.txt').write_text(
        'RUBICON BUILD16 – NACHBAU\n\n'
        'Dieses Paket erzeugt die beiden Build16-D64 bytegenau aus den enthaltenen\n'
        'dekodierten Originalsegmenten, dem gespeicherten Startzustand und Quellen.\n'
        'Der Nachbau führt das Spiel nicht aus. Der Durchspielnachweis liegt separat.\n\n'
        'Voraussetzungen: Python3, C-Werkzeuge, make, perl, awk, cc65 und ACME.\n'
        'Die Dali-, Krill- und py65-Quellen samt Lizenzangaben sind enthalten.\n'
        'VICE/c1541 ist optional für einen zusätzlichen DOS-Dateivergleich.\n\n'
        'Integrität: python3 verify_package.py\n'
        'Nachbau: python3 rebuild.py --work /absoluter/neuer/arbeitsordner\n'
        'Werkzeugpfade können mit --ca65, --ld65, --ar65, --acme und --c1541\n'
        'angegeben werden. --help zeigt sämtliche Optionen.\n\n'
        'Der Arbeitsordner muss neu sein und außerhalb dieses Pakets liegen.\n'
        'Ergebnisse: images/ und rebuild_result.json im Arbeitsordner.\n',
        encoding='utf-8')
    rows = [{'path': str(p.relative_to(PACKAGE)), 'bytes': p.stat().st_size,
             'sha256': sha(p)} for p in sorted(PACKAGE.rglob('*')) if p.is_file()]
    manifest = {'format': 'rubicon-build16-source-reproduction-v1',
                'build': 16, 'gameplay_claim': False,
                'images': expected['images'], 'files': rows}
    write_json(PACKAGE / 'manifest.json', manifest)
    print(json.dumps({'staged': str(PACKAGE), 'files': len(rows),
                      'image_sha256': expected['images']}, indent=2))


if __name__ == '__main__':
    main()
