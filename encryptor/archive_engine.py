"""Folder archive creation, authenticated manifests, and safe entry operations."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import shutil
import tempfile
import zipfile
from pathlib import PurePosixPath
from typing import BinaryIO, Iterable

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from crypto_engine import DEFAULT_CHUNK_SIZE, decrypt_stream, encrypt_stream, verify_stream

MANIFEST_NAME = "manifest.json"
MANIFEST_VERSION = 1
MAX_FILES = 5000
MAX_FILE_SIZE = 1024 * 1024 * 1024
MAX_TOTAL_SIZE = 2 * 1024 * 1024 * 1024
MAX_MANIFEST_SIZE = 2 * 1024 * 1024


def canonical_manifest(manifest: dict) -> bytes:
    return json.dumps(manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _manifest_mac_key(key: bytes) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=b"encryptor-folder-manifest-v1").derive(key)


def _mac(manifest: dict, key: bytes) -> str:
    return hmac.new(_manifest_mac_key(key), canonical_manifest(manifest), hashlib.sha256).hexdigest()


def normalize_relative_path(name: str) -> str:
    if not isinstance(name, str) or not name or "\x00" in name:
        raise ValueError("Invalid folder entry path")
    name = name.replace("\\", "/")
    path = PurePosixPath(name)
    if path.is_absolute() or re.match(r"^[A-Za-z]:", name) or any(part in ("", ".", "..") for part in name.split("/")):
        raise ValueError(f"Unsafe folder entry path: {name}")
    normalized = path.as_posix()
    if len(normalized) > 1024:
        raise ValueError("Folder path is too long")
    return normalized


def estimate_encrypted_size(size: int, chunk_size: int = DEFAULT_CHUNK_SIZE) -> int:
    return size + 4096 + ((size + chunk_size - 1) // chunk_size + 1) * 20


def preflight_entries(entries: list[tuple[str, int]], free_bytes: int | None = None) -> dict:
    if not entries:
        raise ValueError("Folder contains no files")
    if len(entries) > MAX_FILES:
        raise ValueError(f"Folder has more than {MAX_FILES} files")
    total = 0
    paths: set[str] = set()
    for name, size in entries:
        normalized = normalize_relative_path(name)
        folded = normalized.casefold()
        if folded in paths:
            raise ValueError(f"Duplicate folder path: {normalized}")
        paths.add(folded)
        if size < 0 or size > MAX_FILE_SIZE:
            raise ValueError(f"File exceeds the {MAX_FILE_SIZE // (1024 * 1024)} MiB per-file limit: {normalized}")
        total += size
    if total > MAX_TOTAL_SIZE:
        raise ValueError(f"Folder exceeds the {MAX_TOTAL_SIZE // (1024 * 1024)} MiB total limit")
    estimate = sum(estimate_encrypted_size(size) for _, size in entries) + min(MAX_MANIFEST_SIZE, len(entries) * 1200) + total
    if free_bytes is not None and free_bytes < estimate:
        raise OSError(f"Insufficient temporary disk space: need about {estimate} bytes")
    return {"files": len(entries), "input_bytes": total, "estimated_temp_bytes": estimate}


def encrypt_folder(entries: Iterable[tuple[str, BinaryIO, int]], archive_path: str, key: bytes) -> dict:
    """Encrypt each source stream into ZIP under an opaque member ID."""
    entries = list(entries)
    destination_dir = os.path.dirname(os.path.abspath(archive_path))
    free_bytes = shutil.disk_usage(destination_dir).free
    preflight_entries([(name, size) for name, _, size in entries], free_bytes=free_bytes)
    manifest = {"version": MANIFEST_VERSION, "algorithm": "AES-256-GCM", "entries": []}
    seen: set[str] = set()
    try:
        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_STORED, allowZip64=True) as archive:
            for index, (name, stream, size) in enumerate(entries):
                normalized = normalize_relative_path(name)
                folded = normalized.casefold()
                if folded in seen:
                    raise ValueError(f"Duplicate folder path: {normalized}")
                seen.add(folded)
                member = f"data/{index:08d}.enc"
                with archive.open(member, "w") as encrypted_output:
                    encrypt_stream(stream, encrypted_output, key)
                manifest["entries"].append({"id": f"{index:08d}", "path": normalized, "member": member, "size": size})
            manifest["mac"] = _mac(manifest, key)
            encoded = canonical_manifest(manifest)
            if len(encoded) > MAX_MANIFEST_SIZE:
                raise ValueError("Folder manifest is too large")
            archive.writestr(MANIFEST_NAME, encoded)
    except Exception:
        try:
            os.unlink(archive_path)
        except OSError:
            pass
        raise
    return manifest


def read_manifest(archive: zipfile.ZipFile, key: bytes) -> dict:
    infos = archive.infolist()
    if len(infos) > MAX_FILES + 1:
        raise ValueError("Archive has too many entries")
    names = [info.filename for info in infos]
    if len(set(names)) != len(names) or MANIFEST_NAME not in names:
        raise ValueError("Archive has duplicate entries or no manifest")
    if any(info.is_dir() or (info.external_attr >> 16) & 0o170000 == 0o120000 for info in infos):
        raise ValueError("Archive contains unsupported directory or link entries")
    if any(info.compress_type != zipfile.ZIP_STORED or info.file_size != info.compress_size for info in infos):
        raise ValueError("Compressed archive members are not supported")
    manifest_info = archive.getinfo(MANIFEST_NAME)
    if manifest_info.file_size > MAX_MANIFEST_SIZE:
        raise ValueError("Folder manifest is too large")
    try:
        manifest = json.loads(archive.read(MANIFEST_NAME))
    except (ValueError, json.JSONDecodeError, zipfile.BadZipFile) as exc:
        raise ValueError("Invalid folder manifest") from exc
    if not isinstance(manifest, dict) or manifest.get("version") != MANIFEST_VERSION or manifest.get("algorithm") != "AES-256-GCM":
        raise ValueError("Unsupported folder archive format")
    supplied_mac = manifest.pop("mac", None)
    if not isinstance(supplied_mac, str) or not hmac.compare_digest(supplied_mac, _mac(manifest, key)):
        raise ValueError("Wrong key or folder manifest has been altered")
    entries = manifest.get("entries")
    if not isinstance(entries, list) or len(entries) > MAX_FILES:
        raise ValueError("Invalid folder manifest entries")
    expected_names = {MANIFEST_NAME}
    seen_ids: set[str] = set()
    seen_paths: set[str] = set()
    total = 0
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("Invalid folder manifest entry")
        entry_id, path, member, size = entry.get("id"), entry.get("path"), entry.get("member"), entry.get("size")
        normalized = normalize_relative_path(path)
        if not isinstance(entry_id, str) or not re.fullmatch(r"\d{8}", entry_id) or entry_id in seen_ids:
            raise ValueError("Invalid or duplicate folder entry ID")
        if not isinstance(member, str) or member != f"data/{entry_id}.enc":
            raise ValueError("Invalid encrypted member name")
        if normalized.casefold() in seen_paths or any(normalized.casefold().startswith(existing + "/") or existing.startswith(normalized.casefold() + "/") for existing in seen_paths):
            raise ValueError("Duplicate or conflicting folder paths in manifest")
        if not isinstance(size, int) or size < 0 or size > MAX_FILE_SIZE:
            raise ValueError("Invalid folder entry size")
        seen_ids.add(entry_id); seen_paths.add(normalized.casefold()); expected_names.add(member); total += size
    if total > MAX_TOTAL_SIZE or set(names) != expected_names:
        raise ValueError("Archive entries do not match the authenticated manifest")
    if not entries:
        raise ValueError("Folder archive contains no files")
    if sum(info.file_size for info in infos if info.filename != MANIFEST_NAME) > MAX_TOTAL_SIZE + len(entries) * 4096:
        raise ValueError("Encrypted folder archive exceeds size limits")
    manifest["mac"] = supplied_mac
    return manifest


def verify_archive(archive_path: str, key: bytes) -> dict:
    report = {"valid": False, "entries": [], "success": 0, "failed": 0}
    with zipfile.ZipFile(archive_path, "r") as archive:
        manifest = read_manifest(archive, key)
        for entry in manifest["entries"]:
            try:
                with archive.open(entry["member"]) as source:
                    verify_stream(source, key)
                report["entries"].append({"id": entry["id"], "path": entry["path"], "status": "verified"})
                report["success"] += 1
            except Exception as exc:
                report["entries"].append({"id": entry["id"], "path": entry["path"], "status": "failed", "error": str(exc)})
                report["failed"] += 1
    report["valid"] = report["failed"] == 0 and report["success"] == len(report["entries"])
    return report


def decrypt_archive_entry(archive_path: str, key: bytes, entry_id: str, output: BinaryIO) -> str:
    with zipfile.ZipFile(archive_path, "r") as archive:
        manifest = read_manifest(archive, key)
        entry = next((item for item in manifest["entries"] if item["id"] == entry_id), None)
        if entry is None:
            raise ValueError("Selected file does not exist in folder archive")
        with archive.open(entry["member"]) as source:
            decrypt_stream(source, output, key)
    return entry["path"]


def decrypt_all_archive(archive_path: str, key: bytes, output_archive: str) -> dict:
    report = {"valid": False, "entries": [], "success": 0, "failed": 0}
    with zipfile.ZipFile(archive_path, "r") as archive:
        manifest = read_manifest(archive, key)
        temp_root = tempfile.mkdtemp(prefix="folder-decrypt-")
        try:
            staged: list[tuple[dict, str]] = []
            for entry in manifest["entries"]:
                target = os.path.join(temp_root, entry["id"] + ".plain")
                try:
                    with archive.open(entry["member"]) as source, open(target, "wb") as output:
                        decrypt_stream(source, output, key)
                    staged.append((entry, target))
                    report["entries"].append({"id": entry["id"], "path": entry["path"], "status": "decrypted"})
                    report["success"] += 1
                except Exception as exc:
                    report["entries"].append({"id": entry["id"], "path": entry["path"], "status": "failed", "error": str(exc)})
                    report["failed"] += 1
            report["valid"] = report["failed"] == 0 and report["success"] == len(manifest["entries"])
            if report["valid"]:
                with zipfile.ZipFile(output_archive, "w", compression=zipfile.ZIP_STORED, allowZip64=True) as result:
                    for entry, staged_path in staged:
                        result.write(staged_path, entry["path"])
        except Exception:
            try:
                os.unlink(output_archive)
            except OSError:
                pass
            raise
        finally:
            shutil.rmtree(temp_root, ignore_errors=True)
    return report
