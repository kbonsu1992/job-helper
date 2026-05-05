"""
Merge job JSON from a file or stdin into data/jobs_queue.yaml (pending list).

Intended flow: Make.com / Zapier (or a script) writes a JSON array of jobs; you run:

  python scripts/merge_incoming_queue.py data/incoming_jobs.json

Then run: python -m job_apply

See docs/MAKE_ZAPIER.md for automation ideas.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from job_apply.config import load_config, repo_root
from job_apply.paths import resolve_project_path
from job_apply.queue_merge import merge_new_pending


def _load_json_payload(path: Path | None) -> list:
    if path:
        text = path.read_text(encoding="utf-8")
    else:
        text = sys.stdin.read()
    data = json.loads(text)
    if isinstance(data, dict) and "jobs" in data:
        data = data["jobs"]
    if not isinstance(data, list):
        raise SystemExit("JSON must be an array of job objects, or {\"jobs\": [...]}")
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description="Merge job JSON into jobs_queue.yaml pending.")
    parser.add_argument(
        "json_file",
        nargs="?",
        help="Path to JSON file (omit to read stdin)",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="config.yaml path (default: config/config.yaml)",
    )
    args = parser.parse_args()

    root = repo_root()
    cfg = load_config(args.config)

    def resolve(p: str) -> Path:
        return resolve_project_path(p, root)

    queue_path = resolve(cfg["jobs"]["queue_file"])
    dedupe_path = resolve(cfg["jobs"].get("dedupe_file", "data/applied_fingerprints.json"))

    src = Path(args.json_file) if args.json_file else None
    if src and not src.is_absolute():
        src = root / src
    payload = _load_json_payload(src)

    result = merge_new_pending(queue_path, payload, dedupe_path=dedupe_path)
    print(f"Merged into {queue_path}: added={result.added} skipped={result.skipped}")
    if result.skip_reasons and len(result.skip_reasons) <= 20:
        for r in result.skip_reasons:
            print(" ", r)


if __name__ == "__main__":
    main()
