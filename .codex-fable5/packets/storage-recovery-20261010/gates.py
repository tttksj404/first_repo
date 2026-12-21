from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import re
import stat
import subprocess
import time
from pathlib import Path

SOURCE = Path('/Users/tttksj/first_repo')
LOG = Path('/Users/tttksj/Library/Logs/CodexCleanup/storage-recovery-20261010-7b18701b')
MANIFEST = LOG / 'runtime-archive/manifest.json'
EXTRA = re.compile(
    rb'(?i)(?:access[_-]?key|authorization|api[_-]?token|private[_-]?key)[\x22\x27]?\s*[:=]\s*[\x22\x27]?(?:bearer\s+|basic\s+)?[a-z0-9_./+=:@-]{12,}'
)
EXTRA_MARKERS = (b'accesskey', b'access_key', b'access-key', b'authorization', b'apitoken', b'api_token', b'api-token', b'privatekey', b'private_key', b'private-key')
TOKEN_PREFIX = re.compile(
    rb'(?:eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}'
    rb'|xox[baprs]-[A-Za-z0-9-]{12,}|glpat-[A-Za-z0-9_-]{16,}'
    rb'|AIza[0-9A-Za-z_-]{30,}|npm_[A-Za-z0-9]{20,}'
    rb'|github_pat_[A-Za-z0-9_]{20,})'
)
TOKEN_MARKERS = (b'eyj', b'xox', b'glpat-', b'aiza', b'npm_', b'github_pat_')


def run(*args: str) -> bytes:
    return subprocess.run(args, capture_output=True, check=True).stdout


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open('rb') as handle:
        while chunk := handle.read(8 * 1024 * 1024):
            value.update(chunk)
    return value.hexdigest()


def tracked() -> set[str]:
    return {os.fsdecode(p) for p in run('git', '-C', str(SOURCE), 'ls-files', '-z', '--', 'quant_runtime*').split(b'\0') if p}


def active_paths() -> list[dict]:
    roots = {p.name for p in SOURCE.glob('quant_runtime*') if p.is_dir()}
    records = []
    output = subprocess.run(['lsof', '-nP', '-Fpcn'], capture_output=True, text=True, timeout=30)
    if output.returncode != 0 or not output.stdout:
        raise RuntimeError('Full open-file inspection unavailable')
    pid = None
    for line in output.stdout.splitlines():
        if line.startswith('p'):
            pid = int(line[1:])
        elif line.startswith('n') and line[1:].startswith(str(SOURCE) + '/quant_runtime'):
            path = line[1:].removesuffix(' (deleted)')
            records.append({'pid': pid, 'path': path, 'source': 'lsof'})
    output = run('ps', '-axo', 'pid=,args=').decode(errors='replace')
    for line in output.splitlines():
        fields = line.strip().split(None, 1)
        if len(fields) != 2 or int(fields[0]) == os.getpid():
            continue
        for match in re.finditer(r'(?<![A-Za-z0-9_])quant_runtime[A-Za-z0-9_.-]*(?:/[^\s\x22\x27;]*)?', fields[1]):
            relative = match.group().rstrip(',)')
            if relative.split('/')[0] in roots:
                records.append({'pid': int(fields[0]), 'path': str(SOURCE / relative), 'source': 'process argument'})
    return list({(r['pid'], r['path'], r['source']): r for r in records}.values())


def in_use(path: Path, active: list[dict]) -> bool:
    for record in active:
        root = Path(record['path'])
        if path == root or root in path.parents or path in root.parents:
            return True
    return False


def check_file(record: dict, names: set[str], active: list[dict]) -> Path:
    relative = Path(record['path'])
    if relative.is_absolute() or '..' in relative.parts or not relative.parts[0].startswith('quant_runtime'):
        raise RuntimeError('Unsafe candidate path')
    path = SOURCE / relative
    if path.resolve() != path or record['path'] in names or record['tracked']:
        raise RuntimeError('Protected or symlink candidate: ' + record['path'])
    current = path.lstat()
    if not stat.S_ISREG(current.st_mode):
        raise RuntimeError('Nonregular candidate')
    if (current.st_size, current.st_mtime_ns, current.st_ino) != (record['size_bytes'], record['mtime_ns'], record['inode']):
        raise RuntimeError('Candidate changed: ' + record['path'])
    if current.st_mtime > time.time() - 7 * 86400:
        raise RuntimeError('Recent candidate')
    if in_use(path, active):
        raise RuntimeError('Candidate is active: ' + record['path'])
    if digest(path) != record['sha256']:
        raise RuntimeError('Candidate hash mismatch: ' + record['path'])
    return path


def supplemental_secret_match(path: Path) -> bool:
    opener = gzip.open if path.suffix == '.gz' else open
    carry = b''
    with opener(path, 'rb') as handle:
        while chunk := handle.read(8 * 1024 * 1024):
            data = carry + chunk
            lower = data.lower()
            for marker in EXTRA_MARKERS + TOKEN_MARKERS:
                position = lower.find(marker)
                while position >= 0:
                    if EXTRA.match(data, position) or TOKEN_PREFIX.match(data, position):
                        return True
                    position = lower.find(marker, position + len(marker))
            carry = data[-4096:]
    return False


def prepare() -> None:
    manifest = json.loads(MANIFEST.read_text())
    active = active_paths()
    names = tracked()
    blocked = []
    for record in manifest['files']:
        if supplemental_secret_match(SOURCE / record['path']):
            blocked.append(record['path'])
        if record['delete_after_remote_verification']:
            if in_use(SOURCE / record['path'], active):
                record['delete_after_remote_verification'] = False
                record['preserved_reason'] = 'fresh process/open-file inspection'
            else:
                check_file(record, names, active)
    if blocked:
        (LOG / 'additional-secret-exclusions.json').write_text(json.dumps({'paths': blocked}, indent=2))
        raise RuntimeError('Supplemental credential pattern found; do not upload archive')
    manifest['inactive_check'] = {'checked_at_unix': time.time(), 'method': 'full lsof and process arguments; tracked set, inode, size, mtime, SHA256', 'active_paths_preserved': active, 'before_deletion_recheck_required': True}
    manifest['secret_scan']['supplemental_json_headers_and_access_keys_scanned'] = True
    manifest['secret_scan']['supplemental_jwt_slack_gitlab_google_npm_prefixes_scanned'] = True
    manifest['summary']['delete_files'] = sum(r['delete_after_remote_verification'] for r in manifest['files'])
    manifest['summary']['delete_bytes'] = sum(r['size_bytes'] for r in manifest['files'] if r['delete_after_remote_verification'])
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    print(json.dumps({'prepared': True, 'summary': manifest['summary'], 'active_paths': active}, ensure_ascii=False), flush=True)


def delete() -> None:
    manifest = json.loads(MANIFEST.read_text())
    proof = json.loads((LOG / 'remote-verification.json').read_text())
    if not (proof['private'] and proof['manifest_sha256'] == digest(MANIFEST) and proof['download_sha256'] == manifest['archive']['sha256'] and proof['download_size_bytes'] == manifest['archive']['size_bytes'] and proof['remote_commit'] == proof['pushed_commit'] and proof['archive_members_verified']):
        raise RuntimeError('Remote verification incomplete')
    records = [r for r in manifest['files'] if r['delete_after_remote_verification']]
    names = tracked()
    active = active_paths()
    for record in records:
        check_file(record, names, active)
    # Refresh open paths after the full hash pass, immediately before unlinking.
    active = active_paths()
    names = tracked()
    for record in records:
        path = SOURCE / record['path']
        if record['path'] in names or in_use(path, active):
            raise RuntimeError('Protection changed before deletion')
    journal = LOG / 'deleted-runtime-files.jsonl'
    total = 0
    with journal.open('x') as output:
        for record in records:
            path = SOURCE / record['path']
            current = path.lstat()
            if path.resolve() != path or (current.st_size, current.st_mtime_ns, current.st_ino) != (record['size_bytes'], record['mtime_ns'], record['inode']):
                raise RuntimeError('Candidate changed at unlink')
            path.unlink()
            output.write(json.dumps({'path': record['path'], 'size_bytes': record['size_bytes'], 'sha256': record['sha256']}) + '\n')
            total += record['size_bytes']
    print(json.dumps({'deleted_files': len(records), 'deleted_bytes': total}), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('phase', choices=('prepare', 'delete'))
    phase = parser.parse_args().phase
    prepare() if phase == 'prepare' else delete()
