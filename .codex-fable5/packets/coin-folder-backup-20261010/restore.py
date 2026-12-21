from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import stat
import tarfile
from pathlib import Path, PurePosixPath
from typing import Final, TypedDict

CHUNK: Final = 1024 * 1024


class RestoreError(RuntimeError):
    """Raised when an archive cannot be restored safely."""


class FileRecord(TypedDict):
    path: str
    size_bytes: int
    sha256: str


class SymlinkRecord(TypedDict):
    path: str
    target: str


class ArchiveInfo(TypedDict):
    sha256: str
    size_bytes: int


class Manifest(TypedDict):
    archive: ArchiveInfo
    files: list[FileRecord]
    symlinks: list[SymlinkRecord]


def check_member_name(name: str) -> None:
    pure = PurePosixPath(name)
    if name.startswith("/") or ".." in pure.parts or not pure.parts:
        raise RestoreError(f"unsafe archive member path: {name}")


def digest(path: Path) -> tuple[str, int]:
    value = hashlib.sha256()
    size = 0
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(CHUNK)
            if not chunk:
                break
            size += len(chunk)
            value.update(chunk)
    return value.hexdigest(), size


def destination_for(root: Path, name: str) -> Path:
    check_member_name(name)
    target = root / name
    resolved = target.resolve(strict=False)
    try:
        resolved.relative_to(root.resolve(strict=False))
    except ValueError as exc:
        raise RestoreError(f"restore path escapes destination: {name}") from exc
    return target


def ensure_empty_destination(root: Path) -> None:
    if root.exists() and any(root.iterdir()):
        raise RestoreError("destination must be empty")
    root.mkdir(parents=True, exist_ok=True)


def verify_archive(archive_path: Path, manifest: Manifest) -> None:
    archive = manifest["archive"]
    archive_sha, archive_size = digest(archive_path)
    if archive_sha != archive["sha256"] or archive_size != archive["size_bytes"]:
        raise RestoreError("archive digest mismatch")
    expected_files = {item["path"]: item for item in manifest["files"]}
    expected_symlinks = {item["path"]: item for item in manifest["symlinks"]}
    seen_files: set[str] = set()
    seen_symlinks: set[str] = set()
    with tarfile.open(archive_path, "r:gz") as package:
        for member in package:
            check_member_name(member.name)
            if member.isdir():
                continue
            if member.issym():
                expected = expected_symlinks.get(member.name)
                if expected is None or member.linkname != expected["target"]:
                    raise RestoreError(f"symlink mismatch: {member.name}")
                seen_symlinks.add(member.name)
                continue
            if not member.isreg():
                raise RestoreError(f"unsupported member type: {member.name}")
            expected = expected_files.get(member.name)
            if expected is None:
                raise RestoreError(f"unexpected archive member: {member.name}")
            extracted = package.extractfile(member)
            if extracted is None:
                raise RestoreError(f"unreadable member: {member.name}")
            value = hashlib.sha256()
            size = 0
            with extracted:
                while True:
                    chunk = extracted.read(CHUNK)
                    if not chunk:
                        break
                    size += len(chunk)
                    value.update(chunk)
            if value.hexdigest() != expected["sha256"] or size != expected["size_bytes"]:
                raise RestoreError(f"member digest mismatch: {member.name}")
            seen_files.add(member.name)
    missing = sorted((set(expected_files) - seen_files) | (set(expected_symlinks) - seen_symlinks))
    if missing:
        raise RestoreError(f"archive missing members: {missing[:10]}")


def restore(archive_path: Path, manifest_path: Path, destination: Path) -> None:
    manifest: Manifest = json.loads(manifest_path.read_text())
    ensure_empty_destination(destination)
    verify_archive(archive_path, manifest)
    with tarfile.open(archive_path, "r:gz") as package:
        for member in package:
            target = destination_for(destination, member.name)
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                os.chmod(target, stat.S_IMODE(member.mode))
                continue
            if member.issym():
                parent = target.parent
                parent.mkdir(parents=True, exist_ok=True)
                resolved = (parent / member.linkname).resolve(strict=False)
                try:
                    resolved.relative_to(destination.resolve(strict=False))
                except ValueError as exc:
                    raise RestoreError(f"symlink target escapes destination: {member.name}") from exc
                if target.exists() or target.is_symlink():
                    raise RestoreError(f"restore target already exists: {member.name}")
                os.symlink(member.linkname, target)
                continue
            if not member.isreg():
                raise RestoreError(f"unsupported member type: {member.name}")
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists() or target.is_symlink():
                raise RestoreError(f"restore target already exists: {member.name}")
            extracted = package.extractfile(member)
            if extracted is None:
                raise RestoreError(f"unreadable member: {member.name}")
            with extracted, target.open("xb") as output:
                shutil.copyfileobj(extracted, output, length=CHUNK)
            os.chmod(target, stat.S_IMODE(member.mode))
    verify_restored_files(destination, manifest)


def verify_restored_files(destination: Path, manifest: Manifest) -> None:
    for record in manifest["files"]:
        path = destination / record["path"]
        value, size = digest(path)
        if value != record["sha256"] or size != record["size_bytes"]:
            raise RestoreError(f"restored file digest mismatch: {record['path']}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--destination", required=True, type=Path)
    args = parser.parse_args()
    restore(args.archive, args.manifest, args.destination)
    print(json.dumps({"restored": True, "destination": str(args.destination)}, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
