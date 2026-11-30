"""Tests for encryption formats, authentication, and safe file operations."""

import base64
import io
import json
import struct
import tempfile
import unittest
from pathlib import Path

from crypto_engine import (
    DEFAULT_CHUNK_SIZE,
    LEGACY_MAGIC,
    MAGIC,
    decrypt_bytes,
    decrypt_stream,
    encrypt_bytes,
    encrypt_file,
    encrypt_stream,
    generate_key,
)


def parse_header(data: bytes) -> tuple[dict, bytes]:
    header_length = struct.unpack(">I", data[len(MAGIC):len(MAGIC) + 4])[0]
    start = len(MAGIC) + 4
    header = json.loads(data[start:start + header_length])
    return header, data[start + header_length:]


class EncryptionTests(unittest.TestCase):
    def test_text_round_trip_and_header(self):
        key = generate_key()
        container = encrypt_bytes("пример 🧪".encode(), key, created_at="2026-09-28T12:00:00+00:00")
        header, ciphertext = parse_header(container)
        self.assertEqual(header["version"], 2)
        self.assertEqual(header["algorithm"], "AES-256-GCM")
        self.assertEqual(header["mode"], "single")
        self.assertEqual(header["created_at"], "2026-09-28T12:00:00+00:00")
        self.assertEqual(len(base64.b64decode(header["nonce"], validate=True)), 12)
        self.assertGreaterEqual(len(ciphertext), 16)
        self.assertEqual(decrypt_bytes(container, key).decode(), "пример 🧪")

    def test_random_nonce_and_ciphertext(self):
        key = generate_key()
        first = encrypt_bytes(b"same message", key)
        second = encrypt_bytes(b"same message", key)
        self.assertNotEqual(first, second)
        self.assertNotEqual(parse_header(first)[0]["nonce"], parse_header(second)[0]["nonce"])

    def test_empty_text_is_encrypted(self):
        key = generate_key()
        self.assertEqual(decrypt_bytes(encrypt_bytes(b"", key), key), b"")

    def test_wrong_key_and_tampered_text_fail(self):
        key = generate_key()
        container = encrypt_bytes(b"sensitive", key)
        with self.assertRaisesRegex(ValueError, "Wrong key"):
            decrypt_bytes(container, generate_key())
        tampered = bytearray(container)
        tampered[-1] ^= 1
        with self.assertRaisesRegex(ValueError, "Wrong key"):
            decrypt_bytes(bytes(tampered), key)

    def test_old_v1_container_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unsupported format version 1"):
            decrypt_bytes(LEGACY_MAGIC + b"old format", generate_key())

    def test_stream_round_trip_and_authenticated_final_record(self):
        key = generate_key()
        encrypted = io.BytesIO()
        encrypt_stream(io.BytesIO(b"abcdefghijk"), encrypted, key, chunk_size=4)
        header, records = parse_header(encrypted.getvalue())
        self.assertEqual(header["mode"], "stream")
        decrypted = io.BytesIO()
        decrypt_stream(io.BytesIO(encrypted.getvalue()), decrypted, key)
        self.assertEqual(decrypted.getvalue(), b"abcdefghijk")
        self.assertEqual(len(records), 2 * (4 + 4 + 16) + (4 + 3 + 16) + (4 + 16))

    def test_stream_rejects_wrong_key_tamper_truncation_and_trailing_bytes(self):
        key = generate_key()
        encrypted = io.BytesIO()
        encrypt_stream(io.BytesIO(b"two authenticated blocks"), encrypted, key, chunk_size=8)
        valid = encrypted.getvalue()
        with self.assertRaisesRegex(ValueError, "Wrong key"):
            decrypt_stream(io.BytesIO(valid), io.BytesIO(), generate_key())
        _, records = parse_header(valid)
        header_size = len(valid) - len(records)
        tampered = bytearray(valid)
        tampered[header_size + 4] ^= 1
        with self.assertRaisesRegex(ValueError, "altered"):
            decrypt_stream(io.BytesIO(tampered), io.BytesIO(), key)
        with self.assertRaisesRegex(ValueError, "truncated"):
            decrypt_stream(io.BytesIO(valid[:-5]), io.BytesIO(), key)
        with self.assertRaisesRegex(ValueError, "final authentication"):
            decrypt_stream(io.BytesIO(valid[:-1] + bytes([valid[-1] ^ 1])), io.BytesIO(), key)
        with self.assertRaisesRegex(ValueError, "Unexpected data"):
            decrypt_stream(io.BytesIO(valid + b"x"), io.BytesIO(), key)

    def test_stream_rejects_removed_final_record(self):
        key = generate_key()
        encrypted = io.BytesIO()
        encrypt_stream(io.BytesIO(b"data"), encrypted, key)
        with self.assertRaisesRegex(ValueError, "truncated"):
            decrypt_stream(io.BytesIO(encrypted.getvalue()[:-20]), io.BytesIO(), key)

    def test_strict_header_rejects_oversized_length(self):
        malformed = MAGIC + struct.pack(">I", DEFAULT_CHUNK_SIZE)
        with self.assertRaisesRegex(ValueError, "header length"):
            decrypt_bytes(malformed, generate_key())

    def test_file_encryption_preserves_source_and_refuses_existing_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, output, key_path = root / "sample.txt", root / "sample.enc", root / "sample.key"
            content = b"sample contents" * 100
            source.write_bytes(content)
            encrypt_file(source, output, key_path, chunk_size=32)
            self.assertEqual(source.read_bytes(), content)
            decrypted = io.BytesIO()
            with output.open("rb") as encrypted_file:
                decrypt_stream(encrypted_file, decrypted, key_path.read_bytes())
            self.assertEqual(decrypted.getvalue(), content)
            previous = output.read_bytes()
            with self.assertRaises(FileExistsError):
                encrypt_file(source, output, root / "other.key")
            self.assertEqual(output.read_bytes(), previous)


if __name__ == "__main__":
    unittest.main()
