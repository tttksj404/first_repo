from __future__ import annotations

import hashlib
import json
import os
import tarfile
from pathlib import Path

SOURCE = Path('/Users/tttksj/first_repo')
LOG = Path('/Users/tttksj/Library/Logs/CodexCleanup/storage-recovery-20261010-7b18701b')
OUTPUT = LOG / 'runtime-archive'


def repack() -> None:
    manifest_path = OUTPUT / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    previous = json.loads((LOG / 'archive-members-verification-before-secret-exclusion.json').read_text())
    blocked = {r['path'] for r in previous['samples']['extra_secret_pattern_hits']}
    if len(blocked) != 3 or not previous['passed_core_member_integrity']:
        raise RuntimeError('Unexpected exclusion evidence')
    manifest['files'] = [record for record in manifest['files'] if record['path'] not in blocked]
    manifest['excluded'].extend({'path': name, 'reason': 'independent JWT-shaped token finding; preserved locally and excluded from remote upload'} for name in sorted(blocked))
    archive = OUTPUT / manifest['archive']['name']
    rebuilt = archive.with_name(archive.name + '.rebuild')
    with tarfile.open(rebuilt, 'w:gz', compresslevel=1) as package:
        for record in manifest['files']:
            path = SOURCE / record['path']
            before = path.stat()
            expected = record['size_bytes'], record['mtime_ns'], record['inode']
            if path.resolve() != path or (before.st_size, before.st_mtime_ns, before.st_ino) != expected:
                raise RuntimeError('Source changed before repacking: ' + record['path'])
            package.add(path, arcname=record['path'], recursive=False)
            after = path.stat()
            if (after.st_size, after.st_mtime_ns, after.st_ino) != expected:
                raise RuntimeError('Source changed during repacking: ' + record['path'])
    digest = hashlib.sha256()
    with rebuilt.open('rb') as handle:
        while chunk := handle.read(8 * 1024 * 1024):
            digest.update(chunk)
    os.replace(rebuilt, archive)
    manifest['archive'].update(sha256=digest.hexdigest(), size_bytes=archive.stat().st_size)
    manifest['summary'].update(files=len(manifest['files']), source_bytes=sum(r['size_bytes'] for r in manifest['files']), excluded_files=len(manifest['excluded']))
    manifest['secret_scan']['independent_jwt_candidates_excluded'] = sorted(blocked)
    manifest['secret_scan']['supplemental_jwt_slack_gitlab_google_npm_prefixes_scanned'] = False
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    print(json.dumps({'archive': manifest['archive'], 'summary': manifest['summary'], 'blocked_files_preserved': len(blocked)}), flush=True)


if __name__ == '__main__':
    repack()
