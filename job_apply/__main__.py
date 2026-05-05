"""CLI entry: `python -m job_apply` runs one pipeline pass (see `pipeline.run_once`)."""

from __future__ import annotations

import argparse
from pathlib import Path

from job_apply.pipeline import run_once


def main() -> None:
    parser = argparse.ArgumentParser(description="Tailor resume and run apply flow.")
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Path to config.yaml (default: config/config.yaml)",
    )
    args = parser.parse_args()
    run_once(config_path=args.config)


if __name__ == "__main__":
    main()
