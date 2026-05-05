"""Pick the saved browser session JSON for a given platform (Indeed, Dice, etc.)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from job_apply.platforms import Platform


def resolve_storage_state(
    platform: Platform,
    playwright_cfg: dict[str, Any] | None,
    resolve_path: Callable[[str], Path],
) -> Path | None:
    """
    First existing file among: storage_states[platform], storage_states.default,
    then legacy `storage_state`. Returns None if no file exists on disk.
    """
    pw = playwright_cfg or {}
    states = pw.get("storage_states")
    key = platform.value

    candidates: list[str] = []
    if isinstance(states, dict):
        v = states.get(key)
        if v:
            candidates.append(str(v))
        d = states.get("default")
        if d:
            candidates.append(str(d))

    legacy = pw.get("storage_state")
    if legacy:
        candidates.append(str(legacy))

    for raw in candidates:
        p = resolve_path(raw)
        if p.is_file():
            return p
    return None
