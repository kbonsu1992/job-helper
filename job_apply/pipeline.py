"""
Orchestrate one run: load queue → filter → tailor resume → Playwright apply → save state.

Entry point: `run_once()` from `python -m job_apply` or a scheduler.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from openai import OpenAI

from job_apply.api_key import read_openai_api_key
from job_apply.apply_playwright import apply_with_playwright
from job_apply.config import load_config, repo_root
from job_apply.dedupe import (
    is_duplicate,
    load_fingerprint_store,
    record_application,
    save_fingerprint_store,
)
from job_apply.entry_fields import entry_label, entry_url
from job_apply.logutil import configure_logging
from job_apply.paths import resolve_project_path
from job_apply.platforms import detect_platform
from job_apply.playwright_settings import resolve_storage_state
from job_apply.queue_store import append_applied_log, load_queue, save_queue
from job_apply.role_filters import load_filter_keywords, matches_role_filters
from job_apply.tailor import fetch_job_description_text, run_tailor

logger = logging.getLogger(__name__)


def load_profile(path: Path) -> dict[str, Any]:
    """Load `data/profile.yaml` (candidate facts for the LLM and forms)."""
    with path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise ValueError("Profile YAML must be a mapping")
    return data


def _audit(log_path: Path, **fields: Any) -> None:
    """Append one structured line to `applied_log.jsonl`."""
    append_applied_log(log_path, fields)


def run_once(config_path: Path | None = None) -> None:
    """Process up to `max_per_run` jobs from the front of the pending queue."""
    configure_logging()
    load_dotenv()
    root = repo_root()

    def resolve(p: str) -> Path:
        return resolve_project_path(p, root)

    cfg = load_config(config_path)

    # --- API client (optional key file in config, else env / .env) ---
    api_key = read_openai_api_key(cfg, resolve)
    if not api_key:
        api_env = cfg["openai"]["api_key_env"]
        raise RuntimeError(
            f"Missing OpenAI API key: set {api_env} in the environment or .env, "
            "or set openai.api_key_file to a readable text file (see config.example.yaml)."
        )

    template = resolve(cfg["paths"]["master_template"])
    if not template.is_file():
        raise FileNotFoundError(
            f"Missing template {template}. Run: python scripts/create_template.py"
        )

    profile = load_profile(resolve(cfg["paths"]["profile"]))
    output_dir = resolve(cfg["paths"]["output_dir"])
    queue_path = resolve(cfg["jobs"]["queue_file"])
    log_path = resolve(cfg["jobs"]["applied_log"])
    dedupe_path = resolve(cfg["jobs"].get("dedupe_file", "data/applied_fingerprints.json"))

    jobs_cfg = cfg["jobs"]
    max_n = int(jobs_cfg.get("max_per_run", 3))
    role_keywords = load_filter_keywords(jobs_cfg)
    queue = load_queue(queue_path)
    pending: list[dict[str, Any]] = list(queue.get("pending") or [])
    applied: list[dict[str, Any]] = list(queue.get("applied") or [])

    if not pending:
        logger.info("No pending jobs in %s", queue_path)
        return

    fingerprint_store = load_fingerprint_store(dedupe_path)

    client = OpenAI(api_key=api_key)
    model = cfg["openai"]["model"]

    pw = cfg.get("playwright") or {}
    headless = bool(pw.get("headless", True))
    slow_mo = int(pw.get("slow_mo_ms", 0))
    dry_run = bool(pw.get("dry_run", True))

    processed = 0
    remaining: list[dict[str, Any]] = []

    for entry in pending:
        url = entry_url(entry)
        if not url:
            remaining.append(entry)
            continue

        platform = detect_platform(url, entry.get("platform"))

        # --- Dedupe (URL or company+title) ---
        dup, dup_reason = is_duplicate(url, entry, fingerprint_store)
        if dup:
            _audit(
                log_path,
                url=url,
                platform=platform.value,
                status="skipped_duplicate",
                reason=dup_reason,
            )
            continue

        jd = fetch_job_description_text(url, entry)
        if not jd.strip():
            _audit(
                log_path,
                url=url,
                platform=platform.value,
                status="skipped_missing_description",
                reason="description_text empty; paste full JD under this queue entry.",
            )
            remaining.append(entry)  # keep in queue after you add description_text
            continue

        # --- Optional role keyword filter ---
        ok_role, filter_reason = matches_role_filters(entry, jd, role_keywords)
        if not ok_role:
            _audit(
                log_path,
                url=url,
                platform=platform.value,
                status="skipped_role_filter",
                reason=filter_reason,
                keywords=role_keywords,
            )
            continue

        # --- Respect per-run cap; leave overflow in pending ---
        if processed >= max_n:
            remaining.append(entry)
            continue

        label = entry_label(entry, url)
        try:
            resume_out = run_tailor(
                template_path=template,
                output_dir=output_dir,
                client=client,
                model=model,
                profile=profile,
                job_description=jd,
                job_label=label,
            )
            storage_state_path = resolve_storage_state(platform, pw, resolve)
            apply_with_playwright(
                job_url=url,
                resume_path=resume_out,
                profile=profile,
                platform=platform,
                headless=headless,
                storage_state=storage_state_path,
                slow_mo_ms=slow_mo,
                dry_run=dry_run,
            )
        except Exception as exc:
            # Keep the job in pending so a later run can retry after you fix data/network.
            logger.exception("Failed job pipeline url=%s platform=%s", url, platform.value)
            _audit(
                log_path,
                url=url,
                platform=platform.value,
                status="error",
                dry_run=dry_run,
                error=str(exc)[:2_000],
            )
            remaining.append(entry)
            continue

        # Remember successful real applies only (dry-run does not burn dedupe slots).
        if not dry_run:
            record_application(fingerprint_store, url, entry)
            save_fingerprint_store(dedupe_path, fingerprint_store)

        _audit(
            log_path,
            url=url,
            platform=platform.value,
            resume_path=str(resume_out),
            dry_run=dry_run,
            status="applied",
        )
        applied.append(
            {
                **entry,
                "platform": platform.value,
                "resume_path": str(resume_out),
                "dry_run": dry_run,
            }
        )
        processed += 1
        logger.info("Applied (%s) %s", platform.value, url)

    queue["pending"] = remaining
    queue["applied"] = applied
    save_queue(queue_path, queue)
