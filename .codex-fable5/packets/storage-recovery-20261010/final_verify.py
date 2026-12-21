from __future__ import annotations

import hashlib
import json
import subprocess
import time
from pathlib import Path

SOURCE = Path('/Users/tttksj/first_repo')
COIN = Path('/Users/tttksj/Documents/ChatGPT/coin')
LOG = Path('/Users/tttksj/Library/Logs/CodexCleanup/storage-recovery-20261010-7b18701b')


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        while chunk := handle.read(8 * 1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def git(root: Path, *args: str) -> str:
    return subprocess.run(['git', '-C', str(root), *args], capture_output=True, text=True, check=True).stdout.rstrip('\n')


def verify() -> None:
    base = json.loads((LOG / 'git-protection-baseline.json').read_text())
    cleanup = json.loads((LOG / 'cleanup.json').read_text())
    manifest = json.loads((LOG / 'runtime-archive/manifest.json').read_text())
    remote = json.loads((LOG / 'remote-verification.json').read_text())
    journal = [json.loads(line) for line in (LOG / 'deleted-runtime-files.jsonl').read_text().splitlines()]
    expected = {r['path']: r for r in manifest['files'] if r['delete_after_remote_verification']}
    tracked_changed = []
    for name, record in base['tracked_current_bytes_sha256'].items():
        path = SOURCE / name
        expected_hash = record if isinstance(record, str) else record['sha256']
        if not path.is_file() or sha256(path) != expected_hash:
            tracked_changed.append(name)
    protected_changed = []
    for record in cleanup['protected']:
        path = Path(record['path'])
        if not path.exists() or path.stat().st_ino != record['inode'] or ('sha256' in record and sha256(path) != record['sha256']):
            protected_changed.append(str(path))
    deletion_matches = len(journal) == len(expected) and {r['path'] for r in journal} == expected.keys()
    deletion_matches &= all(r['size_bytes'] == expected[r['path']]['size_bytes'] and r['sha256'] == expected[r['path']]['sha256'] for r in journal)
    deleted_absent = all(not (SOURCE / name).exists() for name in expected)
    active_root = Path(manifest['active_subtree_preserved'])
    active_args = subprocess.run(['ps', '-axo', 'args='], capture_output=True, text=True, check=True).stdout
    active_process_present = str(active_root) in active_args
    raw_df = subprocess.run(['df', '-k', '/System/Volumes/Data'], capture_output=True, text=True, check=True).stdout
    available_kib = int(raw_df.splitlines()[-1].split()[3])
    checks = {
        'deletion_matches_authorized_manifest': deletion_matches,
        'all_deleted_runtime_targets_absent': deleted_absent,
        'all_tracked_runtime_files_unchanged': not tracked_changed,
        'tracked_runtime_path_set_unchanged': set(git(SOURCE, 'ls-files', '-z', '--', 'quant_runtime*').split('\0')) - {''} == base['tracked_current_bytes_sha256'].keys(),
        'protected_settings_and_roots_unchanged': not protected_changed,
        'coin_head_unchanged': git(COIN, 'rev-parse', 'HEAD') == base['coin_head_before'],
        'coin_branch_unchanged': git(COIN, 'branch', '--show-current') == base['coin_branch_before'],
        'coin_worktree_status_unchanged': git(COIN, 'status', '--porcelain=v1', '-z') == base['coin_untracked_before'],
        'live_runtime_directory_preserved': active_root.is_dir(),
        'live_runtime_process_present': active_process_present,
        'remote_archive_matches_verified_hash': remote['download_sha256'] == manifest['archive']['sha256'],
        'remote_git_manifest_matches_local': remote['manifest_sha256'] == sha256(LOG / 'runtime-archive/manifest.json'),
        'staging_archive_removed': not (LOG / 'runtime-archive' / manifest['archive']['name']).exists(),
        'headroom_at_least_12_gib': available_kib >= 12 * 1024 * 1024,
    }
    report = {
        'checked_at_unix': time.time(), 'checks': checks, 'all_checks_pass': all(checks.values()),
        'initial_available_kib': cleanup['initial_available_kib'], 'final_available_kib': available_kib,
        'runtime_deleted_files': len(journal), 'runtime_deleted_bytes': sum(r['size_bytes'] for r in journal),
        'removed_cache_allocated_kib': sum(r['allocated_kib'] for r in cleanup['cache_inventory'] if r.get('removed')),
        'tracked_runtime_files_verified': len(base['tracked_current_bytes_sha256']),
        'protected_roots_and_settings_verified': len(cleanup['protected']),
        'tracked_changed': tracked_changed, 'protected_changed': protected_changed,
        'remote_commit': remote['remote_commit'], 'release_url': remote['release_url'],
        'external_fable5_audit': 'pending; no actual Fable5 provider configured',
        'df': raw_df,
    }
    (LOG / 'final-verification.json').write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
    if not report['all_checks_pass']:
        raise RuntimeError('Final verification has unresolved findings')


if __name__ == '__main__':
    verify()
