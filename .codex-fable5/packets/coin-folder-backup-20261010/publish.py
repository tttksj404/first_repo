from __future__ import annotations

import base64
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path
from typing import Final, TypedDict

COIN: Final = Path('/Users/tttksj/Documents/ChatGPT/coin')
LOG: Final = Path('/Users/tttksj/Library/Logs/CodexCleanup/coin-folder-backup-20261010')
OUTPUT: Final = LOG / 'snapshot'
REPO: Final = 'tttksj404/coin'
BRANCH: Final = 'codex/coin-folder-backup-20261010'
TAG: Final = 'coin-folder-backup-20261010'
FOLDER: Final = 'handoff/local-folder-backup-20261010'
STATE: Final = LOG / 'publish-state.json'


class PublicationGateError(RuntimeError):
    """A required local or remote preservation condition did not hold."""


class PublicationState(TypedDict):
    phase: str
    commit: str
    tree: str
    parent: str
    branch: str
    blobs: dict[str, str]
    manifest_sha256: str
    tag: str


def run(args: list[str], data: bytes | None = None, env: dict[str, str] | None = None) -> bytes:
    result = subprocess.run(args, input=data, capture_output=True, env=env)
    if result.returncode:
        error_log = LOG / 'publication-command-error.txt'
        error_log.write_bytes(result.stderr[-6000:])
        raise PublicationGateError(f'Command failed: {args[0]} {args[1]} ({result.returncode}); private diagnostic: {error_log.name}')
    return result.stdout


def git(*args: str, data: bytes | None = None, env: dict[str, str] | None = None) -> str:
    return run(['git', '-C', str(COIN), *args], data, env).decode().strip()


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open('rb') as handle:
        while block := handle.read(8 * 1024 * 1024):
            value.update(block)
    return value.hexdigest()


def write_state(state: PublicationState) -> None:
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n')


def publish() -> None:
    manifest = json.loads((OUTPUT / 'manifest.json').read_text())
    proof = json.loads((LOG / 'independent-snapshot-verification.json').read_text())
    archive_info = manifest['archive']
    if proof['verdict'] != 'PASS' or proof['archive_sha256'] != archive_info['sha256']:
        raise PublicationGateError('Independent snapshot verification is missing or failed')
    if not proof['checks'] or any(value is not True for value in proof['checks'].values()):
        raise PublicationGateError('An independent preservation check failed')
    archive = OUTPUT / archive_info['name']
    if archive.parent != OUTPUT or archive.name != archive_info['name']:
        raise PublicationGateError('Unsafe archive filename')
    if archive.stat().st_size != archive_info['size_bytes'] or digest(archive) != archive_info['sha256']:
        raise PublicationGateError('Archive changed after verification')
    release_parts = manifest.get('release_assets', [archive_info])
    if not release_parts or sum(part['size_bytes'] for part in release_parts) != archive_info['size_bytes']:
        raise PublicationGateError('Release parts do not cover the whole archive')
    part_paths: list[str] = []
    for part in release_parts:
        path = OUTPUT / part['name']
        if path.parent != OUTPUT or path.name != part['name'] or path.is_symlink():
            raise PublicationGateError('Unsafe Release part filename')
        if part['size_bytes'] >= 2_000_000_000 or path.stat().st_size != part['size_bytes'] or digest(path) != part['sha256']:
            raise PublicationGateError('Release part changed or exceeds the bounded size')
        part_paths.append(str(path))
    repo = json.loads(run(['gh', 'api', 'repos/' + REPO]))
    if not repo['private']:
        raise PublicationGateError('Destination repository is not private')
    contract = json.loads((LOG / 'contract.json').read_text())
    if git('rev-parse', 'HEAD') != contract['local_head']:
        raise PublicationGateError('Local source HEAD changed')
    parent = git('ls-remote', 'origin', 'refs/heads/main').split()[0]
    if parent != contract['remote_main_before']:
        raise PublicationGateError('Remote main advanced; inspect and rebase metadata before pushing')
    if git('ls-remote', 'origin', 'refs/heads/' + BRANCH):
        raise PublicationGateError('Snapshot branch already exists; inspect publication state')
    index = LOG / 'metadata-git-index'
    if index.exists():
        raise PublicationGateError('Isolated Git index already exists')
    environment = dict(os.environ, GIT_INDEX_FILE=str(index))
    git('read-tree', parent, env=environment)
    blobs: dict[str, str] = {}
    for name in ('manifest.json', 'README_KO.md', 'restore.py', 'verification.json'):
        blob = git('hash-object', '-w', '--stdin', data=(OUTPUT / name).read_bytes())
        git('update-index', '--add', '--cacheinfo', f'100644,{blob},{FOLDER}/{name}', env=environment)
        blobs[name] = blob
    git('diff', '--cached', '--check', parent, env=environment)
    changes = git('diff', '--cached', '--name-status', '--no-renames', parent, env=environment).splitlines()
    expected = {'A\t' + FOLDER + '/' + name for name in blobs}
    if set(changes) != expected:
        raise PublicationGateError('Metadata commit would modify unrelated source')
    tree = git('write-tree', env=environment)
    message = b'archive: preserve local coin checkout before disk recovery\n\nKeep latest main source and all local refs; preserve additional local files in a verified private Release.\n'
    commit = git('commit-tree', tree, '-p', parent, data=message)
    git('update-ref', 'refs/heads/' + BRANCH, commit, '0' * 40)
    state: PublicationState = {'phase': 'prepared', 'commit': commit, 'tree': tree, 'parent': parent, 'branch': BRANCH,
             'blobs': blobs, 'manifest_sha256': digest(OUTPUT / 'manifest.json'), 'tag': TAG}
    write_state(state)
    git('push', '--atomic', 'origin', commit + ':refs/heads/main', commit + ':refs/heads/' + BRANCH)
    state['phase'] = 'git_pushed'
    write_state(state)
    print(json.dumps({'git_pushed_main': commit, 'tree': tree}), flush=True)
    run(['gh', 'release', 'create', TAG, *part_paths, str(OUTPUT / 'manifest.json'),
         '--repo', REPO, '--target', commit, '--title', 'Coin local folder backup 2026-10-10',
         '--notes-file', str(LOG / 'release-notes.md'), '--prerelease', '--latest=false'])
    state['phase'] = 'release_uploaded'
    write_state(state)
    print(json.dumps({'release_uploaded': 'https://github.com/' + REPO + '/releases/tag/' + TAG}), flush=True)


def verify_remote() -> None:
    state: PublicationState = json.loads(STATE.read_text())
    manifest_path = OUTPUT / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    repo = json.loads(run(['gh', 'api', 'repos/' + REPO]))
    remote = {}
    for line in git('ls-remote', 'origin', 'refs/heads/main', 'refs/heads/' + BRANCH).splitlines():
        sha, ref = line.split()
        remote[ref] = sha
    commit_data = json.loads(run(['gh', 'api', f'repos/{REPO}/git/commits/{state["commit"]}']))
    blob_data = json.loads(run(['gh', 'api', f'repos/{REPO}/git/blobs/{state["blobs"]["manifest.json"]}']))
    raw_manifest = base64.b64decode(blob_data['content'])
    release = json.loads(run(['gh', 'api', f'repos/{REPO}/releases/tags/{TAG}']))
    assets = {asset['name']: asset for asset in release['assets']}
    archive = manifest['archive']
    release_parts = manifest.get('release_assets', [archive])
    checks = {'private': repo['private'], 'remote_main_matches': remote.get('refs/heads/main') == state['commit'],
              'remote_branch_matches': remote.get('refs/heads/' + BRANCH) == state['commit'],
              'commit_tree_matches': commit_data['tree']['sha'] == state['tree'],
              'commit_parent_preserves_latest_main': commit_data['parents'][0]['sha'] == state['parent'],
              'git_manifest_exact': raw_manifest == manifest_path.read_bytes(),
              'release_published': not release['draft'],
              'archive_size_matches': all(assets[part['name']]['size'] == part['size_bytes'] for part in release_parts)}
    if not all(checks.values()):
        raise PublicationGateError('Remote Git/Release metadata mismatch')
    value = hashlib.sha256()
    size = 0
    all_parts_match = True
    for part in release_parts:
        part_value = hashlib.sha256()
        part_size = 0
        with subprocess.Popen(['gh', 'release', 'download', TAG, '--repo', REPO, '--pattern', part['name'], '--output', '-'],
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
            if process.stdout is None:
                raise PublicationGateError('Archive download pipe unavailable')
            while block := process.stdout.read(8 * 1024 * 1024):
                value.update(block)
                part_value.update(block)
                size += len(block)
                part_size += len(block)
            code = process.wait()
        match_part = code == 0 and part_size == part['size_bytes'] and part_value.hexdigest() == part['sha256']
        all_parts_match = all_parts_match and match_part
        print(json.dumps({'remote_part_readback': part['name'], 'bytes': part_size, 'matches': match_part}), flush=True)
    checks['all_release_part_hashes'] = all_parts_match
    checks['full_download_hash_and_size'] = all_parts_match and size == archive['size_bytes'] and value.hexdigest() == archive['sha256']
    release_manifest = run(['gh', 'release', 'download', TAG, '--repo', REPO, '--pattern', 'manifest.json', '--output', '-'])
    checks['release_manifest_exact'] = release_manifest == manifest_path.read_bytes()
    tag_sha = git('ls-remote', 'origin', 'refs/tags/' + TAG).split()[0]
    checks['release_tag_matches'] = tag_sha == state['commit']
    references = json.loads((LOG / 'local-refs-remote-verification.json').read_text())['refs']
    refs_now = {}
    for line in git('ls-remote', 'origin', *[row['remote_ref'] for row in references]).splitlines():
        sha, ref = line.split()
        refs_now[ref] = sha
    checks['all_original_local_refs_still_remote'] = all(refs_now.get(row['remote_ref']) == row['sha'] for row in references)
    if not all(checks.values()):
        raise PublicationGateError('Full remote readback did not match local preservation bytes')
    proof = {'checked_at_unix': time.time(), 'checks': checks, 'all_checks_pass': True, 'private': repo['private'],
             'pushed_commit': state['commit'], 'remote_main': remote['refs/heads/main'], 'tree': state['tree'],
             'parent': state['parent'], 'manifest_sha256': hashlib.sha256(raw_manifest).hexdigest(),
             'download_sha256': value.hexdigest(), 'download_size_bytes': size, 'release_url': release['html_url'],
             'release_tag_target': tag_sha, 'release_assets': [{'name': a['name'], 'size_bytes': a['size'], 'digest': a.get('digest')} for a in assets.values()]}
    (LOG / 'remote-verification.json').write_text(json.dumps(proof, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'remote_verification': 'PASS', 'commit': state['commit'], 'download_bytes': size}), flush=True)


if __name__ == '__main__':
    import sys
    match sys.argv[1:]:
        case ['publish']:
            publish()
        case ['verify']:
            verify_remote()
        case _:
            raise PublicationGateError('Expected publish or verify phase')
