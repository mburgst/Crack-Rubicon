#!/usr/bin/env python3
"""Rebuild the frozen Build 17 candidate from supplied decoded data and capture.

Only a new --work directory is written. Original research/build sources in this
package are copied without modification into their expected relative layout.
This is not an original-media extraction or a gameplay verification.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

PACKAGE = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def executable(value, name):
    found = value or shutil.which(name)
    if not found:
        raise SystemExit(f"Required external tool missing: {name}")
    path = Path(found).expanduser().resolve()
    if not path.is_file() or not os.access(path, os.X_OK):
        raise SystemExit(f"Not an executable file: {path}")
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--work', required=True, type=Path,
                    help='New, non-existing work directory; never the package directory')
    ap.add_argument('--ca65', help='ca65 executable; default: PATH')
    ap.add_argument('--ld65', help='ld65 executable; default: PATH')
    ap.add_argument('--ar65', help='ar65 executable; default: PATH')
    ap.add_argument('--acme', help='ACME executable; default: PATH')
    ap.add_argument('--cc65-home', type=Path, help='Optional external cc65 share directory')
    ap.add_argument('--c1541', help='Optional external c1541 executable for fresh visible-file DOS readback')
    args = ap.parse_args()
    work = args.work.expanduser().resolve()
    if work.exists():
        raise SystemExit(f'Work directory must not already exist: {work}')
    if work == PACKAGE or PACKAGE in work.parents:
        raise SystemExit('Use a work directory outside the package')
    for dependency in ('make', 'cc', 'gcc', 'ar', 'objcopy', 'strip', 'perl', 'awk'):
        executable(None, dependency)
    selected = {name: executable(getattr(args, name), name)
                for name in ('ca65', 'ld65', 'ar65', 'acme')}
    if args.c1541:
        selected['c1541'] = executable(args.c1541, 'c1541')
    subprocess.run([sys.executable, str(PACKAGE / 'verify_package.py')], check=True)
    package_build_inputs = [
        {'path': str(path.relative_to(PACKAGE)), 'sha256': digest(path)}
        for path in sorted(PACKAGE.rglob('*'))
        if path.is_file() and '__pycache__' not in path.parts and
        (str(path.relative_to(PACKAGE)).startswith(('sources/', 'third_party/', 'inputs/'))
         or path.name in ('rebuild.py', 'verify_package.py'))
    ]
    expected = json.loads((PACKAGE / 'inputs/reference_build/expected.json').read_text())
    started = time.monotonic()
    work.mkdir(parents=True)
    logs = work / 'logs'
    logs.mkdir()
    project = work / 'rubicon_project'
    shutil.copytree(PACKAGE / 'sources/project', project)
    shutil.copytree(PACKAGE / 'inputs/raw_segments', project / 'decoded_segments')
    shutil.copytree(PACKAGE / 'inputs/entry_reference', project / 'integration_final17/entry_reference')
    capacity = project / 'dali_capacity'
    shutil.copytree(PACKAGE / 'third_party/dali-v03', capacity / 'vendor-dali-v03')
    shutil.copytree(PACKAGE / 'third_party/krill-r194', work / 'krill_vendor/patched-v194')
    shutil.copytree(PACKAGE / 'third_party/krill-r194', capacity / 'krill_build')
    shutil.copytree(PACKAGE / 'third_party/py65', work / 'tools/python_modules')
    shutil.copytree(PACKAGE / 'sources/tools', work / 'tools', dirs_exist_ok=True)
    ccbin = work / 'tools/cc65/usr/bin'
    ccbin.mkdir(parents=True)
    for name in ('ca65', 'ld65', 'ar65'):
        (ccbin / name).symlink_to(selected[name])
    acme = capacity / 'build_tools/acme/usr/bin/acme'
    acme.parent.mkdir(parents=True)
    acme.symlink_to(selected['acme'])
    ccshare = args.cc65_home
    if ccshare is None:
        candidate = selected['ca65'].parent.parent / 'share/cc65'
        ccshare = candidate if candidate.is_dir() else None
    if ccshare:
        target = work / 'tools/cc65/usr/share/cc65'
        target.parent.mkdir(parents=True)
        target.symlink_to(ccshare.expanduser().resolve(), target_is_directory=True)
    env = os.environ.copy()
    env['PATH'] = str(ccbin) + os.pathsep + env.get('PATH', '')
    calls = []

    def run(label, argv, cwd=work):
        print(label, flush=True)
        result = subprocess.run(list(map(str, argv)), cwd=cwd, env=env,
                                text=True, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT)
        logfile = logs / (label + '.log')
        logfile.write_text(result.stdout)
        calls.append({'label': label, 'argv': list(map(str, argv)),
                      'returncode': result.returncode,
                      'log': str(logfile.relative_to(work))})
        if result.returncode:
            raise RuntimeError(f'{label} failed; see {logfile}\n{result.stdout[-4000:]}')
        return result.stdout

    versions = {}
    for name, path in selected.items():
        if name == 'c1541':
            versions[name] = {'path': str(path), 'sha256': digest(path),
                              'version_note': 'External DOS utility; build is also usable without it'}
            continue
        result = subprocess.run([str(path), 'V' if name == 'ar65' else '--version'], text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        versions[name] = {'path': str(path), 'sha256': digest(path),
                          'version': result.stdout.strip()}
    for name in ('python3', 'gcc', 'make', 'perl'):
        path = Path(sys.executable).resolve() if name == 'python3' else executable(None, name)
        result = subprocess.run([str(path), '--version'], text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        versions[name] = {'path': str(path), 'version': result.stdout.strip()}

    run('build_dali', [sys.executable, capacity / 'build.py'])
    run('build_krill', [sys.executable, capacity / 'build_resident.py',
                      'compact_noio_compdonly'])
    resident_dir = capacity / 'resident_builds/compact_noio_compdonly'
    krill = []
    for name in ('loader-c64.prg', 'install-c64.prg', 'loaderconfig.inc'):
        actual = digest(resident_dir / name)
        wanted = expected['krill'][name]['sha256']
        if actual != wanted:
            raise AssertionError(f'Rebuilt Krill file differs: {name}: {actual} != {wanted}')
        krill.append({'file': name, 'sha256': actual, 'equal': True})

    manifest = json.loads((project / 'decoded_segments/manifest.json').read_text())
    packed_dir = capacity / 'packed_segments'
    packed_dir.mkdir()
    packed = []
    for logical in manifest['files']:
        for segment in logical['segments']:
            raw_file = project / 'decoded_segments' / segment['filename']
            raw = raw_file.read_bytes()
            if digest(raw_file) != segment['sha256'] or len(raw) != segment['size']:
                raise AssertionError(f'Decoded source mismatch: {raw_file}')
            if segment['start'] + len(raw) != segment['end_exclusive']:
                raise AssertionError(f'Invalid input address range: {raw_file}')
            prg = raw_file.with_suffix('.prg')
            prg.write_bytes(segment['start'].to_bytes(2, 'little') + raw)
            target = packed_dir / raw_file.with_suffix('.lz').name
            temporary = target.with_suffix('.pending.lz')
            run('pack_' + raw_file.stem,
                [capacity / 'vendor-dali-v03/dali', '-o', temporary, prg])
            wanted = expected['packed_segments'][target.name]['sha256']
            actual = digest(temporary)
            if actual != wanted:
                raise AssertionError(f'Repacked Dali stream differs: {target.name}')
            temporary.replace(target)
            packed.append({'file': target.name, 'sha256': actual, 'equal': True})

    run('build_images', [sys.executable, project / 'integration_final17/build.py'])
    built = json.loads((project / 'integration_final17/build/build_result.json').read_text())
    assert built['build_number'] == 17
    assert built['trainers']['additional_disk_files'] == 0
    assert built['trainers']['additional_disk_blocks'] == 0
    assert [built['disks'][side]['used_blocks'] for side in ('A', 'B')] == [133, 594]
    output = work / 'images'
    output.mkdir()
    images = []
    for name, reference in expected['images'].items():
        source = project / 'integration_final17/build' / name
        actual = digest(source)
        equal = source.read_bytes() == (PACKAGE / 'images' / name).read_bytes()
        if actual != reference['sha256'] or not equal:
            raise AssertionError(f'Rebuilt image differs: {name}: {actual}')
        shutil.copy2(source, output / name)
        images.append({'file': name, 'sha256': actual,
                       'bytes': source.stat().st_size, 'all_bytes_equal': equal})
    directory_report = None
    if args.c1541:
        env['RUBICON_C1541'] = str(selected['c1541'])
        run('verify_directory', [sys.executable, project / 'integration_final17/verify_directory.py'])
        directory_report = json.loads((project / 'integration_final17/directory_check/result.json').read_text())
        assert directory_report['success']
        assert sum(len(d['files']) for d in directory_report['disks']) == 59
        assert not {'02-E', 'A2-J'} & {f['name'] for d in directory_report['disks'] for f in d['files']}
    report = {
        'success': True,
        'scope': 'Clean tool/source rebuild from supplied decoded data and captured entry RAM',
        'build': '17',
        'rebuild_script_sha256': digest(Path(__file__)),
        'package_build_inputs': package_build_inputs,
        'adapter_verification': 'Covered by separate native Build17 evidence; clean rebuild verifies exact image bytes',
        'directory_verification_performed': directory_report is not None,
        'directory_verification': directory_report,
        'original_media_extraction_performed': False,
        'emulator_run_performed': False,
        'full_playthrough': False,
        'input_capture_sha256': digest(project / 'integration_final17/entry_reference/entry_ram.bin'),
        'all_56_repacked_streams_byte_identical': len(packed) == 56,
        'krill': krill, 'packed_segments': packed, 'images': images,
        'tools': versions, 'commands': calls,
        'elapsed_seconds': round(time.monotonic() - started, 3),
    }
    (work / 'rebuild_result.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'success': True, 'images': images,
                      'report': str(work / 'rebuild_result.json')}, indent=2))


if __name__ == '__main__':
    main()
