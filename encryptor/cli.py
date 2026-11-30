"""Command-line interface for the encryptor."""

from __future__ import annotations

import argparse
import base64
import os
import sys
from pathlib import Path

from crypto_engine import encrypt_bytes, encrypt_file, generate_key, save_key


def _write_text_result(path: Path, value: str, *, overwrite: bool) -> None:
    mode = "w" if overwrite else "x"
    with path.open(mode, encoding="utf-8", newline="\n") as output:
        output.write(value)
        output.write("\n")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="encryptor",
        description="Encrypt text or files with AES-256-GCM.",
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--text", help="Text to encrypt")
    source.add_argument("--file", type=Path, help="Path to a file to encrypt")
    parser.add_argument("--output", type=Path, help="Output path; defaults to stdout for text")
    parser.add_argument("--key-file", type=Path, help="Path for the generated key")
    parser.add_argument("--overwrite", action="store_true", help="Allow replacing existing output/key files")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.text is not None:
            if not args.key_file:
                parser.error("--key-file is required when using --text")
            if args.output and args.output.resolve() == args.key_file.resolve():
                raise ValueError("Output and key paths must be different")
            if not args.overwrite:
                for target in (args.output, args.key_file):
                    if target is not None and target.exists():
                        raise FileExistsError(f"File already exists: {target}")
            else:
                for target in (args.output, args.key_file):
                    if target is not None and target.exists():
                        if target.is_dir():
                            raise IsADirectoryError(f"Output path is a directory: {target}")
                        target.unlink()
            key = generate_key()
            encrypted = encrypt_bytes(args.text.encode("utf-8"), key)
            result = base64.b64encode(encrypted).decode("ascii")
            if args.output:
                _write_text_result(args.output, result, overwrite=args.overwrite)
            save_key(args.key_file, key)
            print(f"Key saved to: {args.key_file}", file=sys.stderr)
            print("Protect this key file; anyone who obtains it can decrypt the data.", file=sys.stderr)
            if not args.output:
                print(result)
        else:
            if not args.output:
                parser.error("--output is required when using --file")
            key_path = args.key_file or Path(str(args.output) + ".key")
            if args.output.resolve() == key_path.resolve():
                raise ValueError("Output and key paths must be different")
            if args.output.resolve() == args.file.resolve() or key_path.resolve() == args.file.resolve():
                raise ValueError("Output and key paths must not be the input file")
            if args.overwrite:
                # Explicit overwrite removes only the named output paths before encryption.
                for target in (args.output, key_path):
                    if target.exists():
                        if target.is_dir():
                            raise IsADirectoryError(f"Output path is a directory: {target}")
                        target.unlink()
            result_path, saved_key = encrypt_file(args.file, args.output, key_path)
            print(f"Encrypted file: {result_path}")
            print(f"Key saved to: {saved_key}")
            print("Protect this key file and store it separately from the encrypted data.")
        return 0
    except (OSError, ValueError) as exc:
        print(f"encryptor: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
