"""Resolve config paths: absolute paths pass through; relative paths join the repo root."""

from __future__ import annotations

from pathlib import Path


def resolve_project_path(path_str: str, root: Path) -> Path:
    """Turn a config path string into a concrete `Path` for this machine."""
    p = Path(path_str)
    return p if p.is_absolute() else (root / p)
