"""
Read common fields from a queue entry (`data/jobs_queue.yaml`).

Keeps dedupe, role filters, and the pipeline aligned on the same field names.
"""

from __future__ import annotations

from typing import Any


def entry_url(entry: dict[str, Any]) -> str:
    """Job posting URL (required for each pending row)."""
    return str(entry.get("url") or "").strip()


def entry_company(entry: dict[str, Any]) -> str:
    """Employer name; supports `company` or `employer` in YAML."""
    return str(entry.get("company") or entry.get("employer") or "").strip()


def entry_title(entry: dict[str, Any]) -> str:
    """
    Primary title for dedupe / filenames: first non-empty value among hint, title, job_title.

    `title_hint` may be a string or a list of strings (e.g. alternate titles); the first
    non-empty list item is used when hint is a list.
    """
    for key in ("title_hint", "title", "job_title"):
        v = entry.get(key)
        if not v:
            continue
        if isinstance(v, (list, tuple)):
            for item in v:
                s = str(item).strip()
                if s:
                    return s
            continue
        s = str(v).strip()
        if s:
            return s
    return ""


def entry_title_blob(entry: dict[str, Any]) -> str:
    """All title-like values flattened into one string for role-filter substring checks."""
    parts: list[str] = []
    for key in ("title_hint", "title", "job_title"):
        v = entry.get(key)
        if not v:
            continue
        if isinstance(v, (list, tuple)):
            parts.extend(str(x).strip() for x in v if str(x).strip())
        else:
            parts.append(str(v).strip())
    return " ".join(parts)


def entry_label(entry: dict[str, Any], url: str, max_len: int = 120) -> str:
    """Short label for output filenames and logs."""
    base = entry_title(entry) or entry_company(entry) or url
    return base[:max_len]
