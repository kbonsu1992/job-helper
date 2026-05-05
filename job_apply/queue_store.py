"""Persist the job queue (`jobs_queue.yaml`) and append-only JSONL audit log."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml


def load_queue(path: Path) -> dict[str, Any]:
    """Load `pending` / `applied` lists; return empty lists if the file is missing."""
    if not path.is_file():
        return {"pending": [], "applied": []}
    with path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    data.setdefault("pending", [])
    data.setdefault("applied", [])
    return data


def save_queue(path: Path, data: dict[str, Any]) -> None:
    """Write the full queue YAML back to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, sort_keys=False, allow_unicode=True)


def append_applied_log(log_path: Path, record: dict[str, Any]) -> None:
    """Append one JSON object per line (easy to stream with `jq` or scripts)."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    record = {**record, "ts_utc": datetime.now(timezone.utc).isoformat()}
    with log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
