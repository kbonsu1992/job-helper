"""
Duplicate detection: URL fingerprint plus optional company+title hash.

Persisted in `applied_fingerprints.json`; updated only after a non-dry-run apply.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from job_apply.entry_fields import entry_company, entry_title, entry_url
from job_apply.platforms import url_fingerprint


def normalize_text(s: str) -> str:
    """Lowercase single-spaced string for stable hashing."""
    return " ".join((s or "").lower().split())


def content_fingerprint(company: str, title: str) -> str | None:
    """Cross-posting duplicate heuristic: same normalized company + job title."""
    c = normalize_text(company)
    t = normalize_text(title)
    if len(c) < 2 or len(t) < 4:
        return None
    h = hashlib.sha256(f"{c}|{t}".encode()).hexdigest()
    return f"content:{h}"


def known_url_fingerprints(
    pending: list[dict[str, Any]],
    applied: list[dict[str, Any]],
    dedupe_path: Path | None,
) -> set[str]:
    """URL fingerprints already in the queue or recorded as applied (for merge / guards)."""
    fps: set[str] = set()
    for row in pending + applied:
        u = entry_url(row)
        if u:
            fps.add(url_fingerprint(u))
    if dedupe_path and dedupe_path.is_file():
        fps |= load_fingerprint_store(dedupe_path)["urls"]
    return fps


def load_fingerprint_store(path: Path) -> dict[str, set[str]]:
    """In-memory sets loaded from JSON on disk (empty store if missing)."""
    if not path.is_file():
        return {"urls": set(), "content": set()}
    with path.open(encoding="utf-8") as f:
        data = json.load(f)
    return {
        "urls": set(data.get("urls") or []),
        "content": set(data.get("content") or []),
    }


def save_fingerprint_store(path: Path, store: dict[str, set[str]]) -> None:
    """Persist sorted lists so diffs in git are readable."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "urls": sorted(store["urls"]),
        "content": sorted(store["content"]),
    }
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=0, sort_keys=True)


def is_duplicate(
    url: str,
    entry: dict[str, Any],
    store: dict[str, set[str]],
) -> tuple[bool, str | None]:
    """Returns (should_skip, reason_code) for logging."""
    uf = url_fingerprint(url)
    if uf in store["urls"]:
        return True, f"duplicate_url_fp:{uf}"

    cf = content_fingerprint(entry_company(entry), entry_title(entry))
    if cf and cf in store["content"]:
        return True, f"duplicate_content_fp:{cf}"
    return False, None


def record_application(store: dict[str, set[str]], url: str, entry: dict[str, Any]) -> None:
    """Call after a successful real apply to remember this posting."""
    store["urls"].add(url_fingerprint(url))
    cf = content_fingerprint(entry_company(entry), entry_title(entry))
    if cf:
        store["content"].add(cf)
