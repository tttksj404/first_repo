from __future__ import annotations

import gzip
import json
import os
import shutil
import sqlite3
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import build_snapshot
import snapshot_lib
from restore import RestoreError, restore
from snapshot_lib import Manifest, SnapshotError


class SnapshotFixtures(unittest.TestCase):
    def setUp(self) -> None:
        self.work = Path(tempfile.mkdtemp(prefix="coin-snapshot-test-"))
        self.source = self.work / "source"
        self.output = self.work / "out"
        self.vault = self.work / "vault"
        self.source.mkdir()
        self.output.mkdir()
        self.vault.mkdir()
        (self.source / "dir").mkdir()

    def tearDown(self) -> None:
        shutil.rmtree(self.work)

    def _build(self) -> Manifest:
        def copy_private_to_fixture_vault(
            path: Path,
            relative: str,
            reason: str,
            record: snapshot_lib.FileRecord,
        ) -> snapshot_lib.PrivateFileRecord:
            return snapshot_lib.copy_private(path, relative, reason, record, vault_root=self.vault)

        with (
            mock.patch.object(snapshot_lib, "SOURCE_ROOT", self.source),
            mock.patch.object(snapshot_lib, "OUTPUT_DIR", self.output),
            mock.patch.object(snapshot_lib, "VAULT_ROOT", self.vault),
            mock.patch.object(build_snapshot, "SOURCE_ROOT", self.source),
            mock.patch.object(build_snapshot, "OUTPUT_DIR", self.output),
            mock.patch.object(build_snapshot, "VAULT_ROOT", self.vault),
            mock.patch.object(build_snapshot, "copy_private", side_effect=copy_private_to_fixture_vault),
            mock.patch("snapshot_lib.tracked_paths", return_value=set()),
            mock.patch("build_snapshot.tracked_paths", return_value=set()),
        ):
            manifest = build_snapshot.build_manifest()
            archive_path = build_snapshot.write_archive(manifest)
            proof = snapshot_lib.verify_archive(archive_path, manifest)
            manifest["archive"] = {"name": archive_path.name, "path": str(archive_path), "sha256": proof["archive_sha256"], "size_bytes": proof["archive_size_bytes"]}
            (self.output / "manifest.json").write_text(json.dumps(manifest))
            return manifest

    def test_roundtrip_preserves_normal_and_sqlite_bytes(self) -> None:
        (self.source / "dir" / "note.txt").write_bytes(b"hello\n")
        database = self.source / "dir" / "state.sqlite3"
        connection = sqlite3.connect(database)
        connection.execute("create table t(v text)")
        connection.execute("insert into t values ('ok')")
        connection.commit()
        connection.close()
        manifest = self._build()
        destination = self.work / "restore"
        restore(Path(manifest["archive"]["path"]), self.output / "manifest.json", destination)
        self.assertEqual((destination / "dir" / "note.txt").read_bytes(), b"hello\n")
        self.assertEqual(sqlite3.connect(destination / "dir" / "state.sqlite3").execute("select v from t").fetchone()[0], "ok")

    def test_secret_direct_gzip_tar_and_zip_are_vaulted(self) -> None:
        (self.source / "plain.env").write_text("API_KEY=sk-proj_" + "A" * 30)
        with gzip.open(self.source / "payload.json.gz", "wb") as handle:
            handle.write(b'{"authorization":"Bearer github_pat_' + b"B" * 30 + b'"}')
        with tarfile.open(self.source / "nested.tar", "w") as package:
            payload = self.work / "secret.txt"
            payload.write_text("token=glpat-" + "C" * 20)
            package.add(payload, arcname="secret.txt")
        with zipfile.ZipFile(self.source / "nested.zip", "w") as package:
            package.writestr("data.txt", "password=npm_" + "D" * 24)
        manifest = self._build()
        excluded = {item["path"] for item in manifest["private_exclusions"]}
        self.assertIn("plain.env", excluded)
        self.assertIn("payload.json.gz", excluded)
        self.assertIn("nested.tar", excluded)
        self.assertIn("nested.zip", excluded)
        self.assertTrue((self.vault / "plain.env").exists())

    def test_source_change_rejection(self) -> None:
        path = self.source / "dir" / "data.txt"
        path.write_text("before")
        original = snapshot_lib.fingerprint(path)
        with mock.patch("snapshot_lib.fingerprint", side_effect=[original, snapshot_lib.Fingerprint(original.device, original.inode, original.size + 1, original.mtime_ns + 1, original.mode)]):
            with self.assertRaises(SnapshotError):
                snapshot_lib.stable_file_record(path, "dir/data.txt", False)

    def test_split_tar_xz_parts_are_included_after_group_scan(self) -> None:
        payload = self.work / "payload.tar.xz"
        content = self.work / "content.txt"
        content.write_text("research bytes")
        with tarfile.open(payload, "w:xz") as package:
            package.add(content, arcname="safe/content.txt")
        data = payload.read_bytes()
        first = self.source / "dir" / "sample.tar.xz.part-aa"
        second = self.source / "dir" / "sample.tar.xz.part-ab"
        first.write_bytes(data[: len(data) // 2])
        second.write_bytes(data[len(data) // 2 :])
        manifest = self._build()
        files = {item["path"] for item in manifest["files"]}
        self.assertIn("dir/sample.tar.xz.part-aa", files)
        self.assertIn("dir/sample.tar.xz.part-ab", files)
        self.assertTrue(manifest["split_archive_scan_proofs"][0]["safe_to_upload_parts"])

    def test_restore_rejects_traversal_member(self) -> None:
        archive = self.work / "bad.tar.gz"
        with tarfile.open(archive, "w:gz") as package:
            info = tarfile.TarInfo("../escape.txt")
            data = b"x"
            info.size = len(data)
            package.addfile(info, fileobj=__import__("io").BytesIO(data))
        with archive.open("rb") as handle:
            archive_sha = snapshot_lib.scan_stream(handle).sha256
        manifest = {"archive": {"sha256": archive_sha, "size_bytes": archive.stat().st_size}, "files": [], "symlinks": []}
        manifest_path = self.work / "bad.json"
        manifest_path.write_text(json.dumps(manifest))
        with self.assertRaises(RestoreError):
            restore(archive, manifest_path, self.work / "dest")

    def test_restore_refuses_nonempty_destination(self) -> None:
        (self.source / "dir" / "note.txt").write_text("hello")
        manifest = self._build()
        destination = self.work / "restore"
        destination.mkdir()
        (destination / "existing").write_text("x")
        with self.assertRaises(RestoreError):
            restore(Path(manifest["archive"]["path"]), self.output / "manifest.json", destination)


if __name__ == "__main__":
    unittest.main()
