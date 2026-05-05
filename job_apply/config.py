"""Load and validate `config/config.yaml`; expose repo root for path resolution."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

_DEFAULT_CONFIG = Path("config/config.yaml")


def _require_keys(obj: dict[str, Any], keys: tuple[str, ...], where: str) -> None:
    """Fail fast if a nested mapping is missing required keys."""
    missing = [k for k in keys if k not in obj]
    if missing:
        raise ValueError(f"{where}: missing required key(s): {', '.join(missing)}")


def _validate_config(cfg: dict[str, Any]) -> None:
    """Ensure the YAML has the sections this app expects."""
    _require_keys(cfg, ("openai", "paths", "jobs"), "config root")
    _require_keys(cfg["openai"], ("api_key_env", "model"), "openai")
    _require_keys(
        cfg["paths"],
        ("master_template", "output_dir", "profile"),
        "paths",
    )
    _require_keys(
        cfg["jobs"],
        ("max_per_run", "queue_file", "applied_log"),
        "jobs",
    )


def load_config(path: Path | None = None) -> dict[str, Any]:
    """Parse config YAML and validate structure. `path` defaults to `config/config.yaml`."""
    cfg_path = path or _DEFAULT_CONFIG
    if not cfg_path.is_file():
        raise FileNotFoundError(
            f"Missing {cfg_path}. Copy config/config.example.yaml to config/config.yaml."
        )
    with cfg_path.open(encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise ValueError("Config must be a YAML mapping at the top level.")
    _validate_config(raw)
    return raw


def repo_root() -> Path:
    """Project root (parent of the `job_apply` package)."""
    return Path(__file__).resolve().parent.parent
