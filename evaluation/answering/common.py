"""Small file helpers shared by the offline tools and runner."""
import hashlib
import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "work"


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def writable_path(path):
    path = Path(path).resolve()
    if not path.is_relative_to(ROOT):
        raise ValueError("Output must be inside work/")
    return path


def atomic_json(path, data):
    path = writable_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = writable_path(path.parent / (path.name + "." + uuid.uuid4().hex + ".tmp"))
    try:
        with temp.open("x", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2, allow_nan=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def read_records(path):
    """Return valid records and malformed line numbers, including a torn tail."""
    rows, malformed = [], []
    path = Path(path)
    if not path.exists():
        return rows, malformed
    with path.open("rb") as handle:
        for number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
                if not isinstance(row, dict):
                    raise ValueError("Expected an object")
                rows.append(row)
            except (ValueError, UnicodeError):
                malformed.append(number)
    return rows, malformed
