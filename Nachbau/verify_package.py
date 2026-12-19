#!/usr/bin/env python3
"""Check every file recorded in manifest.json without running game or tools."""
from pathlib import Path
import hashlib
import json

HERE = Path(__file__).resolve().parent


def main():
    manifest = json.loads((HERE / 'manifest.json').read_text())
    errors = []
    for row in manifest['files']:
        path = HERE / row['path']
        if not path.is_file():
            errors.append({'path': row['path'], 'error': 'missing'})
            continue
        data = path.read_bytes()
        if len(data) != row['bytes'] or hashlib.sha256(data).hexdigest() != row['sha256']:
            errors.append({'path': row['path'], 'error': 'size/hash mismatch'})
    print(json.dumps({'verified_files': len(manifest['files']), 'errors': errors,
                      'success': not errors}, indent=2))
    raise SystemExit(bool(errors))


if __name__ == '__main__':
    main()
