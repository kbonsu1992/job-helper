"""
Merge new job dicts into `jobs_queue.yaml` pending list without duplicating postings.

Used by Make.com / Zapier flows that drop a JSON file (see docs/MAKE_ZAPIER.md).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from job_apply.dedupe import known_url_fingerprints
from job_apply.entry_fields import entry_url
from job_apply.platforms import url_fingerprint
from job_apply.queue_store import load_queue, save_queue

_COPY_KEYS = (
    "company",
    "employer",
    "title",
    "job_title",
    "title_hint",
    "description_text",
    "platform",
)


@dataclass
class MergeResult:
    added: int
    skipped: int
    skip_reasons: list[str]


def normalize_incoming_entry(raw: Any) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None
    url = str(raw.get("url") or "").strip()
    if not url:
        return None
    out: dict[str, Any] = {"url": url}
    for k in _COPY_KEYS:
        if raw.get(k) is not None:
            out[k] = raw[k]
    return out


def merge_new_pending(
    queue_path: Path,
    new_entries: list[Any],
    *,
    dedupe_path: Path | None = None,
) -> MergeResult:
    """Append rows whose URL fingerprint is not already pending, applied, or fingerprinted."""
    queue = load_queue(queue_path)
    pending: list[dict[str, Any]] = list(queue.get("pending") or [])
    applied: list[dict[str, Any]] = list(queue.get("applied") or [])

    known = known_url_fingerprints(pending, applied, dedupe_path)
    reasons: list[str] = []
    added = 0

    for raw in new_entries:
        row = normalize_incoming_entry(raw)
        if row is None:
            reasons.append("skip_invalid_or_missing_url")
            continue
        fp = url_fingerprint(entry_url(row))
        if fp in known:
            reasons.append(f"skip_duplicate_fp:{fp}")
            continue
        known.add(fp)
        pending.append(row)
        added += 1

    queue["pending"] = pending
    queue["applied"] = applied
    save_queue(queue_path, queue)
    return MergeResult(added=added, skipped=len(reasons), skip_reasons=reasons)
