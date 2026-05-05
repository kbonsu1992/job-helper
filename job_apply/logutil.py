"""One-shot logging setup for CLI runs (honours `LOG_LEVEL`, skips if already configured)."""

from __future__ import annotations

import logging
import os


def configure_logging() -> None:
    """Call once at process start; safe to call again (no-op if handlers exist)."""
    if logging.getLogger().handlers:
        return
    level_name = os.environ.get("LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
