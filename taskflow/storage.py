"""File storage (Phase 2): JSON as the primary store, CSV for import / export.

Writes are atomic (temp file + replace) so a crash can never leave a half-written data file.
"""
from __future__ import annotations

import csv
import json
import os
import shutil
from pathlib import Path

from .exceptions import StorageError
from .models import FIELDS


class JsonStorage:
    def __init__(self, path):
        self.path = Path(path)

    def load(self) -> list[dict]:
        if not self.path.exists():
            return []                                   # first run: empty store
        try:
            data = json.loads(self.path.read_text(encoding="utf-8") or "[]")
        except json.JSONDecodeError as exc:
            backup = self.path.with_suffix(".corrupt.json")
            shutil.copy(self.path, backup)
            raise StorageError(f"{self.path.name} is not valid JSON ({exc.msg}, line {exc.lineno}). "
                               f"A backup was saved as {backup.name}.") from exc
        except OSError as exc:
            raise StorageError(f"Cannot read {self.path}: {exc}") from exc
        if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
            raise StorageError(f"{self.path.name} must contain a list of task objects")
        return data

    def save(self, records: list[dict]) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(records, indent=2), encoding="utf-8")
            os.replace(tmp, self.path)
        except OSError as exc:
            raise StorageError(f"Cannot write {self.path}: {exc}") from exc


def export_csv(records: list[dict], path) -> Path:
    path = Path(path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=FIELDS)
            w.writeheader()
            w.writerows({k: r.get(k) for k in FIELDS} for r in records)
    except OSError as exc:
        raise StorageError(f"Cannot write {path}: {exc}") from exc
    return path


def import_csv(path) -> list[dict]:
    path = Path(path)
    if not path.exists():
        raise StorageError(f"CSV file not found: {path}")
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        missing = {"id", "title", "category", "due_date"} - set(reader.fieldnames or [])
        if missing:
            raise StorageError(f"CSV is missing required columns: {sorted(missing)}")
        return [{k: (v if v != "" else None) for k, v in row.items() if k in FIELDS} for row in reader]
