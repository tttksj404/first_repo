from __future__ import annotations

import json
import os
import re
import stat
import tarfile
import time
from pathlib import Path

from snapshot_lib import (
    OUTPUT_DIR,
    REGENERABLE_DIRS,
    REPO,
    SOURCE_ROOT,
    TAG,
    VAULT_ROOT,
    DirectoryRecord,
    FileRecord,
    Manifest,
    PrivateFileRecord,
    RegenerableRecord,
    SnapshotError,
    SplitProofRecord,
    SymlinkRecord,
    add_file_to_tar,
    check_member_name,
    copy_private,
    iter_source,
    safe_relative,
    scan_stream,
    stable_file_record,
    tracked_paths,
    verify_archive,
    write_json,
)

SPLIT_RE = re.compile(r"^(?P<prefix>.+\.tar\.xz)\.part-(?P<suffix>[A-Za-z0-9]+)$")


def safe_symlink(root: Path, path: Path) -> tuple[bool, str]:
    target = os.readlink(path)
    if Path(target).is_absolute():
        return False, target
    resolved = (path.parent / target).resolve(strict=False)
    try:
        resolved.relative_to(root.resolve())
    except ValueError:
        return False, target
    return True, target


def split_archive_scan(root: Path) -> tuple[set[str], list[SplitProofRecord]]:
    groups: dict[str, list[tuple[str, Path]]] = {}
    for path in root.rglob("*.tar.xz.part-*"):
        if not path.is_file() or path.is_symlink():
            continue
        relative = safe_relative(path)
        match = SPLIT_RE.match(relative)
        if match is None:
            continue
        groups.setdefault(match.group("prefix"), []).append((match.group("suffix"), path))
    supported: set[str] = set()
    proofs: list[SplitProofRecord] = []
    scratch_dir = OUTPUT_DIR / "split-scan"
    scratch_dir.mkdir(parents=True, exist_ok=True)
    for prefix, parts in sorted(groups.items()):
        ordered = [path for _, path in sorted(parts, key=lambda item: item[0])]
        scratch = scratch_dir / (Path(prefix).name + ".scan")
        with scratch.open("wb") as output:
            for part in ordered:
                with part.open("rb") as source:
                    while True:
                        chunk = source.read(1024 * 1024)
                        if not chunk:
                            break
                        output.write(chunk)
        try:
            member_count = 0
            payload_bytes = 0
            with tarfile.open(scratch, "r:xz") as package:
                for member in package:
                    check_member_name(member.name)
                    if member.isdir() or member.issym() or member.islnk():
                        member_count += 1
                        continue
                    if build_snapshot_member_blocked(member.name):
                        raise SnapshotError(f"blocked split tar member: {member.name}")
                    if not member.isreg():
                        raise SnapshotError(f"unsupported split tar member type: {member.name}")
                    extracted = package.extractfile(member)
                    if extracted is None:
                        raise SnapshotError(f"unreadable split tar member: {member.name}")
                    with extracted:
                        result = scan_stream(extracted)
                    if result.suspicious:
                        raise SnapshotError(f"credential-shaped split tar payload: {member.name}")
                    payload_bytes += result.size
                    member_count += 1
        except (tarfile.TarError, EOFError, OSError, SnapshotError) as exc:
            proofs.append({"prefix": prefix, "parts": [safe_relative(part) for part in ordered], "safe_to_upload_parts": False, "reason": str(exc)})
            continue
        for part in ordered:
            supported.add(safe_relative(part))
        proofs.append(
            {
                "prefix": prefix,
                "parts": [safe_relative(part) for part in ordered],
                "safe_to_upload_parts": True,
                "member_count": member_count,
                "payload_bytes_scanned": payload_bytes,
            }
        )
    return supported, proofs


def build_snapshot_member_blocked(name: str) -> bool:
    lowered = name.lower()
    from snapshot_lib import ARCHIVE_SUFFIXES, UNSUPPORTED_ARCHIVE_RE, credential_name

    return credential_name(name) or lowered.endswith(ARCHIVE_SUFFIXES) or bool(UNSUPPORTED_ARCHIVE_RE.search(name))


def build_manifest() -> Manifest:
    tracked = tracked_paths(SOURCE_ROOT)
    supported_split_parts, split_proofs = split_archive_scan(SOURCE_ROOT)
    files: list[FileRecord] = []
    private: list[PrivateFileRecord] = []
    directories: list[DirectoryRecord] = []
    symlinks: list[SymlinkRecord] = []
    regenerable: list[RegenerableRecord] = []
    scanned_files = 0
    scanned_bytes = 0
    last_report = time.time()
    for parent, dirs, names in iter_source(SOURCE_ROOT):
        kept_dirs: list[str] = []
        for name in dirs:
            child = parent / name
            relative = safe_relative(child)
            if name in REGENERABLE_DIRS:
                regenerable.append({"path": relative, "reason": "regenerable dependency/cache/git metadata directory"})
                continue
            if child.is_symlink():
                ok, target = safe_symlink(SOURCE_ROOT, child)
                if ok:
                    symlinks.append({"path": relative, "target": target, "mode": stat.S_IMODE(child.lstat().st_mode)})
                else:
                    symlinks.append({"path": relative, "target": target, "excluded_from_archive": True, "reason": "external symlink"})
                continue
            kept_dirs.append(name)
            directories.append({"path": relative, "mode": stat.S_IMODE(child.lstat().st_mode), "mtime_ns": child.lstat().st_mtime_ns})
        dirs[:] = kept_dirs
        for name in names:
            path = parent / name
            relative = safe_relative(path)
            if path.is_symlink():
                ok, target = safe_symlink(SOURCE_ROOT, path)
                if ok:
                    symlinks.append({"path": relative, "target": target, "mode": stat.S_IMODE(path.lstat().st_mode)})
                else:
                    symlinks.append({"path": relative, "target": target, "excluded_from_archive": True, "reason": "external symlink"})
                continue
            if not stat.S_ISREG(path.lstat().st_mode):
                private.append({"path": relative, "reason": "non-regular filesystem node", "size_bytes": 0, "sha256": "", "vault_relpath": "", "vault_preserved": False})
                continue
            record = stable_file_record(path, relative, relative in tracked)
            reason = record.pop("secret_exclusion_reason", None)
            if reason == "unsupported split archive" and relative in supported_split_parts:
                reason = None
            if reason:
                private.append(copy_private(path, relative, str(reason), record))
                scanned_files += 1
                scanned_bytes += int(record["size_bytes"])
                if time.time() - last_report > 15:
                    print(json.dumps({"phase": "scan", "files_seen": scanned_files, "bytes_seen": scanned_bytes, "private": len(private), "safe": len(files)}, ensure_ascii=False), flush=True)
                    last_report = time.time()
                continue
            files.append(record)
            scanned_files += 1
            scanned_bytes += int(record["size_bytes"])
            if time.time() - last_report > 15:
                print(json.dumps({"phase": "scan", "files_seen": scanned_files, "bytes_seen": scanned_bytes, "private": len(private), "safe": len(files)}, ensure_ascii=False), flush=True)
                last_report = time.time()
    files.sort(key=lambda item: str(item["path"]))
    directories.sort(key=lambda item: str(item["path"]))
    symlinks.sort(key=lambda item: str(item["path"]))
    private.sort(key=lambda item: str(item["path"]))
    return {
        "schema": "coin-folder-backup-v1",
        "created_at_unix": time.time(),
        "source_root": str(SOURCE_ROOT),
        "repo": REPO,
        "snapshot_tag": TAG,
        "original_local_branch": "codex/profit-continuation-20260911",
        "original_local_head": "3f8a8010678fa2c3585b378741e9571d60e656e8",
        "restore_model": "Archive restores the older local snapshot into an empty destination. Clone latest main separately before deciding whether to overlay data.",
        "files": files,
        "directories": directories,
        "symlinks": [item for item in symlinks if not item.get("excluded_from_archive")],
        "private_exclusions": private + [item for item in symlinks if item.get("excluded_from_archive")],
        "regenerable_excluded_directories": regenerable,
        "split_archive_scan_proofs": split_proofs,
        "summary": {
            "safe_file_count": len(files),
            "safe_file_bytes": sum(int(item["size_bytes"]) for item in files),
            "directory_count": len(directories),
            "safe_symlink_count": len([item for item in symlinks if not item.get("excluded_from_archive")]),
            "private_exclusion_count": len(private) + len([item for item in symlinks if item.get("excluded_from_archive")]),
            "regenerable_excluded_directory_count": len(regenerable),
            "private_vault_root": str(VAULT_ROOT),
        },
    }


def write_archive(manifest: Manifest) -> Path:
    archive_path = OUTPUT_DIR / f"{TAG}.tar.gz"
    if archive_path.exists():
        archive_path.unlink()
    with tarfile.open(archive_path, "w:gz", compresslevel=1) as package:
        for directory in manifest["directories"]:
            name = directory["path"]
            check_member_name(name)
            info = tarfile.TarInfo(name)
            info.type = tarfile.DIRTYPE
            info.mode = int(directory["mode"])
            info.mtime = int(directory["mtime_ns"]) / 1_000_000_000
            package.addfile(info)
        for symlink in manifest["symlinks"]:
            name = symlink["path"]
            check_member_name(name)
            info = tarfile.TarInfo(name)
            info.type = tarfile.SYMTYPE
            info.linkname = symlink["target"]
            info.mode = int(symlink["mode"])
            package.addfile(info)
        for record in manifest["files"]:
            add_file_to_tar(package, SOURCE_ROOT / record["path"], record)
    return archive_path


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    VAULT_ROOT.mkdir(parents=True, exist_ok=True)
    os.chmod(VAULT_ROOT, 0o700)
    manifest = build_manifest()
    archive_path = write_archive(manifest)
    proof = verify_archive(archive_path, manifest)
    manifest["archive"] = {
        "name": archive_path.name,
        "path": str(archive_path),
        "sha256": proof["archive_sha256"],
        "size_bytes": proof["archive_size_bytes"],
        "may_exceed_github_single_asset_2gb": int(proof["archive_size_bytes"]) > 2_000_000_000,
    }
    write_json(OUTPUT_DIR / "manifest.json", manifest)
    write_json(OUTPUT_DIR / "snapshot-verification.json", proof)
    print(json.dumps({"manifest": str(OUTPUT_DIR / "manifest.json"), "archive": str(archive_path), "summary": manifest["summary"], "archive_size_bytes": proof["archive_size_bytes"]}, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SnapshotError as error:
        print(json.dumps({"ok": False, "error": str(error)}, ensure_ascii=False), flush=True)
        raise
