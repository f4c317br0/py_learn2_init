"""Loopback-only Flask interface for the local encryptor."""

from __future__ import annotations

import base64
import binascii
import json
import secrets
import shutil
import tempfile
import time
import zipfile
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_file
from werkzeug.exceptions import RequestEntityTooLarge

from archive_engine import (
    decrypt_all_archive,
    decrypt_archive_entry,
    encrypt_folder,
    preflight_entries,
    read_manifest,
    verify_archive,
)
from crypto_engine import decrypt_bytes, decrypt_stream, encrypt_bytes, encrypt_stream, generate_key, unwrap_key, wrap_key

MAX_TEXT_BYTES = 1024 * 1024
MAX_REQUEST_BYTES = 2 * 1024 * 1024 * 1024
OPERATION_TTL_SECONDS = 900
OPERATIONS: dict[str, dict] = {}


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_REQUEST_BYTES

    @app.get("/")
    def index():
        return render_template("index.html", max_text_bytes=MAX_TEXT_BYTES)

    @app.after_request
    def no_store(response):
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(RequestEntityTooLarge)
    def request_too_large(_error):
        return jsonify(error="Загруженный запрос превышает лимит сервера."), 413

    @app.post("/api/text/encrypt")
    def encrypt_text():
        raw = request.form.get("text", "").encode("utf-8")
        if len(raw) > MAX_TEXT_BYTES:
            return jsonify(error=f"Текст превышает лимит {MAX_TEXT_BYTES // 1024} КиБ."), 413
        key = generate_key()
        encrypted = encrypt_bytes(raw, key)
        return jsonify(ciphertext=base64.b64encode(encrypted).decode("ascii"), key=base64.b64encode(key).decode("ascii"))

    @app.post("/api/text/decrypt")
    def decrypt_text():
        try:
            ciphertext_text = request.form.get("ciphertext", "")
            if len(ciphertext_text) > 2 * MAX_TEXT_BYTES:
                raise ValueError("Зашифрованный текст превышает допустимый размер.")
            encrypted = base64.b64decode(ciphertext_text, validate=True)
            key = _parse_text_key(request.form.get("key", ""))
            plaintext = decrypt_bytes(encrypted, key)
            if len(plaintext) > MAX_TEXT_BYTES:
                raise ValueError("Расшифрованный текст превышает лимит 1 МиБ.")
            return jsonify(text=plaintext.decode("utf-8"))
        except (ValueError, UnicodeDecodeError, binascii.Error) as exc:
            return jsonify(error=str(exc) or "Не удалось расшифровать текст."), 400

    @app.post("/api/file/encrypt")
    def encrypt_file_route():
        upload = request.files.get("file")
        if upload is None or not upload.filename:
            return jsonify(error="Выберите файл для шифрования."), 400
        key = generate_key()
        temp = tempfile.mkdtemp(prefix="encryptor-")
        try:
            encrypted_path = Path(temp) / "encrypted.bin"
            with encrypted_path.open("wb") as output:
                encrypt_stream(upload.stream, output, key)
            response = send_file(encrypted_path, as_attachment=True, download_name=f"{_safe_filename(upload.filename)}.enc", conditional=False)
            response.headers["X-Encryption-Key"] = base64.b64encode(key).decode("ascii")
            _remove_temp_after_response(response, temp)
            return response
        except Exception:
            shutil.rmtree(temp, ignore_errors=True)
            raise

    @app.post("/api/file/decrypt")
    def decrypt_file_route():
        upload = request.files.get("file")
        key_upload = request.files.get("key_file")
        if upload is None or not upload.filename or key_upload is None:
            return jsonify(error="Выберите зашифрованный файл и файл ключа."), 400
        try:
            key = _read_key_upload(key_upload, request.form.get("password", ""))
        except ValueError as exc:
            return jsonify(error=str(exc)), 400
        temp = tempfile.mkdtemp(prefix="decryptor-")
        try:
            output_path = Path(temp) / _safe_filename(upload.filename.removesuffix(".enc"))
            with output_path.open("wb") as output:
                decrypt_stream(upload.stream, output, key)
            response = send_file(output_path, as_attachment=True, download_name=output_path.name, conditional=False)
            _remove_temp_after_response(response, temp)
            return response
        except (ValueError, OSError) as exc:
            shutil.rmtree(temp, ignore_errors=True)
            return jsonify(error=str(exc) or "Не удалось расшифровать файл."), 400
        except Exception:
            shutil.rmtree(temp, ignore_errors=True)
            raise

    @app.post("/api/folder/preflight")
    def folder_preflight():
        try:
            entries = _folder_upload_entries()
            free_bytes = shutil.disk_usage(tempfile.gettempdir()).free
            estimate = preflight_entries([(name, size) for name, _, size in entries], free_bytes=free_bytes)
            return jsonify(estimate)
        except (ValueError, OSError) as exc:
            return jsonify(error=str(exc)), 400

    @app.post("/api/folder/encrypt")
    def encrypt_folder_route():
        temp = tempfile.mkdtemp(prefix="encryptor-folder-")
        try:
            entries = _folder_upload_entries()
            free_bytes = shutil.disk_usage(temp).free
            preflight_entries([(name, size) for name, _, size in entries], free_bytes=free_bytes)
            name = _safe_basename(request.form.get("output_name", "encrypted-folder"), "encrypted-folder")
            password = request.form.get("password", "")
            confirmation = request.form.get("password_confirm", "")
            if password and password != confirmation:
                raise ValueError("Пароли ключа не совпадают.")
            key = generate_key()
            archive_path = str(Path(temp) / f"{name}.zip")
            manifest = encrypt_folder(entries, archive_path, key)
            key_bytes = wrap_key(key, password) if password else key
            key_path = Path(temp) / f"{name}.key"
            key_path.write_bytes(key_bytes)
            operation_id = secrets.token_urlsafe(24)
            _purge_expired_operations()
            OPERATIONS[operation_id] = {"directory": temp, "archive": archive_path, "key": str(key_path), "name": name, "expires": time.time() + OPERATION_TTL_SECONDS}
            return jsonify(operation_id=operation_id, archive_name=f"{name}.zip", key_name=f"{name}.key", files=len(manifest["entries"]), expires_in=OPERATION_TTL_SECONDS)
        except (ValueError, OSError) as exc:
            shutil.rmtree(temp, ignore_errors=True)
            return jsonify(error=str(exc)), 400
        except Exception:
            shutil.rmtree(temp, ignore_errors=True)
            raise

    @app.get("/api/folder/<operation_id>/archive")
    def download_folder_archive(operation_id: str):
        operation = _get_operation(operation_id)
        if operation is None:
            return jsonify(error="Загрузка истекла или не найдена. Создайте архив заново."), 404
        return send_file(operation["archive"], as_attachment=True, download_name=f"{operation['name']}.zip", conditional=False)

    @app.get("/api/folder/<operation_id>/key")
    def download_folder_key(operation_id: str):
        operation = _get_operation(operation_id)
        if operation is None:
            return jsonify(error="Загрузка истекла или не найдена. Создайте архив заново."), 404
        return send_file(operation["key"], as_attachment=True, download_name=f"{operation['name']}.key", conditional=False)

    @app.post("/api/folder/list")
    def list_folder_entries():
        try:
            archive = request.files.get("archive")
            key_upload = request.files.get("key_file")
            if archive is None or key_upload is None:
                raise ValueError("Выберите ZIP-архив и файл ключа.")
            key = _read_key_upload(key_upload, request.form.get("password", ""))
            temp_archive = _save_upload_temp(archive.stream, ".zip")
            try:
                with zipfile.ZipFile(temp_archive) as zf:
                    manifest = read_manifest(zf, key)
                return jsonify(entries=[{"id": item["id"], "path": item["path"], "size": item["size"]} for item in manifest["entries"]])
            finally:
                Path(temp_archive).unlink(missing_ok=True)
        except (ValueError, OSError, zipfile.BadZipFile) as exc:
            return jsonify(error=str(exc) or "Не удалось прочитать список файлов."), 400

    @app.post("/api/folder/verify")
    def verify_folder_route():
        try:
            archive = request.files.get("archive")
            key_upload = request.files.get("key_file")
            if archive is None or key_upload is None:
                raise ValueError("Выберите ZIP-архив и файл ключа.")
            key = _read_key_upload(key_upload, request.form.get("password", ""))
            temp_archive = _save_upload_temp(archive.stream, ".zip")
            try:
                report = verify_archive(temp_archive, key)
                return jsonify(report)
            finally:
                Path(temp_archive).unlink(missing_ok=True)
        except (ValueError, OSError, zipfile.BadZipFile) as exc:
            return jsonify(error=str(exc) or "Не удалось проверить архив."), 400

    @app.post("/api/folder/decrypt-one")
    def decrypt_one_folder_file():
        return _folder_decrypt_response(all_files=False)

    @app.post("/api/folder/decrypt-all")
    def decrypt_all_folder_files():
        return _folder_decrypt_response(all_files=True)

    return app


def _folder_decrypt_response(all_files: bool):
    archive = request.files.get("archive")
    key_upload = request.files.get("key_file")
    if archive is None or key_upload is None:
        return jsonify(error="Выберите ZIP-архив и файл ключа."), 400
    try:
        key = _read_key_upload(key_upload, request.form.get("password", ""))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    temp = tempfile.mkdtemp(prefix="decrypt-folder-")
    archive_path = Path(temp) / "source.zip"
    archive.save(archive_path)
    try:
        if all_files:
            result_path = Path(temp) / "decrypted-folder.zip"
            report = decrypt_all_archive(str(archive_path), key, str(result_path))
            if not report["valid"]:
                shutil.rmtree(temp, ignore_errors=True)
                return jsonify(report), 400
            response = send_file(result_path, as_attachment=True, download_name="decrypted-folder.zip", conditional=False)
        else:
            entry_id = request.form.get("entry_id", "")
            with zipfile.ZipFile(archive_path) as zf:
                manifest = read_manifest(zf, key)
                selected = next((item for item in manifest["entries"] if item["id"] == entry_id), None)
            if selected is None:
                raise ValueError("Выбранный файл отсутствует в архиве.")
            result_path = Path(temp) / "selected-plaintext"
            with result_path.open("wb") as output:
                path = decrypt_archive_entry(str(archive_path), key, entry_id, output)
            response = send_file(result_path, as_attachment=True, download_name=_safe_basename(Path(path).name, "decrypted-file"), conditional=False)
        _remove_temp_after_response(response, temp)
        return response
    except (ValueError, OSError, zipfile.BadZipFile) as exc:
        shutil.rmtree(temp, ignore_errors=True)
        return jsonify(error=str(exc) or "Не удалось расшифровать архив."), 400
    except Exception:
        shutil.rmtree(temp, ignore_errors=True)
        raise


def _folder_upload_entries():
    files = request.files.getlist("files")
    paths = request.form.getlist("relative_paths")
    if not files or len(files) != len(paths):
        raise ValueError("Передайте файлы папки с относительными путями.")
    entries = []
    for upload, relative_path in zip(files, paths):
        upload.stream.seek(0, 2)
        size = upload.stream.tell()
        upload.stream.seek(0)
        entries.append((relative_path, upload.stream, size))
    return entries


def _read_key_upload(upload, password: str) -> bytes:
    data = upload.stream.read(8193)
    if len(data) > 8192:
        raise ValueError("Файл ключа превышает допустимый размер.")
    if data.startswith(b"NYKEY"):
        key = unwrap_key(data, password)
    elif len(data) == 32:
        key = data
    else:
        try:
            key = base64.b64decode(data.strip(), validate=True)
        except (binascii.Error, ValueError) as exc:
            raise ValueError("Key file must contain raw 32-byte or Base64 data.") from exc
    if len(key) != 32:
        raise ValueError("Key must contain exactly 32 bytes.")
    return key


def _save_upload_temp(stream, suffix: str) -> str:
    with tempfile.NamedTemporaryFile(prefix="encryptor-upload-", suffix=suffix, delete=False) as target:
        shutil.copyfileobj(stream, target, length=1024 * 1024)
        return target.name


def _safe_basename(value: str, default: str) -> str:
    value = (value or "").strip()
    value = Path(value.replace("\\", "/")).name
    value = "".join(char for char in value if char.isalnum() or char in "-_. ").strip(" .")
    return value[:80] or default


def _purge_expired_operations() -> None:
    now = time.time()
    for operation_id, operation in list(OPERATIONS.items()):
        if operation["expires"] <= now:
            shutil.rmtree(operation["directory"], ignore_errors=True)
            OPERATIONS.pop(operation_id, None)


def _get_operation(operation_id: str) -> dict | None:
    _purge_expired_operations()
    return OPERATIONS.get(operation_id)


def _parse_text_key(value: str) -> bytes:
    try:
        key = base64.b64decode(value.strip(), validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("Ключ должен быть корректным Base64.") from exc
    if len(key) != 32:
        raise ValueError("Ключ AES-256 должен содержать ровно 32 байта.")
    return key


def _safe_filename(filename: str) -> str:
    name = Path(filename.replace("\\", "/")).name
    return name or "encrypted-file"


def _remove_temp_after_response(response, directory: str) -> None:
    response.call_on_close(lambda: shutil.rmtree(directory, ignore_errors=True))


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8765, debug=False)
