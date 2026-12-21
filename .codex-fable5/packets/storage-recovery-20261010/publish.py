from __future__ import annotations

import base64
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path

COIN = Path('/Users/tttksj/Documents/ChatGPT/coin')
LOG = Path('/Users/tttksj/Library/Logs/CodexCleanup/storage-recovery-20261010-7b18701b')
OUTPUT = LOG / 'runtime-archive'
REPO = 'tttksj404/coin'
BRANCH = 'codex/storage-recovery-20261010'
TAG = 'quant-runtime-storage-20261010'
FOLDER = 'handoff/storage-recovery-20261010'


def run(args: list[str], data: bytes | None = None, env: dict | None = None) -> bytes:
    result = subprocess.run(args, input=data, capture_output=True, env=env)
    if result.returncode:
        raise RuntimeError(f'Command failed ({result.returncode}): {args[0]} {args[1]}')
    return result.stdout


def api(endpoint: str) -> dict:
    return json.loads(run(['gh', 'api', endpoint]))


def git(*args: str, data: bytes | None = None, env: dict | None = None) -> str:
    return run(['git', '-C', str(COIN), *args], data, env).decode().strip()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        while chunk := handle.read(8 * 1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def publish() -> None:
    manifest = json.loads((OUTPUT / 'manifest.json').read_text())
    members = json.loads((LOG / 'archive-members-verification.json').read_text())
    if not members['passed_core_member_integrity'] or not all(members['checks'].values()) or members['archive_sha256_actual'] != manifest['archive']['sha256']:
        raise RuntimeError('Independent archive review did not pass')
    if not manifest['secret_scan']['supplemental_jwt_slack_gitlab_google_npm_prefixes_scanned']:
        raise RuntimeError('Extended credential scan did not pass')
    if not api('repos/' + REPO)['private']:
        raise RuntimeError('Destination is not private')
    if git('ls-remote', '--heads', 'origin', 'refs/heads/' + BRANCH):
        raise RuntimeError('Archive branch already exists; inspect existing result')
    verification = {
        'schema': 'quant-runtime-archive-pre-upload-verification-v1',
        'checked_at_unix': time.time(),
        'archive_member_integrity': members,
        'restoration_probes': json.loads((LOG / 'restore-probes-verification.json').read_text()),
        'deletion_gate_probes': json.loads((LOG / 'gate-probes-verification.json').read_text()),
        'source_preservation': json.loads((LOG / 'pre-upload-preservation-verification.json').read_text()),
        'external_fable5_audit': 'pending; no actual Fable5 provider configured',
    }
    (OUTPUT / 'verification.json').write_text(json.dumps(verification, ensure_ascii=False, indent=2))
    index = LOG / 'archive-git-index'
    if index.exists():
        raise RuntimeError('Isolated archive index already exists')
    environment = dict(os.environ, GIT_INDEX_FILE=str(index))
    parent = git('rev-parse', 'origin/main')
    git('read-tree', parent, env=environment)
    blobs = {}
    for name in ('manifest.json', 'README_KO.md', 'restore.py', 'verification.json'):
        blob = git('hash-object', '-w', '--stdin', data=(OUTPUT / name).read_bytes())
        blobs[name] = blob
        git('update-index', '--add', '--cacheinfo', f'100644,{blob},{FOLDER}/{name}', env=environment)
    tree = git('write-tree', env=environment)
    message = b'archive: preserve inactive quant runtime for local storage recovery\n\nStore restoration manifest and verified release archive pointers without changing the current working tree.\n'
    commit = git('commit-tree', tree, '-p', parent, data=message)
    git('update-ref', 'refs/heads/' + BRANCH, commit, '0' * 40)
    record = {'branch': BRANCH, 'commit': commit, 'tree': tree, 'parent': parent, 'blobs': blobs, 'phase': 'prepared'}
    state = LOG / 'publish-state.json'
    state.write_text(json.dumps(record, indent=2))
    git('push', 'origin', commit + ':refs/heads/' + BRANCH)
    record['phase'] = 'git_pushed'
    state.write_text(json.dumps(record, indent=2))
    print(json.dumps({'git_pushed': commit, 'tree': tree}), flush=True)
    archive = OUTPUT / manifest['archive']['name']
    if sha256(archive) != manifest['archive']['sha256']:
        raise RuntimeError('Archive changed before upload')
    run(['gh', 'release', 'create', TAG, str(archive), str(OUTPUT / 'manifest.json'), '--repo', REPO, '--target', commit, '--title', 'Quant runtime storage archive 2026-10-10', '--notes-file', str(LOG / 'release-notes.md'), '--prerelease', '--latest=false'])
    record['phase'] = 'release_uploaded'
    state.write_text(json.dumps(record, indent=2))
    print(json.dumps({'release_uploaded': 'https://github.com/' + REPO + '/releases/tag/' + TAG}), flush=True)


def verify_remote() -> None:
    state = json.loads((LOG / 'publish-state.json').read_text())
    manifest_path = OUTPUT / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    private = api('repos/' + REPO)['private']
    remote = git('ls-remote', '--heads', 'origin', 'refs/heads/' + BRANCH).split()[0]
    commit_data = api(f'repos/{REPO}/git/commits/{state["commit"]}')
    remote_manifest = api(f'repos/{REPO}/git/blobs/{state["blobs"]["manifest.json"]}')
    data = base64.b64decode(remote_manifest['content'])
    release = api(f'repos/{REPO}/releases/tags/{TAG}')
    assets = {asset['name']: asset for asset in release['assets']}
    archive = manifest['archive']
    if not private or remote != state['commit'] or commit_data['tree']['sha'] != state['tree'] or data != manifest_path.read_bytes() or release['draft'] or assets[archive['name']]['size'] != archive['size_bytes']:
        raise RuntimeError('Remote metadata readback mismatch')
    # Re-download the full asset independently, streaming to a hash without a local duplicate.
    process = subprocess.Popen(['gh', 'release', 'download', TAG, '--repo', REPO, '--pattern', archive['name'], '--output', '-'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    digest = hashlib.sha256()
    size = 0
    while chunk := process.stdout.read(8 * 1024 * 1024):
        digest.update(chunk)
        size += len(chunk)
    _, error = process.communicate()
    if process.returncode or size != archive['size_bytes'] or digest.hexdigest() != archive['sha256']:
        raise RuntimeError('Full remote download did not match local archive')
    release_manifest = run(['gh', 'release', 'download', TAG, '--repo', REPO, '--pattern', 'manifest.json', '--output', '-'])
    if release_manifest != manifest_path.read_bytes():
        raise RuntimeError('Release manifest differs')
    tag_ref = git('ls-remote', 'origin', 'refs/tags/' + TAG).split()[0]
    if tag_ref != state['commit']:
        raise RuntimeError('Release tag target differs')
    members = json.loads((LOG / 'archive-members-verification.json').read_text())
    proof = {
        'checked_at_unix': time.time(), 'private': private,
        'pushed_commit': state['commit'], 'remote_commit': remote,
        'pushed_tree': state['tree'], 'remote_tree': commit_data['tree']['sha'],
        'manifest_sha256': hashlib.sha256(data).hexdigest(),
        'download_sha256': digest.hexdigest(), 'download_size_bytes': size,
        'archive_members_verified': members['passed_core_member_integrity'] and all(members['checks'].values()),
        'release_id': release['id'], 'release_url': release['html_url'], 'release_tag_target': tag_ref,
        'assets': [{'name': asset['name'], 'size_bytes': asset['size'], 'digest': asset.get('digest')} for asset in assets.values()],
        'download_method': 'gh release download streamed to SHA256; all bytes read',
    }
    (LOG / 'remote-verification.json').write_text(json.dumps(proof, indent=2))
    print(json.dumps({'remote_verification': 'PASS', 'commit': remote, 'sha256': digest.hexdigest(), 'download_bytes': size}), flush=True)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('phase', choices=('publish', 'verify'))
    publish() if parser.parse_args().phase == 'publish' else verify_remote()
