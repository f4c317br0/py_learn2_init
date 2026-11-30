"""Folder archive and protected key tests."""

import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from archive_engine import encrypt_folder, preflight_entries, read_manifest, verify_archive, decrypt_archive_entry
from crypto_engine import generate_key, wrap_key, unwrap_key


class FolderArchiveTests(unittest.TestCase):
    def test_encrypt_verify_and_decrypt_entry_with_unicode_paths(self):
        key = generate_key()
        with tempfile.TemporaryDirectory() as temp:
            archive_path = str(Path(temp) / "folder.zip")
            encrypt_folder([("папка/файл.txt", io.BytesIO(b"hello"), 5), ("空/empty", io.BytesIO(b""), 0)], archive_path, key)
            report = verify_archive(archive_path, key)
            self.assertTrue(report["valid"])
            self.assertEqual(report["success"], 2)
            with zipfile.ZipFile(archive_path) as archive:
                manifest = read_manifest(archive, key)
            output = io.BytesIO()
            path = decrypt_archive_entry(archive_path, key, manifest["entries"][0]["id"], output)
            self.assertEqual(path, "папка/файл.txt")
            self.assertEqual(output.getvalue(), b"hello")

    def test_rejects_unsafe_and_case_collision_paths(self):
        for name in ("../oops.txt", "/absolute", "C:/drive.txt", "a\\..\\b"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                preflight_entries([(name, 1)])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            preflight_entries([("A.txt", 1), ("a.TXT", 1)])

    def test_manifest_tampering_fails_authentication(self):
        key = generate_key()
        with tempfile.TemporaryDirectory() as temp:
            archive_path = str(Path(temp) / "folder.zip")
            encrypt_folder([("one.txt", io.BytesIO(b"data"), 4)], archive_path, key)
            tampered_path = str(Path(temp) / "tampered.zip")
            with zipfile.ZipFile(archive_path) as source, zipfile.ZipFile(tampered_path, "w", compression=zipfile.ZIP_STORED) as target:
                for item in source.infolist():
                    data = source.read(item.filename)
                    if item.filename == "manifest.json":
                        manifest = json.loads(data)
                        manifest["entries"][0]["path"] = "changed.txt"
                        data = json.dumps(manifest).encode()
                    target.writestr(item.filename, data)
            with self.assertRaisesRegex(ValueError, "Wrong key or folder manifest"):
                verify_archive(tampered_path, key)

    def test_password_protected_key_round_trip(self):
        key = generate_key()
        envelope = wrap_key(key, "correct horse battery")
        self.assertEqual(unwrap_key(envelope, "correct horse battery"), key)
        with self.assertRaisesRegex(ValueError, "Wrong password"):
            unwrap_key(envelope, "incorrect password")
        with self.assertRaisesRegex(ValueError, "at least 8"):
            wrap_key(key, "short")

    def test_preflight_limits(self):
        with self.assertRaisesRegex(ValueError, "no files"):
            preflight_entries([])
        with self.assertRaisesRegex(OSError, "Insufficient"):
            preflight_entries([("file.txt", 1)], free_bytes=1)


if __name__ == "__main__":
    unittest.main()
