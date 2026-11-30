"""Encryption primitives and the versioned stream format."""

from __future__ import annotations

import base64
import json
import os
import struct
from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

MAGIC = b"NYENC\x02"
LEGACY_MAGIC = b"NYENC\x01"
VERSION = 2
KEY_BYTES = 32
NONCE_BYTES = 12
TAG_BYTES = 16
DEFAULT_CHUNK_SIZE = 1024 * 1024
MAX_HEADER_SIZE = 64 * 1024


def generate_key() -> bytes:
    """Return a cryptographically random AES-256 key."""
    return AESGCM.generate_key(bit_length=256)


def _metadata(nonce: bytes, created_at: str, mode: str) -> bytes:
    header = json.dumps(
        {
            "version": VERSION,
            "algorithm": "AES-256-GCM",
            "nonce": base64.b64encode(nonce).decode("ascii"),
            "created_at": created_at,
            "chunk_size": DEFAULT_CHUNK_SIZE,
            "mode": mode,
        },
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    return MAGIC + struct.pack(">I", len(header)) + header


def encrypt_bytes(data: bytes, key: bytes, *, created_at: str | None = None) -> bytes:
    """Encrypt bytes as one authenticated AES-GCM message with a JSON header."""
    if len(key) != KEY_BYTES:
        raise ValueError("AES-256 key must be exactly 32 bytes")
    nonce = os.urandom(NONCE_BYTES)
    timestamp = created_at or datetime.now(timezone.utc).isoformat()
    prefix = _metadata(nonce, timestamp, "single")
    ciphertext = AESGCM(key).encrypt(nonce, data, prefix)
    return prefix + ciphertext


def encrypt_stream(
    source: BinaryIO,
    destination: BinaryIO,
    key: bytes,
    *,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    created_at: str | None = None,
) -> None:
    """Encrypt a stream in authenticated AES-GCM records with a final tag.

    Nonces use a random 8-byte prefix and monotonically increasing counter.
    """
    if len(key) != KEY_BYTES:
        raise ValueError("AES-256 key must be exactly 32 bytes")
    if not 1 <= chunk_size <= DEFAULT_CHUNK_SIZE:
        raise ValueError(f"chunk_size must be between 1 and {DEFAULT_CHUNK_SIZE}")

    nonce_prefix = os.urandom(8)
    timestamp = created_at or datetime.now(timezone.utc).isoformat()
    prefix = _metadata(nonce_prefix + b"\x00\x00\x00\x00", timestamp, "stream")
    # Store the actual nonce prefix while retaining a valid 96-bit header nonce.
    destination.write(prefix)
    counter = 0
    while True:
        plaintext = source.read(chunk_size)
        if not plaintext:
            break
        if counter >= 0xFFFFFFFF:
            raise ValueError("Input is too large for the stream format")
        nonce = nonce_prefix + counter.to_bytes(4, "big")
        aad = prefix + counter.to_bytes(4, "big")
        encrypted = AESGCM(key).encrypt(nonce, plaintext, aad)
        destination.write(struct.pack(">I", len(encrypted)))
        destination.write(encrypted)
        counter += 1
    final_nonce = nonce_prefix + counter.to_bytes(4, "big")
    final_aad = prefix + counter.to_bytes(4, "big") + b"final"
    final_tag = AESGCM(key).encrypt(final_nonce, b"", final_aad)
    destination.write(struct.pack(">I", len(final_tag)))
    destination.write(final_tag)



def _read_exact(source: BinaryIO, size: int) -> bytes:
    chunks = bytearray()
    while len(chunks) < size:
        part = source.read(size - len(chunks))
        if not part:
            raise ValueError("Encrypted data is truncated")
        chunks.extend(part)
    return bytes(chunks)


def read_header(source: BinaryIO) -> tuple[dict, bytes]:
    """Read and strictly validate a version 2 container header."""
    magic = _read_exact(source, len(MAGIC))
    if magic == LEGACY_MAGIC:
        raise ValueError("Unsupported format version 1; it has no authenticated end marker")
    if magic != MAGIC:
        raise ValueError("Unsupported or invalid encrypted file format")
    header_size = struct.unpack(">I", _read_exact(source, 4))[0]
    if not 1 <= header_size <= MAX_HEADER_SIZE:
        raise ValueError("Invalid encrypted file header length")
    header_bytes = _read_exact(source, header_size)
    try:
        header = json.loads(header_bytes)
        if not isinstance(header, dict):
            raise ValueError
        nonce = base64.b64decode(header["nonce"], validate=True)
    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid encrypted file header") from exc
    if header.get("version") != VERSION or header.get("algorithm") != "AES-256-GCM":
        raise ValueError("Unsupported encryption version or algorithm")
    mode = header.get("mode")
    if mode not in ("single", "stream"):
        raise ValueError("Invalid encrypted file mode")
    if not isinstance(header.get("created_at"), str) or len(header["created_at"]) > 128:
        raise ValueError("Invalid encryption timestamp")
    if header.get("chunk_size") != DEFAULT_CHUNK_SIZE:
        raise ValueError("Unsupported encrypted file chunk size")
    if len(nonce) != NONCE_BYTES:
        raise ValueError("Invalid nonce in encrypted file header")
    return header, MAGIC + struct.pack(">I", header_size) + header_bytes


def decrypt_bytes(data: bytes, key: bytes) -> bytes:
    """Authenticate and decrypt a text container."""
    if len(key) != KEY_BYTES:
        raise ValueError("AES-256 key must be exactly 32 bytes")
    import io

    source = io.BytesIO(data)
    header, aad = read_header(source)
    if header["mode"] != "single":
        raise ValueError("Expected an encrypted text container")
    nonce = base64.b64decode(header["nonce"], validate=True)
    encrypted = source.read()
    if len(encrypted) < TAG_BYTES:
        raise ValueError("Encrypted data is truncated")
    try:
        return AESGCM(key).decrypt(nonce, encrypted, aad)
    except Exception as exc:
        raise ValueError("Wrong key or encrypted text has been altered") from exc


def decrypt_stream(source: BinaryIO, destination: BinaryIO, key: bytes) -> None:
    """Authenticate and decrypt each stream record and its final marker."""
    if len(key) != KEY_BYTES:
        raise ValueError("AES-256 key must be exactly 32 bytes")
    header, prefix = read_header(source)
    if header["mode"] != "stream":
        raise ValueError("Expected an encrypted file container")
    nonce_prefix = base64.b64decode(header["nonce"], validate=True)[:8]
    counter = 0
    while True:
        record_size = struct.unpack(">I", _read_exact(source, 4))[0]
        if not TAG_BYTES <= record_size <= DEFAULT_CHUNK_SIZE + TAG_BYTES:
            raise ValueError("Invalid encrypted record length")
        encrypted = _read_exact(source, record_size)
        nonce = nonce_prefix + counter.to_bytes(4, "big")
        if record_size == TAG_BYTES:
            aad = prefix + counter.to_bytes(4, "big") + b"final"
            try:
                AESGCM(key).decrypt(nonce, encrypted, aad)
            except Exception as exc:
                raise ValueError("Wrong key or invalid final authentication marker") from exc
            if source.read(1):
                raise ValueError("Unexpected data after encrypted file end marker")
            return
        aad = prefix + counter.to_bytes(4, "big")
        try:
            plaintext = AESGCM(key).decrypt(nonce, encrypted, aad)
        except Exception as exc:
            raise ValueError(f"Wrong key or encrypted block {counter + 1} has been altered") from exc
        if not plaintext:
            raise ValueError("Invalid empty encrypted block")
        destination.write(plaintext)
        counter += 1
        if counter >= 0xFFFFFFFF:
            raise ValueError("Encrypted file has too many blocks")


class _DiscardWriter:
    def write(self, data: bytes) -> int:
        return len(data)


def verify_stream(source: BinaryIO, key: bytes) -> None:
    """Authenticate an entire stream without retaining decrypted bytes."""
    decrypt_stream(source, _DiscardWriter(), key)


def wrap_key(key: bytes, password: str) -> bytes:
    """Wrap a raw folder key in a versioned scrypt + AES-GCM envelope."""
    if len(key) != KEY_BYTES:
        raise ValueError("AES-256 key must be exactly 32 bytes")
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters")
    salt, nonce = os.urandom(16), os.urandom(NONCE_BYTES)
    n, r, p = 2**15, 8, 1
    derived = Scrypt(salt=salt, length=KEY_BYTES, n=n, r=r, p=p).derive(password.encode("utf-8"))
    header = json.dumps({"version": 1, "kdf": "scrypt", "n": n, "r": r, "p": p,
                         "salt": base64.b64encode(salt).decode(),
                         "nonce": base64.b64encode(nonce).decode()}, sort_keys=True, separators=(",", ":")).encode()
    prefix = b"NYKEY\x01" + struct.pack(">I", len(header)) + header
    return prefix + AESGCM(derived).encrypt(nonce, key, prefix)


def unwrap_key(envelope: bytes, password: str) -> bytes:
    """Validate and decrypt a password-protected key envelope."""
    magic = b"NYKEY\x01"
    if not envelope.startswith(magic) or len(envelope) < len(magic) + 4:
        if len(envelope) == KEY_BYTES:
            return envelope
        raise ValueError("Unsupported key file format")
    size = struct.unpack(">I", envelope[len(magic):len(magic) + 4])[0]
    if not 1 <= size <= 4096 or len(envelope) < len(magic) + 4 + size + TAG_BYTES:
        raise ValueError("Invalid protected key envelope")
    prefix = envelope[:len(magic) + 4 + size]
    try:
        header = json.loads(envelope[len(magic) + 4:len(magic) + 4 + size])
        if header.get("version") != 1 or header.get("kdf") != "scrypt":
            raise ValueError("Unsupported protected key format")
        n, r, p = header["n"], header["r"], header["p"]
        if n != 2**15 or r != 8 or p != 1:
            raise ValueError("Unsupported protected key parameters")
        salt = base64.b64decode(header["salt"], validate=True)
        nonce = base64.b64decode(header["nonce"], validate=True)
        if len(salt) != 16 or len(nonce) != NONCE_BYTES:
            raise ValueError("Invalid protected key parameters")
        derived = Scrypt(salt=salt, length=KEY_BYTES, n=n, r=r, p=p).derive(password.encode("utf-8"))
        key = AESGCM(derived).decrypt(nonce, envelope[len(prefix):], prefix)
    except Exception as exc:
        raise ValueError("Wrong password or damaged protected key") from exc
    if len(key) != KEY_BYTES:
        raise ValueError("Invalid key size in protected key file")
    return key


def _safe_write_new(path: Path, data: bytes) -> None:
    """Create a file exclusively; never overwrite an existing path."""
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    fd = os.open(path, flags, 0o600)
    try:
        with os.fdopen(fd, "wb") as output:
            output.write(data)
    except Exception:
        try:
            path.unlink()
        except OSError:
            pass
        raise


def save_key(path: str | Path, key: bytes) -> Path:
    """Save a key to a new file without overwriting an existing file."""
    target = Path(path)
    _safe_write_new(target, key)
    return target


def encrypt_file(
    source_path: str | Path,
    destination_path: str | Path,
    key_path: str | Path,
    *,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
) -> tuple[Path, Path]:
    """Encrypt a file to a new destination and create a separate key file."""
    source = Path(source_path)
    destination = Path(destination_path)
    key_target = Path(key_path)
    if not source.is_file():
        raise FileNotFoundError(f"Input file does not exist: {source}")
    resolved_source = source.resolve()
    if destination.resolve() == resolved_source or key_target.resolve() == resolved_source:
        raise ValueError("Output and key paths must not be the input file")
    if destination.resolve() == key_target.resolve():
        raise ValueError("Output and key paths must be different")

    key = generate_key()
    # Create both outputs exclusively before processing, preventing accidental overwrite.
    key_fd = os.open(key_target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    key_created = True
    destination_fd = None
    destination_created = False
    try:
        destination_fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        destination_created = True
        key_output = os.fdopen(key_fd, "wb")
        key_fd = -1
        with key_output as key_file:
            key_file.write(key)
        with source.open("rb") as input_file, os.fdopen(destination_fd, "wb") as output_file:
            destination_fd = -1
            encrypt_stream(input_file, output_file, key, chunk_size=chunk_size)
    except Exception:
        for fd in (key_fd, destination_fd):
            if fd is not None and fd >= 0:
                os.close(fd)
        for path, created in ((key_target, key_created), (destination, destination_created)):
            if created:
                try:
                    path.unlink()
                except OSError:
                    pass
        raise
    return destination, key_target
