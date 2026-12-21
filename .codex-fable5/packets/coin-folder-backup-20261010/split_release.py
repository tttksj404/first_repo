from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Final, TypedDict

OUTPUT: Final = Path('/Users/tttksj/Library/Logs/CodexCleanup/coin-folder-backup-20261010/snapshot')
LIMIT: Final = 1_000_000_000
CHUNK: Final = 8 * 1024 * 1024


class ArchiveRecord(TypedDict):
    name: str
    size_bytes: int
    sha256: str


class SplitManifest(TypedDict):
    archive: ArchiveRecord
    release_assets: list[ArchiveRecord]


def split() -> None:
    manifest_path = OUTPUT / 'manifest.json'
    manifest: SplitManifest = json.loads(manifest_path.read_text())
    archive = manifest['archive']
    source = OUTPUT / archive['name']
    if source.parent != OUTPUT or source.name != archive['name'] or source.is_symlink():
        raise RuntimeError('Unsafe archive path')
    parts: list[ArchiveRecord] = []
    complete_digest = hashlib.sha256()
    total = 0
    with source.open('rb') as handle:
        while total < archive['size_bytes']:
            name = archive['name'] + f'.part-{len(parts):03d}'
            path = OUTPUT / name
            if path.exists():
                raise RuntimeError('Existing Release part requires inspection before retry')
            part_digest = hashlib.sha256()
            size = 0
            with path.open('xb') as part:
                while size < LIMIT and total < archive['size_bytes']:
                    block = handle.read(min(CHUNK, LIMIT - size))
                    if not block:
                        raise RuntimeError('Whole archive ended before manifest size')
                    part.write(block)
                    part_digest.update(block)
                    complete_digest.update(block)
                    size += len(block)
                    total += len(block)
                part.flush()
                os.fsync(part.fileno())
            parts.append({'name': name, 'size_bytes': size, 'sha256': part_digest.hexdigest()})
            print(json.dumps({'release_part_created': name, 'size_bytes': size}), flush=True)
        if handle.read(1):
            raise RuntimeError('Whole archive exceeds manifest size')
    if total != archive['size_bytes'] or complete_digest.hexdigest() != archive['sha256']:
        raise RuntimeError('Concatenated Release parts do not match verified whole archive')
    manifest['release_assets'] = parts
    manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2) + '\n')
    proof = {'all_checks_pass': True, 'checks': {'all_parts_bounded': all(0 < part['size_bytes'] <= LIMIT for part in parts), 'whole_hash_matches': complete_digest.hexdigest() == archive['sha256'], 'whole_size_matches': total == archive['size_bytes']}, 'part_count': len(parts), 'archive_sha256': complete_digest.hexdigest(), 'total_bytes': total, 'parts': parts}
    (OUTPUT / 'release-parts-verification.json').write_text(json.dumps(proof,indent=2) + '\n')
    print(json.dumps({'release_parts_verified': len(parts), 'bytes': total}), flush=True)


if __name__ == '__main__':
    split()
