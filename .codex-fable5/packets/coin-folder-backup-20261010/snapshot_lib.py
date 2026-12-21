from __future__ import annotations

import gzip
import hashlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import tarfile
import time
import zipfile
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import BinaryIO, Final, NotRequired, TypedDict

SOURCE_ROOT: Final = Path("/Users/tttksj/Documents/ChatGPT/coin")
OUTPUT_DIR: Final = Path("/Users/tttksj/Library/Logs/CodexCleanup/coin-folder-backup-20261010/snapshot")
VAULT_ROOT: Final = Path("/Users/tttksj/Library/Application Support/CodexRecoveryVault/coin-folder-backup-20261010")
TAG: Final = "coin-folder-backup-20261010"
REPO: Final = "tttksj404/coin"
CHUNK: Final = 1024 * 1024
MAX_NESTED_BYTES: Final = 8 * 1024 * 1024 * 1024
REGENERABLE_DIRS: Final = frozenset({".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache"})
ARCHIVE_SUFFIXES: Final = (".tar", ".tar.gz", ".tgz", ".zip", ".gz")
UNSUPPORTED_ARCHIVE_RE: Final = re.compile(r"\.part-[A-Za-z0-9]+$")
CREDENTIAL_NAME_RE: Final = re.compile(
    r"(^|[._-])(env|secret|secrets|credential|credentials|token|api[-_]?key|access[-_]?key|private[-_]?key|auth)([._-]|$)",
    re.IGNORECASE,
)
LITERAL_RE: Final = re.compile(
    rb"(?i)(?:api[_-]?(?:key|secret)|secret[_-]?key|access[_-]?token|auth(?:entication)?[_-]?token|password|passphrase|authorization)[\x22\x27]?\s*[:=]\s*[\x22\x27]?(?:bearer\s+|basic\s+)?[a-z0-9_./+=:@-]{12,}"
)
PREFIX_RE: Final = re.compile(
    rb"(?:AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}|xox[baprs]-[A-Za-z0-9-]{12,}|glpat-[A-Za-z0-9_-]{16,}|AIza[0-9A-Za-z_-]{30,}|npm_[A-Za-z0-9]{20,})"
)
MARKERS: Final = tuple(
    marker.lower()
    for marker in (
        b"api_key",
        b"apikey",
        b"api-secret",
        b"secret",
        b"access_token",
        b"authorization",
        b"password",
        b"passphrase",
        b"AKIA",
        b"ghp_",
        b"github_pat_",
        b"sk-",
        b"private key",
        b"eyJ",
        b"xox",
        b"glpat-",
        b"AIza",
        b"npm_",
    )
)


@dataclass(frozen=True, slots=True)
class Fingerprint:
    device: int
    inode: int
    size: int
    mtime_ns: int
    mode: int


@dataclass(frozen=True, slots=True)
class ScanResult:
    sha256: str
    size: int
    suspicious: bool
    reason: str | None


class SnapshotError(RuntimeError):
    """Raised when a source or archive safety gate fails."""


type JsonValue = str | int | float | bool | None | list[JsonValue] | dict[str, JsonValue]


class FileRecord(TypedDict):
    path: str
    size_bytes: int
    sha256: str
    mtime_ns: int
    inode: int
    mode: int
    tracked: bool
    secret_exclusion_reason: NotRequired[str | None]


class DirectoryRecord(TypedDict):
    path: str
    mode: int
    mtime_ns: int


class SymlinkRecord(TypedDict):
    path: str
    target: str
    mode: NotRequired[int]
    excluded_from_archive: NotRequired[bool]
    reason: NotRequired[str]


class PrivateFileRecord(TypedDict):
    path: str
    reason: str
    size_bytes: int
    sha256: str
    vault_relpath: str
    vault_preserved: bool


class RegenerableRecord(TypedDict):
    path: str
    reason: str


class SplitProofRecord(TypedDict, total=False):
    prefix: str
    parts: list[str]
    safe_to_upload_parts: bool
    reason: str
    member_count: int
    payload_bytes_scanned: int


class SummaryRecord(TypedDict):
    safe_file_count: int
    safe_file_bytes: int
    directory_count: int
    safe_symlink_count: int
    private_exclusion_count: int
    regenerable_excluded_directory_count: int
    private_vault_root: str


class ArchiveInfo(TypedDict, total=False):
    name: str
    path: str
    sha256: str
    size_bytes: int
    may_exceed_github_single_asset_2gb: bool


class Manifest(TypedDict, total=False):
    schema: str
    created_at_unix: float
    source_root: str
    repo: str
    snapshot_tag: str
    original_local_branch: str
    original_local_head: str
    restore_model: str
    files: list[FileRecord]
    directories: list[DirectoryRecord]
    symlinks: list[SymlinkRecord]
    private_exclusions: list[PrivateFileRecord | SymlinkRecord]
    regenerable_excluded_directories: list[RegenerableRecord]
    split_archive_scan_proofs: list[SplitProofRecord]
    summary: SummaryRecord
    archive: ArchiveInfo


class ArchiveVerification(TypedDict):
    archive_path: str
    archive_sha256: str
    archive_size_bytes: int
    regular_files_verified: int
    directories_seen: int
    symlinks_verified: int
    outer_member_hashes_verified: bool


def safe_relative(path: Path, root: Path | None = None) -> str:
    base = SOURCE_ROOT if root is None else root
    relative = path.relative_to(base).as_posix()
    check_member_name(relative)
    return relative


def check_member_name(name: str) -> None:
    pure = PurePosixPath(name)
    if name.startswith("/") or ".." in pure.parts or not pure.parts:
        raise SnapshotError(f"unsafe archive member path: {name}")


def fingerprint(path: Path) -> Fingerprint:
    item = path.lstat()
    return Fingerprint(
        device=item.st_dev,
        inode=item.st_ino,
        size=item.st_size,
        mtime_ns=item.st_mtime_ns,
        mode=stat.S_IMODE(item.st_mode),
    )


def scan_stream(stream: BinaryIO, max_bytes: int = MAX_NESTED_BYTES) -> ScanResult:
    digest = hashlib.sha256()
    size = 0
    carry = b""
    suspicious = False
    reason: str | None = None
    while True:
        chunk = stream.read(CHUNK)
        if not chunk:
            break
        size += len(chunk)
        if size > max_bytes:
            raise SnapshotError("nested payload exceeds bounded scan limit")
        digest.update(chunk)
        data = carry + chunk
        lower = data.lower()
        for marker in MARKERS:
            position = lower.find(marker)
            while position >= 0:
                window = data[max(0, position - 96) : position + 768]
                if PREFIX_RE.search(window) or LITERAL_RE.search(window):
                    suspicious = True
                    reason = "credential-shaped payload"
                    break
                position = lower.find(marker, position + len(marker))
            if suspicious:
                break
        carry = data[-4096:]
    return ScanResult(sha256=digest.hexdigest(), size=size, suspicious=suspicious, reason=reason)


def credential_name(relative: str) -> bool:
    name = Path(relative).name
    return bool(
        name.startswith(".env")
        or CREDENTIAL_NAME_RE.search(name)
        or name.lower().endswith((".pem", ".p12", ".pfx", ".key"))
    )


def scan_nested(path: Path, relative: str) -> str | None:
    if UNSUPPORTED_ARCHIVE_RE.search(relative):
        return "unsupported split archive"
    lowered = relative.lower()
    if lowered.endswith((".tar", ".tar.gz", ".tgz")):
        return scan_tar_payload(path)
    if lowered.endswith(".zip"):
        return scan_zip_payload(path)
    if lowered.endswith(".gz"):
        try:
            with gzip.open(path, "rb") as payload:
                result = scan_stream(payload)
        except (gzip.BadGzipFile, EOFError, OSError) as exc:
            return f"unsupported gzip payload: {exc.__class__.__name__}"
        return result.reason if result.suspicious else None
    return None


def scan_tar_payload(path: Path) -> str | None:
    try:
        with tarfile.open(path, "r:*") as package:
            for member in package:
                check_member_name(member.name)
                if credential_name(member.name):
                    return f"credential-named nested tar member: {member.name}"
                if member.name.lower().endswith(ARCHIVE_SUFFIXES) or UNSUPPORTED_ARCHIVE_RE.search(member.name):
                    return f"unscanned recursive archive member: {member.name}"
                if member.isdir() or member.issym() or member.islnk():
                    continue
                if not member.isreg():
                    return f"unsupported tar member type: {member.name}"
                extracted = package.extractfile(member)
                if extracted is None:
                    return f"unreadable tar member: {member.name}"
                with extracted:
                    result = scan_stream(extracted)
                if result.suspicious:
                    return f"credential-shaped nested tar payload: {member.name}"
    except (tarfile.TarError, OSError, EOFError) as exc:
        return f"unsupported tar payload: {exc.__class__.__name__}"
    return None


def scan_zip_payload(path: Path) -> str | None:
    try:
        with zipfile.ZipFile(path) as package:
            for info in package.infolist():
                check_member_name(info.filename)
                if credential_name(info.filename):
                    return f"credential-named nested zip member: {info.filename}"
                if info.filename.lower().endswith(ARCHIVE_SUFFIXES) or UNSUPPORTED_ARCHIVE_RE.search(info.filename):
                    return f"unscanned recursive archive member: {info.filename}"
                mode = (info.external_attr >> 16) & 0o170000
                if info.is_dir() or mode == stat.S_IFLNK:
                    continue
                if mode not in (0, stat.S_IFREG):
                    return f"unsupported zip member type: {info.filename}"
                with package.open(info) as payload:
                    result = scan_stream(payload)
                if result.suspicious:
                    return f"credential-shaped nested zip payload: {info.filename}"
    except (zipfile.BadZipFile, OSError, EOFError) as exc:
        return f"unsupported zip payload: {exc.__class__.__name__}"
    return None


def tracked_paths(root: Path = SOURCE_ROOT) -> set[str]:
    output = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"],
        check=True,
        capture_output=True,
    ).stdout
    return {os.fsdecode(item) for item in output.split(b"\0") if item}


def stable_file_record(path: Path, relative: str, tracked: bool) -> FileRecord:
    before = fingerprint(path)
    if not stat.S_ISREG(path.lstat().st_mode):
        raise SnapshotError(f"non-regular file passed to stable_file_record: {relative}")
    with path.open("rb") as handle:
        result = scan_stream(handle)
    after = fingerprint(path)
    if before != after or result.size != before.size:
        raise SnapshotError(f"source changed during scan: {relative}")
    nested_reason = scan_nested(path, relative) if relative.lower().endswith(ARCHIVE_SUFFIXES) or UNSUPPORTED_ARCHIVE_RE.search(relative) else None
    reason = "credential-named path" if credential_name(relative) else result.reason or nested_reason
    return {
        "path": relative,
        "size_bytes": result.size,
        "sha256": result.sha256,
        "mtime_ns": before.mtime_ns,
        "inode": before.inode,
        "mode": before.mode,
        "tracked": tracked,
        "secret_exclusion_reason": reason,
    }


def copy_private(path: Path, relative: str, reason: str, record: FileRecord, vault_root: Path | None = None) -> PrivateFileRecord:
    base = VAULT_ROOT if vault_root is None else vault_root
    check_member_name(relative)
    destination = base / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, destination, follow_symlinks=False)
    os.chmod(base, 0o700)
    with destination.open("rb") as handle:
        proof = scan_stream(handle)
    if proof.sha256 != record["sha256"] or proof.size != record["size_bytes"]:
        raise SnapshotError(f"private vault proof mismatch: {relative}")
    return {
        "path": relative,
        "reason": reason,
        "size_bytes": proof.size,
        "sha256": proof.sha256,
        "vault_relpath": relative,
        "vault_preserved": True,
    }


def iter_source(root: Path = SOURCE_ROOT) -> Iterable[tuple[Path, list[str], list[str]]]:
    for parent, dirs, names in os.walk(root, topdown=True, followlinks=False):
        dirs[:] = sorted(dirs)
        names.sort()
        yield Path(parent), dirs, names


def add_file_to_tar(package: tarfile.TarFile, source: Path, record: FileRecord) -> None:
    current = fingerprint(source)
    expected = Fingerprint(
        device=current.device,
        inode=int(record["inode"]),
        size=int(record["size_bytes"]),
        mtime_ns=int(record["mtime_ns"]),
        mode=int(record["mode"]),
    )
    if current.inode != expected.inode or current.size != expected.size or current.mtime_ns != expected.mtime_ns:
        raise SnapshotError(f"source changed before packing: {record['path']}")
    package.add(source, arcname=str(record["path"]), recursive=False)


def verify_archive(archive_path: Path, manifest: Manifest) -> ArchiveVerification:
    files = {item["path"]: item for item in manifest["files"]}
    dirs = {item["path"] for item in manifest["directories"]}
    symlinks = {item["path"]: item for item in manifest["symlinks"]}
    seen_files: set[str] = set()
    seen_dirs: set[str] = set()
    seen_symlinks: set[str] = set()
    with tarfile.open(archive_path, "r:gz") as package:
        for member in package:
            check_member_name(member.name)
            if member.isdir():
                if member.name in dirs:
                    seen_dirs.add(member.name)
                continue
            if member.issym():
                expected = symlinks.get(member.name)
                if expected is None or member.linkname != expected["target"]:
                    raise SnapshotError(f"symlink mismatch in archive: {member.name}")
                seen_symlinks.add(member.name)
                continue
            if not member.isreg():
                raise SnapshotError(f"unsupported outer archive member: {member.name}")
            record = files.get(member.name)
            if record is None:
                raise SnapshotError(f"unexpected archive member: {member.name}")
            extracted = package.extractfile(member)
            if extracted is None:
                raise SnapshotError(f"unreadable archive member: {member.name}")
            with extracted:
                result = scan_stream(extracted)
            if result.sha256 != record["sha256"] or result.size != record["size_bytes"]:
                raise SnapshotError(f"archive member proof mismatch: {member.name}")
            seen_files.add(member.name)
    missing = sorted((set(files) - seen_files) | (set(symlinks) - seen_symlinks))
    if missing:
        raise SnapshotError(f"archive missing members: {missing[:10]}")
    with archive_path.open("rb") as archive_handle:
        archive_result = scan_stream(archive_handle)
    return {
        "archive_path": str(archive_path),
        "archive_sha256": archive_result.sha256,
        "archive_size_bytes": archive_result.size,
        "regular_files_verified": len(seen_files),
        "directories_seen": len(seen_dirs),
        "symlinks_verified": len(seen_symlinks),
        "outer_member_hashes_verified": True,
    }


def write_json(path: Path, data: Manifest | ArchiveVerification | JsonValue) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
