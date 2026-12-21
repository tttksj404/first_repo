from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import time
from pathlib import Path, PurePosixPath
from typing import Final, NotRequired, TypedDict

SOURCE: Final = Path('/Users/tttksj/Documents/ChatGPT/coin')
LOG: Final = Path('/Users/tttksj/Library/Logs/CodexCleanup/coin-folder-backup-20261010')
OUTPUT: Final = LOG / 'snapshot'
VAULT: Final = Path('/Users/tttksj/Library/Application Support/CodexRecoveryVault/coin-folder-backup-20261010')
REGENERABLE: Final = frozenset({'.git', '.venv', 'venv', 'node_modules', '__pycache__', '.pytest_cache', '.ruff_cache', '.mypy_cache'})


class RemovalGateError(RuntimeError):
    """The explicitly authorized removal lacks preservation evidence."""


class FileRecord(TypedDict):
    path: str
    size_bytes: int
    sha256: str
    mtime_ns: NotRequired[int]
    inode: NotRequired[int]


class LinkRecord(TypedDict):
    path: str
    target: str


class PrivateRecord(TypedDict):
    path: str
    reason: str
    size_bytes: NotRequired[int]
    sha256: NotRequired[str]
    target: NotRequired[str]
    vault_preserved: NotRequired[bool]
    vault_relpath: NotRequired[str]


class PathRecord(TypedDict):
    path: str


class ArchiveRecord(TypedDict):
    name: str
    size_bytes: int
    sha256: str


class Manifest(TypedDict):
    files: list[FileRecord]
    directories: list[PathRecord]
    symlinks: list[LinkRecord]
    private_exclusions: list[PrivateRecord]
    regenerable_excluded_directories: list[PathRecord]
    archive: ArchiveRecord
    release_assets: NotRequired[list[ArchiveRecord]]


class ProtectedRecord(TypedDict):
    exists: bool
    sha256: str | None


class DirectoryIdentity(TypedDict):
    device: int
    inode: int


class GitSettingsRecord(TypedDict):
    git_relative_path: str
    vault_relative_path: str
    size_bytes: int
    sha256: str


class GitSettingsProof(TypedDict):
    all_checks_pass: bool
    records: list[GitSettingsRecord]


class GitCheckpointRef(TypedDict):
    ref: str
    sha: str
    object_type: str


class GitCheckpointProof(TypedDict):
    all_checks_pass: bool
    refs: list[GitCheckpointRef]
    files: list[FileRecord]
    pack_objects_exact_unique_set: bool


class Contract(TypedDict):
    local_head: str
    git_status: str
    protected: dict[str, ProtectedRecord]
    authorization: str


class GateProof(TypedDict):
    verdict: NotRequired[str]
    all_checks_pass: NotRequired[bool]
    checks: dict[str, bool]
    download_sha256: NotRequired[str]
    download_size_bytes: NotRequired[int]
    manifest_sha256: NotRequired[str]
    archive_sha256: NotRequired[str]


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open('rb') as handle:
        while block := handle.read(8 * 1024 * 1024):
            value.update(block)
    return value.hexdigest()


def run(args: list[str]) -> str:
    result = subprocess.run(args, capture_output=True, text=True, check=True)
    return result.stdout.strip()


def child(root: Path, name: str) -> Path:
    parts = PurePosixPath(name)
    if parts.is_absolute() or '..' in parts.parts or not parts.parts:
        raise RemovalGateError('Unsafe preserved relative path')
    return root / name


def require_proof(path: Path, remote: bool = False) -> GateProof:
    proof: GateProof = json.loads(path.read_text())
    passed = proof.get('all_checks_pass') is True if remote else proof.get('verdict') == 'PASS'
    if not passed or not proof['checks'] or any(item is not True for item in proof['checks'].values()):
        raise RemovalGateError(f'Preservation gate failed: {path.name}')
    return proof


def check_protected(contract: Contract) -> None:
    identities: dict[str, DirectoryIdentity] = json.loads((LOG / 'protected-directory-identities.json').read_text())
    for name, expected in contract['protected'].items():
        path = Path(name)
        if path.exists() != expected['exists']:
            raise RemovalGateError('An unrelated protected path changed existence')
        expected_hash = expected['sha256']
        if expected_hash is not None and digest(path) != expected_hash:
            raise RemovalGateError('An unrelated protected configuration changed')
        if name in identities:
            identity = path.stat()
            if (identity.st_dev, identity.st_ino) != (identities[name]['device'], identities[name]['inode']):
                raise RemovalGateError('An unrelated protected directory was replaced')


def check_idle() -> None:
    result = subprocess.run(['lsof', '-nP', '+D', str(SOURCE), '-Fpcfn'], capture_output=True, text=True)
    (LOG / 'predelete-open-files.txt').write_text(result.stdout)
    if result.stdout.strip() or result.stderr.strip() or result.returncode not in (0, 1):
        raise RemovalGateError('Coin folder still has an open file or process')


def check_git_settings(source_present: bool) -> None:
    proof: GitSettingsProof = json.loads((LOG / 'git-local-settings-vault-verification.json').read_text())
    if proof['all_checks_pass'] is not True:
        raise RemovalGateError('Local Git settings lack private preservation')
    for row in proof['records']:
        targets = [child(VAULT, row['vault_relative_path'])]
        if source_present:
            targets.append(child(SOURCE / '.git', row['git_relative_path']))
        for path in targets:
            if path.is_symlink() or not path.is_file() or path.stat().st_size != row['size_bytes'] or digest(path) != row['sha256']:
                raise RemovalGateError('Local Git settings differ from the private preserved copy')


def check_git_checkpoints(source_present: bool) -> None:
    proof: GitCheckpointProof = json.loads((LOG / 'git-checkpoint-vault-verification.json').read_text())
    if proof['all_checks_pass'] is not True or proof['pack_objects_exact_unique_set'] is not True:
        raise RemovalGateError('Local Codex checkpoint objects lack private preservation')
    expected_refs = {row['ref']: row['sha'] for row in proof['refs']}
    if not expected_refs or len(expected_refs) != len(proof['refs']):
        raise RemovalGateError('Checkpoint ref inventory is empty or duplicated')
    if len(proof['files']) != 3 or {Path(row['path']).suffix for row in proof['files']} != {'.pack', '.idx', '.rev'}:
        raise RemovalGateError('Checkpoint pack and derived index inventory is incomplete')
    for row in proof['files']:
        path = Path(row['path'])
        if path.parent != VAULT / 'git-local-metadata' or path.is_symlink() or not path.is_file():
            raise RemovalGateError('Unsafe private checkpoint preservation path')
        if path.stat().st_size != row['size_bytes'] or digest(path) != row['sha256']:
            raise RemovalGateError('Private checkpoint pack or index changed')
    if source_present:
        current = run(['git', '-C', str(SOURCE), 'for-each-ref', '--format=%(refname) %(objectname)', 'refs/codex/'])
        current_refs = dict(line.split() for line in current.splitlines())
        if current_refs != expected_refs:
            raise RemovalGateError('Original local Codex checkpoint refs changed')


def validate_source(manifest: Manifest) -> tuple[int, int]:
    for rows in (manifest['files'], manifest['directories'], manifest['symlinks'], manifest['private_exclusions'], manifest['regenerable_excluded_directories']):
        paths = [row['path'] for row in rows]
        if len(paths) != len(set(paths)):
            raise RemovalGateError('Duplicate source preservation path')
    expected_files = {row['path']: row for row in manifest['files']}
    expected_private = {row['path']: row for row in manifest['private_exclusions']}
    expected_links = {row['path']: row['target'] for row in manifest['symlinks']}
    expected_directories = {row['path'] for row in manifest['directories']}
    expected_regenerable = {row['path'] for row in manifest['regenerable_excluded_directories']}
    groups = [set(expected_files), set(expected_private), set(expected_links), expected_directories, expected_regenerable]
    for index, group in enumerate(groups):
        if any(group & other for other in groups[index + 1:]):
            raise RemovalGateError('Overlapping source preservation records')
    found_files: set[str] = set()
    found_dirs: set[str] = set()
    found_regenerable: set[str] = set()
    bytes_verified = 0
    for parent, directories, names in os.walk(SOURCE, topdown=True, followlinks=False):
        kept: list[str] = []
        parent_path = Path(parent)
        for name in directories:
            path = parent_path / name
            relative = path.relative_to(SOURCE).as_posix()
            if relative in expected_regenerable:
                if name not in REGENERABLE or path.is_symlink():
                    raise RemovalGateError('Unapproved regenerable directory exclusion')
                found_regenerable.add(relative)
            elif path.is_symlink():
                names.append(name)
            else:
                found_dirs.add(relative)
                kept.append(name)
        directories[:] = kept
        for name in names:
            path = parent_path / name
            relative = path.relative_to(SOURCE).as_posix()
            found_files.add(relative)
            if path.is_symlink():
                target = expected_links.get(relative)
                if target is None and relative in expected_private:
                    target = expected_private[relative].get('target')
                if target is None or os.readlink(path) != target:
                    raise RemovalGateError('Source symlink changed or lacks preservation metadata')
                continue
            if not stat.S_ISREG(path.lstat().st_mode):
                raise RemovalGateError('A nonregular filesystem node lacks reversible preservation')
            before = path.stat()
            actual_hash = digest(path)
            after = path.stat()
            if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns):
                raise RemovalGateError('Source changed during final verification')
            if relative in expected_files:
                row = expected_files[relative]
                if after.st_size != row['size_bytes'] or actual_hash != row['sha256']:
                    raise RemovalGateError('Source archive file changed after preservation')
            elif relative in expected_private:
                private = expected_private[relative]
                if private.get('vault_preserved') is not True or after.st_size != private.get('size_bytes') or actual_hash != private.get('sha256'):
                    raise RemovalGateError('Source private file lacks exact vault preservation')
                copy = child(VAULT, private.get('vault_relpath', relative))
                if copy.is_symlink() or not copy.is_file() or copy.stat().st_size != after.st_size or digest(copy) != actual_hash:
                    raise RemovalGateError('Private recovery vault does not match source')
            else:
                raise RemovalGateError('An additional source file lacks preservation')
            bytes_verified += after.st_size
    if found_files != set(expected_files) | set(expected_private) | set(expected_links):
        raise RemovalGateError('Source file inventory differs from preserved inventory')
    if found_dirs != expected_directories or found_regenerable != expected_regenerable:
        raise RemovalGateError('Source directory inventory differs from preserved inventory')
    return len(found_files), bytes_verified


def remove() -> None:
    if SOURCE.is_symlink() or not SOURCE.is_dir() or SOURCE.resolve() != SOURCE:
        raise RemovalGateError('Deletion root is not the explicitly authorized coin folder')
    source_stat = SOURCE.stat()
    manifest_path = OUTPUT / 'manifest.json'
    manifest: Manifest = json.loads(manifest_path.read_text())
    contract: Contract = json.loads((LOG / 'contract.json').read_text())
    snapshot = require_proof(LOG / 'independent-snapshot-verification.json')
    remote = require_proof(LOG / 'remote-verification.json', remote=True)
    require_proof(LOG / 'independent-predelete-verification.json')
    archive = manifest['archive']
    if snapshot.get('archive_sha256') != archive['sha256'] or remote.get('download_sha256') != archive['sha256'] or remote.get('download_size_bytes') != archive['size_bytes'] or remote.get('manifest_sha256') != digest(manifest_path):
        raise RemovalGateError('Remote proof does not anchor the current manifest and archive')
    if 'No further confirmation is required' not in contract['authorization']:
        raise RemovalGateError('Explicit deletion authorization is missing')
    if run(['git', '-C', str(SOURCE), 'rev-parse', 'HEAD']) != contract['local_head'] or run(['git', '-C', str(SOURCE), 'status', '--short', '--untracked-files=all']) != contract['git_status'].strip():
        raise RemovalGateError('Original local checkout changed')
    check_protected(contract)
    check_git_settings(source_present=True)
    check_git_checkpoints(source_present=True)
    count, size = validate_source(manifest)
    check_idle()
    final_stat = SOURCE.stat()
    if (source_stat.st_dev, source_stat.st_ino) != (final_stat.st_dev, final_stat.st_ino):
        raise RemovalGateError('Deletion root was replaced')
    disk_before = shutil.disk_usage(SOURCE.parent)
    journal = {'phase': 'preserved_and_verified', 'source_root': str(SOURCE), 'source_device': source_stat.st_dev, 'source_inode': source_stat.st_ino, 'verified_file_count': count, 'verified_source_bytes': size, 'archive_sha256': archive['sha256'], 'manifest_sha256': digest(manifest_path), 'free_before_bytes': disk_before.free, 'started_at_unix': time.time()}
    journal_path = LOG / 'deletion-journal.json'
    journal_path.write_text(json.dumps(journal, indent=2) + '\n')
    shutil.rmtree(SOURCE)
    if SOURCE.exists() or SOURCE.is_symlink():
        raise RemovalGateError('Coin folder still exists after authorized removal')
    local_archive = child(OUTPUT, archive['name'])
    if local_archive.parent != OUTPUT or local_archive.is_symlink():
        raise RemovalGateError('Unsafe archive cleanup path')
    if local_archive.exists():
        if local_archive.stat().st_size != archive['size_bytes'] or digest(local_archive) != archive['sha256']:
            raise RemovalGateError('Local archive changed; keep it for inspection')
        local_archive.unlink()
    for part in manifest.get('release_assets', []):
        local_part = child(OUTPUT, part['name'])
        if local_part.parent != OUTPUT or local_part.is_symlink():
            raise RemovalGateError('Unsafe Release part cleanup path')
        if local_part.exists():
            if local_part.stat().st_size != part['size_bytes'] or digest(local_part) != part['sha256']:
                raise RemovalGateError('Local Release part changed; keep it for inspection')
            local_part.unlink()
    scratch = OUTPUT / 'split-scan'
    if scratch.exists():
        if scratch.is_symlink():
            raise RemovalGateError('Unsafe split scan scratch path')
        shutil.rmtree(scratch)
    remote_files = {row['path']: row for row in manifest['files']}
    redundant_copies = 0
    redundant_bytes = 0
    for parent, directories, names in os.walk(VAULT, topdown=True, followlinks=False):
        directories[:] = [name for name in directories if not (Path(parent) / name).is_symlink()]
        for name in names:
            copy = Path(parent) / name
            relative = copy.relative_to(VAULT).as_posix()
            record = remote_files.get(relative)
            if record is None or copy.is_symlink() or not copy.is_file():
                continue
            if copy.stat().st_size == record['size_bytes'] and digest(copy) == record['sha256']:
                redundant_copies += 1
                redundant_bytes += copy.stat().st_size
                copy.unlink()
    check_protected(contract)
    check_git_settings(source_present=False)
    check_git_checkpoints(source_present=False)
    disk_after = shutil.disk_usage(SOURCE.parent)
    journal.update({'phase': 'deleted_and_verified', 'coin_folder_absent': True, 'staging_archive_absent': not local_archive.exists(), 'staging_parts_absent': all(not child(OUTPUT, part['name']).exists() for part in manifest.get('release_assets', [])), 'protected_paths_unchanged': True, 'removed_redundant_vault_copies': redundant_copies, 'removed_redundant_vault_bytes': redundant_bytes, 'free_after_bytes': disk_after.free, 'free_delta_bytes': disk_after.free - disk_before.free, 'finished_at_unix': time.time()})
    journal_path.write_text(json.dumps(journal, indent=2) + '\n')
    print(json.dumps(journal), flush=True)


if __name__ == '__main__':
    if sys.argv[1:] != ['remove']:
        raise RemovalGateError('Expected the explicitly authorized remove phase')
    remove()
