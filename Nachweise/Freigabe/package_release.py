#!/usr/bin/env python3
"""Archive fixed Build17 media, source rebuild and closed native evidence.

Requires the separate, hash-bound Root acceptance produced after review.
Does not build, execute an emulator, publish, or alter development evidence.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import shutil
import zipfile

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
ROOT = PROJECT.parent
CURRENT = PROJECT / 'integration_final17'
OUTPUT = ROOT / 'deliverables'
NAME = 'Rubicon_Build17_Krill_Dali_35T'
MEDIA = {
    'A': '7a4c667b83dfcdce8c09806ff5a7c8fc81283df9ef63438ac4b6996610b44e4a',
    'B': '38fb978b32704fec31125e625e143b1645856e59cc409bfcf88528d8f767229f',
}


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for data in iter(lambda: stream.read(1048576), b''):
            h.update(data)
    return h.hexdigest()


def encode(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + '\n').encode()


def main():
    acceptance_path = HERE / 'root_acceptance.json'
    acceptance = json.loads(acceptance_path.read_text())
    assert acceptance['build'] == 17 and acceptance['status'] == 'accepted'
    assert acceptance['accepted_by'] == '/root'
    assert acceptance['media_sha256'] == MEDIA
    assert acceptance['full_playthrough'] is True
    assert acceptance['completed_levels'] == [1, 2, 3, 4, 5]
    assert acceptance['ending_and_menu_reviewed'] is True
    assert acceptance['unresolved_release_blockers'] == []
    for record in acceptance['evidence']:
        source = Path(record['path']).resolve()
        assert source.is_relative_to(ROOT) and source.is_file()
        assert sha(source) == record['sha256'], str(source)
    built = json.loads((CURRENT / 'build/build_result.json').read_text())
    rebuild = json.loads((HERE / 'rebuild_work/rebuild_result.json').read_text())
    assert built['build_number'] == 17 and rebuild['success']
    assert rebuild['build'] == '17'
    assert {row['file']: row['sha256'] for row in rebuild['images']} == {
        f'rubicon_{side.lower()}_candidate.d64': digest
        for side, digest in MEDIA.items()
    }
    assert all(row['all_bytes_equal'] for row in rebuild['images'])
    assert [built['disks'][s]['used_blocks'] for s in ('A', 'B')] == [133, 594]
    assert [built['disks'][s]['files'] for s in ('A', 'B')] == [8, 51]
    entries, paths = {}, {}

    def add(name, path=None, data=None, role='evidence'):
        assert name not in entries and not name.startswith('/') and '..' not in Path(name).parts
        if path is not None:
            path = Path(path).resolve()
            assert path.is_relative_to(ROOT) and path.is_file()
            size, digest = path.stat().st_size, sha(path)
            paths[str(path)] = {'archive_path': name, 'sha256': digest}
        else:
            assert isinstance(data, bytes)
            size, digest = len(data), hashlib.sha256(data).hexdigest()
        entries[name] = {'source': path, 'data': data,
                         'row': {'path': name, 'bytes': size,
                                 'sha256': digest, 'role': role}}

    def tree(folder, prefix, role):
        for path in sorted(folder.rglob('*')):
            if not path.is_file():
                continue
            rel = path.relative_to(folder)
            if '__pycache__' in rel.parts or path.suffix in ('.pyc', '.tmp'):
                continue
            # Reused pre/after snapshots are scratch buffers. Their immutable
            # per-event hashes and all input audit JSONL records are included.
            if path.name in ('vice_input_before.vsf', 'vice_input_next.vsf'):
                continue
            add(prefix + '/' + str(rel), path, role=role)

    OUTPUT.mkdir(exist_ok=True)
    final_paths = []
    for side in ('A', 'B'):
        path = CURRENT / 'build' / f'rubicon_{side.lower()}_candidate.d64'
        assert path.stat().st_size == 174848 and sha(path) == MEDIA[side]
        name = f'Rubicon_Build17_Seite_{side}_35T.d64'
        target = OUTPUT / name
        if target.exists():
            assert sha(target) == MEDIA[side]
        else:
            shutil.copy2(path, target)
        final_paths.append(target)
        add('Disketten/' + name, target, role='current_accepted_build17_image')
    docs = CURRENT / 'docs/build/DOCS.prg'
    add('DOCS.prg', docs, role='same_standalone_docs_as_disk_A')
    readme = HERE / 'README_BUILD17_DE.txt'
    assert readme.is_file()
    add('README_DE.txt', readme, role='current_release_instructions_and_scope')
    target_readme = OUTPUT / 'Rubicon_Build17_Liesmich.txt'
    if target_readme.exists():
        assert sha(target_readme) == sha(readme)
    else:
        shutil.copy2(readme, target_readme)
    final_paths.append(target_readme)
    tree(HERE / 'reproduction', 'Nachbau', 'self_contained_source_reproduction')
    tree(CURRENT, 'Nachweise/workspace/rubicon_project/integration_final17',
         'closed_build17_source_or_native_evidence')
    tree(PROJECT / 'integration_hotkeys',
         'Nachweise/workspace/rubicon_project/integration_hotkeys',
         'hotkey_development_and_native_evidence_with_original_scope')
    tree(PROJECT / 'integration_grouped16',
         'Historie/Verworfene_Gruppierung_Build16',
         'rejected_grouping_experiment_not_current_release')
    for name in ('prepare_rebuild.py', 'package_release.py'):
        add('Historie/Verworfene_Gruppierung_Build16/Paketvorbereitung/' + name,
            PROJECT / 'release_final16' / name,
            role='unexecuted_finalization_preparation_for_rejected_build16')
    for name in ('prepare_rebuild.py', 'package_release.py', 'root_acceptance.json',
                 'REBUILD_SCOPE_DE.txt', 'analyze_capacity.py', 'capacity_analysis.json',
                 'review_native_run.py', 'native_run_review.json', 'visual_review.json',
                 'rebuild_work/rebuild_result.json'):
        add('Nachweise/Freigabe/' + name, HERE / name,
            role='current_root_acceptance_or_reproduction_result')
    for name in ('vice_session.py', 'vice_input.py', 'vice_input_README.md'):
        path = ROOT / 'tools' / name
        if path.is_file():
            add('Nachweise/workspace/tools/' + name, path,
                role='audited_normal_native_input_implementation')
    original_records = []
    for name in ('c64pp_s1_source.json', 'c64pp_s2_source.json',
                 'c64pp_nbz_s1_source.json', 'c64pp_nbz_s2_source.json'):
        record_path = PROJECT / 'analysis' / name
        record = json.loads(record_path.read_text())
        original = PROJECT / 'originals' / record['filename']
        assert original.stat().st_size == record['size']
        assert sha(original) == record['sha256']
        add('Originale/' + original.name, original,
            role='unchanged_original_preservation_image')
        add('Originale/Quellen/' + name, record_path,
            role='recorded_original_download_provenance')
        original_records.append(record)
    add('Originale/provenance.json', data=encode({
        'scope': 'Four unchanged G64/NBZ files from one preservation collection; no new physical flux capture or independent authentication claimed',
        'files': original_records,
    }), role='original_media_provenance_scope')
    tree(PROJECT / 'release_staging_13/package/reports/trainer_comparison',
         'Trainervergleich', 'existing_menu_only_comparison_with_original_scope')
    baseline = OUTPUT / 'Rubicon_C64_Krill_Dali_35T.zip'
    assert sha(baseline) == 'c17e11186bc4c2e13663f3fde93d9794d055559e2edd61403300c08a1e5ed0c0'
    add('Historie/Rubicon_Build13_Abgenommener_Durchlauf.zip', baseline,
        role='unchanged_prior_unassisted_full_playthrough_and_original_media')
    add('PATH_MAP.json', data=encode({'scope': 'Absolute workspace evidence paths mapped to exact archive members',
                                    'paths': paths}), role='evidence_path_mapping')
    sums = ''.join(item['row']['sha256'] + '  ' + name + '\n'
                   for name, item in sorted(entries.items()))
    add('SHA256SUMS', data=sums.encode(), role='member_hash_list')
    manifest = {
        'schema': 'rubicon-build17-release-v1', 'build': 17,
        'status': 'accepted_by_root', 'media_sha256': MEDIA,
        'full_playthrough': True,
        'playthrough_trainer_scope': acceptance['playthrough_trainer_scope'],
        'root_acceptance_sha256': sha(acceptance_path),
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'self_exclusion': 'This manifest excludes itself',
        'files': [item['row'] for _, item in sorted(entries.items())],
    }
    add('MANIFEST.json', data=encode(manifest), role='final_integrity_manifest')
    archive = OUTPUT / (NAME + '.zip')
    temporary = archive.with_suffix('.building.zip')
    assert not archive.exists() and not temporary.exists()
    with zipfile.ZipFile(temporary, 'x', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, item in sorted(entries.items()):
            if item['source'] is not None:
                assert sha(item['source']) == item['row']['sha256'], name
                z.write(item['source'], name)
            else:
                z.writestr(name, item['data'])
    with zipfile.ZipFile(temporary) as z:
        assert len(z.namelist()) == len(set(z.namelist())) == len(entries)
        assert z.testzip() is None
        for name, item in entries.items():
            data = z.read(name)
            assert len(data) == item['row']['bytes']
            assert hashlib.sha256(data).hexdigest() == item['row']['sha256'], name
    temporary.rename(archive)
    final_paths.append(archive)
    result = {'success': True, 'build': 17, 'members': len(entries),
              'all_crc_and_member_hashes_verified': True,
              'files': [{'path': str(path), 'bytes': path.stat().st_size,
                         'sha256': sha(path)} for path in final_paths]}
    (HERE / 'package_result.json').write_bytes(encode(result))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
