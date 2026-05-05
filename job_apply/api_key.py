"""Resolve OpenAI API key from an optional key file, then from the environment."""

from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path
from typing import Any


def _parse_key_file(path: Path) -> str:
    """
    First non-empty, non-comment line wins.
    Accepts either a raw `sk-...` line or `OPENAI_API_KEY=sk-...`.
    """
    text = path.read_text(encoding="utf-8")
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.upper().startswith("OPENAI_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
        return line
    return ""


def read_openai_api_key(
    cfg: dict[str, Any],
    resolve: Callable[[str], Path],
) -> str:
    """
    If `openai.api_key_file` is set and the file exists, read the key from there.
    Otherwise use `os.environ[openai.api_key_env]` (after dotenv load).
    """
    oai = cfg.get("openai") or {}
    key_file = oai.get("api_key_file")
    if key_file:
        path = resolve(str(key_file))
        if path.is_file():
            key = _parse_key_file(path)
            if key:
                return key
    env_name = str(oai.get("api_key_env") or "OPENAI_API_KEY")
    return (os.environ.get(env_name) or "").strip()
