from __future__ import annotations

import gzip
import hashlib
import json
import os
import re
import stat
import subprocess
import tarfile
import time
from pathlib import Path
from typing import BinaryIO, Final

SOURCE: Final = Path('/Users/tttksj/first_repo')
OUTPUT: Final = Path('/Users/tttksj/Library/Logs/CodexCleanup/storage-recovery-20261010-7b18701b/runtime-archive')
ACTIVE: Final = SOURCE / 'quant_runtime_paper50/bitget_external_alpha_shadow'
CHUNK: Final = 8 * 1024 * 1024
LITERAL: Final = re.compile(
    rb'(?i)(?:api[_-]?(?:key|secret)|secret[_-]?key|access[_-]?token|auth(?:entication)?[_-]?token|password|passphrase)[\x22\x27]?\s*[:=]\s*[\x22\x27]?([a-z0-9_./+=:@-]{12,})'
)
PREFIX: Final = re.compile(
    rb'(?:AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9_]{20,}|sk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|(?i:authorization\s*[:=]\s*[\x22\x27]?bearer\s+[a-z0-9._-]{16,}))'
)
MARKERS: Final = tuple(
    (left + separator + right).encode()
    for left, right in (('api', 'key'), ('api', 'secret'), ('secret', 'key'), ('access', 'token'), ('auth', 'token'), ('authentication', 'token'))
    for separator in ('', '_', '-')
) + (b'password', b'passphrase', b'akia', b'ghp_', b'gho_', b'ghu_', b'ghs_', b'ghr_', b'sk-', b'private key', b'authorization')


class ArchiveGateError(RuntimeError):
    pass


def scan_hash(handle: BinaryIO) -> tuple[str, int, bool]:
    digest = hashlib.sha256()
    size = 0
    carry = b''
    suspicious = False
    while chunk := handle.read(CHUNK):
        digest.update(chunk)
        size += len(chunk)
        data = carry + chunk
        lower = data.lower()
        for marker in MARKERS:
            position = lower.find(marker)
            while position >= 0:
                window = data[max(0, position - 64):position + 512]
                suspicious |= bool(PREFIX.search(window) or LITERAL.search(window))
                position = lower.find(marker, position + len(marker))
        carry = data[-4096:]
    return digest.hexdigest(), size, suspicious


def fingerprint(path: Path) -> tuple[int, int, int, int]:
    s = path.stat()
    return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns


def build() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=False)
    tracked = {
        os.fsdecode(p) for p in subprocess.run(
            ['git', '-C', str(SOURCE), 'ls-files', '-z', '--', 'quant_runtime*'],
            capture_output=True, check=True,
        ).stdout.split(b'\0') if p
    }
    records = []
    excluded = []
    cutoff = time.time() - 7 * 86400
    for directory in sorted(SOURCE.glob('quant_runtime*')):
        if not directory.is_dir() or directory.is_symlink():
            continue
        for parent, dirs, names in os.walk(directory, followlinks=False):
            dirs[:] = sorted(d for d in dirs if d not in ('.git', '.venv', 'node_modules', '__pycache__') and not (Path(parent) / d).is_symlink())
            if Path(parent) == ACTIVE or ACTIVE in Path(parent).parents:
                dirs.clear()
                continue
            for name in sorted(names):
                path = Path(parent) / name
                relative = path.relative_to(SOURCE).as_posix()
                s = path.lstat()
                blocked = (not stat.S_ISREG(s.st_mode) or path.resolve() != path or s.st_mtime > cutoff
                           or name.startswith('.env') or any(x in name.lower() for x in ('credential', 'secret', '.pem', '.key'))
                           or name.lower().endswith(('.zip', '.tar', '.tar.gz', '.pyc')))
                if blocked:
                    excluded.append({'path': relative, 'reason': 'recent, nonregular, credential name, or unscanned nested archive'})
                    continue
                before = fingerprint(path)
                with path.open('rb') as handle:
                    digest, size, suspicious = scan_hash(handle)
                if path.suffix == '.gz' and not suspicious:
                    with gzip.open(path, 'rb') as handle:
                        _, _, suspicious = scan_hash(handle)
                if before != fingerprint(path) or size != s.st_size:
                    raise ArchiveGateError('Source changed during inventory: ' + relative)
                if suspicious:
                    excluded.append({'path': relative, 'reason': 'credential-shaped pattern; preserved locally'})
                    continue
                generated = (
                    path.suffix.lower() in ('.jsonl', '.csv', '.parquet', '.sqlite', '.sqlite3', '.db', '.gz')
                    or '.log' in name.lower() or name.lower().endswith(('.out', '.err'))
                )
                protected_name = any(x in name.lower() for x in ('config', 'setting', 'state', 'registry', 'position', 'wallet', 'account'))
                delete = relative not in tracked and generated and not protected_name and s.st_size > 0
                records.append({'path': relative, 'size_bytes': size, 'sha256': digest, 'mode': stat.S_IMODE(s.st_mode),
                                'mtime_ns': s.st_mtime_ns, 'inode': s.st_ino, 'tracked': relative in tracked,
                                'delete_after_remote_verification': delete})
        print('INVENTORIED', directory.name, len(records), flush=True)
    records.sort(key=lambda r: r['path'])
    manifest = {'schema': 'quant-runtime-storage-archive-v1', 'source_root': str(SOURCE),
                'repo': 'tttksj404/coin', 'release_tag': 'quant-runtime-storage-20261010',
                'active_subtree_preserved': str(ACTIVE), 'secret_scan': {'credential_matches_included': 0, 'gzip_payloads_scanned': True},
                'files': records, 'excluded': excluded,
                'archive': {'name': 'quant-runtime-storage-20261010.tar.gz'}}
    (OUTPUT / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    archive = OUTPUT / manifest['archive']['name']
    with tarfile.open(archive, 'w:gz', compresslevel=1) as package:
        for record in records:
            path = SOURCE / record['path']
            current = path.stat()
            if (current.st_size, current.st_mtime_ns, current.st_ino) != (record['size_bytes'], record['mtime_ns'], record['inode']):
                raise ArchiveGateError('Source changed before packing: ' + record['path'])
            package.add(path, arcname=record['path'], recursive=False)
    with archive.open('rb') as handle:
        digest, size, _ = scan_hash(handle)
    manifest['archive'].update({'sha256': digest, 'size_bytes': size})
    manifest['summary'] = {'files': len(records), 'source_bytes': sum(r['size_bytes'] for r in records),
                           'delete_files': sum(r['delete_after_remote_verification'] for r in records),
                           'delete_bytes': sum(r['size_bytes'] for r in records if r['delete_after_remote_verification']),
                           'excluded_files': len(excluded)}
    (OUTPUT / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    print(json.dumps({'archive': manifest['archive'], 'summary': manifest['summary']}, indent=2), flush=True)


if __name__ == '__main__':
    build()
