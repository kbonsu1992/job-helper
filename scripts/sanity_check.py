"""Smoke test: load config, dedupe helper, empty merge no-op. Run from repo root."""
from __future__ import annotations

import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parent.parent
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from job_apply.config import load_config, repo_root
from job_apply.dedupe import known_url_fingerprints
from job_apply.paths import resolve_project_path
from job_apply.queue_merge import merge_new_pending


def main() -> None:
    root = repo_root()
    cfg_main = root / "config" / "config.yaml"
    cfg_example = root / "config" / "config.example.yaml"
    cfg_path = cfg_main if cfg_main.is_file() else cfg_example
    if not cfg_path.is_file():
        raise FileNotFoundError(
            f"Missing {cfg_main} and {cfg_example}. "
            "Add config/config.yaml (see config.example.yaml)."
        )

    def resolve(p: str) -> Path:
        return resolve_project_path(p, root)

    cfg = load_config(cfg_path)
    queue_path = resolve(cfg["jobs"]["queue_file"])
    dedupe_path = resolve(cfg["jobs"].get("dedupe_file", "data/applied_fingerprints.json"))

    fps = known_url_fingerprints([], [], dedupe_path)
    assert isinstance(fps, set)

    r = merge_new_pending(queue_path, [], dedupe_path=dedupe_path)
    assert r.added == 0 and r.skipped == 0
    print("sanity OK")


if __name__ == "__main__":
    main()
