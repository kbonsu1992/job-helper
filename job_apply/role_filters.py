"""
Optional keyword gate: only process jobs whose title/JD mention target roles.

Configured under `jobs.role_filters` in config YAML.
"""

from __future__ import annotations

from typing import Any

from job_apply.entry_fields import entry_company, entry_title_blob


def _haystack(entry: dict[str, Any], job_description: str) -> str:
    """Text blob we search for configured role keywords (case-insensitive)."""
    return " \n ".join(
        [
            entry_title_blob(entry),
            entry_company(entry),
            job_description or "",
        ]
    )


def normalize_keywords(keywords: list[str] | None) -> list[str]:
    """Strip and lowercase user-configured phrases."""
    if not keywords:
        return []
    return [k.strip().lower() for k in keywords if k and str(k).strip()]


def matches_role_filters(
    entry: dict[str, Any],
    job_description: str,
    keywords: list[str] | None,
) -> tuple[bool, str | None]:
    """
    If keywords is empty, all jobs pass.
    Otherwise at least one keyword must appear as a substring (case-insensitive)
    in title fields or job description.
    """
    kws = normalize_keywords(keywords)
    if not kws:
        return True, None

    text = _haystack(entry, job_description).lower()
    if not text.strip():
        return False, "no_title_or_description_for_filter"

    for kw in kws:
        if kw in text:
            return True, None

    return False, "no_role_keyword_match"


def load_filter_keywords(jobs_cfg: dict[str, Any] | None) -> list[str]:
    """Read `title_or_description_contains` from the jobs section of config."""
    if not jobs_cfg:
        return []
    rf = jobs_cfg.get("role_filters") or {}
    raw = rf.get("title_or_description_contains")
    if not raw:
        return []
    if isinstance(raw, str):
        return [raw]
    if isinstance(raw, list):
        return [str(x) for x in raw]
    return []
