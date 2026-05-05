"""
Playwright apply flow: open job URL, click Apply heuristics, fill basics, upload resume.

Selectors are best-effort per site; extend `_try_platform_apply` for your ATS quirks.
"""

from __future__ import annotations

import logging
import re
import time
from pathlib import Path
from typing import Any

from playwright.sync_api import Browser, Page, sync_playwright

from job_apply.platforms import Platform

logger = logging.getLogger(__name__)


def _try_platform_apply(page: Page, platform: Platform) -> None:
    """Try site-specific selectors until one click succeeds (no throw on total miss)."""
    strategies: dict[Platform, list[tuple[str, str]]] = {
        Platform.INDEED: [
            ("Indeed data-testid", '[data-testid="indeedApplyButton"]'),
            ("Apply now", 'a:has-text("Apply now")'),
            ("Quick apply", 'button:has-text("Quick apply")'),
        ],
        Platform.DICE: [
            ("Apply button", 'button:has-text("Apply")'),
            ("Apply link", 'a:has-text("Apply")'),
            ("Easy apply", 'button:has-text("Easy apply")'),
        ],
        Platform.LINKEDIN: [
            ("Easy Apply", 'button:has-text("Easy Apply")'),
            ("Apply", 'button.jobs-apply-button'),
            ("aria Apply", 'button[aria-label*="Apply"]'),
        ],
        Platform.GENERIC: [
            ("Apply now", 'a:has-text("Apply now")'),
            ("Apply", 'button:has-text("Apply")'),
            ("Easy Apply", 'button:has-text("Easy Apply")'),
            ("External apply", 'a:has-text("Apply on company site")'),
        ],
    }
    for name, sel in strategies.get(platform, strategies[Platform.GENERIC]):
        try:
            page.locator(sel).first.click(timeout=8_000)
            logger.debug("Clicked apply strategy %s (%s)", name, sel)
            return
        except Exception:
            logger.debug("Apply strategy %s failed", name)


def _try_fill_first_selector(
    page: Page,
    selectors: tuple[str, ...],
    value: str,
    *,
    timeout_ms: int = 3_000,
) -> bool:
    """Fill the first matching visible control; used for name/email/phone."""
    if not str(value).strip():
        return False
    for sel in selectors:
        try:
            page.locator(sel).first.fill(str(value), timeout=timeout_ms)
            return True
        except Exception:
            continue
    return False


def _fill_common_fields(page: Page, profile: dict[str, Any]) -> None:
    """Best-effort contact fields on generic ATS forms."""
    _try_fill_first_selector(
        page,
        ('input[name="name"]', "#input-name", 'input[autocomplete="name"]'),
        str(profile.get("full_name", "")),
    )
    _try_fill_first_selector(
        page,
        ('input[type="email"]', 'input[name="email"]', "#input-email"),
        str(profile.get("email", "")),
    )
    _try_fill_first_selector(
        page,
        ('input[type="tel"]', 'input[name="phone"]', "#input-phone"),
        str(profile.get("phone", "")),
    )


def _compensation_values(profile: dict[str, Any]) -> tuple[str, str, str]:
    """Return (hourly_range, yearly_range, combined_line) from profile YAML."""
    comp = profile.get("compensation")
    if not isinstance(comp, dict):
        return "", "", ""
    hourly = str(comp.get("contract_hourly_range") or "").strip()
    yearly = str(comp.get("salary_yearly_range") or "").strip()
    combined = str(comp.get("combined_free_text") or "").strip()
    if not combined and (hourly or yearly):
        parts = []
        if hourly:
            parts.append(f"Contract: {hourly}")
        if yearly:
            parts.append(f"Full-time: {yearly}")
        combined = ". ".join(parts) + ("." if parts else "")
    return hourly, yearly, combined


def _try_fill_labeled(page: Page, pattern: str, value: str) -> None:
    """Match accessible label or placeholder text with a regex."""
    if not value:
        return
    rx = re.compile(pattern, re.I)
    for getter in (page.get_by_label, page.get_by_placeholder):
        try:
            loc = getter(rx).first
            if loc.count() > 0:
                loc.fill(value, timeout=2_500)
                return
        except Exception:
            continue


def _fill_compensation_fields(page: Page, profile: dict[str, Any]) -> None:
    """Try common salary / rate fields when the posting asks for expectations."""
    hourly, yearly, combined = _compensation_values(profile)
    if not (hourly or yearly or combined):
        return

    generic = combined or f"{hourly}; {yearly}".strip("; ")

    for pat in (
        r"hourly|per hour|contract.*rate|bill rate|1099",
        r"hour",
    ):
        _try_fill_labeled(page, pat, hourly or generic)
    for pat in (
        r"annual|yearly|base salary|expected salary|salary range|target salary",
        r"salary",
    ):
        _try_fill_labeled(page, pat, yearly or generic)

    for pat in (
        r"compensation|desired pay|pay expectation|expected pay|rate|remuneration",
        r"what.*pay|pay.*expect",
    ):
        _try_fill_labeled(page, pat, generic)

    # Fallback: HTML name/id substring heuristics (many ATS frameworks).
    name_hints = (
        "salary",
        "compensation",
        "desiredPay",
        "expectedPay",
        "payExpectation",
        "hourlyRate",
        "billRate",
        "targetSalary",
        "baseSalary",
    )
    for hint in name_hints:
        h_low = hint.lower()
        for sel in (
            f'input[name*="{hint}"]',
            f'input[name*="{h_low}"]',
            f'input[id*="{hint}"]',
            f'input[id*="{h_low}"]',
            f'textarea[name*="{h_low}"]',
        ):
            try:
                loc = page.locator(sel).first
                if loc.count() > 0:
                    loc.fill(generic, timeout=2_000)
                    return
            except Exception:
                continue


def _upload_resume(page: Page, resume_path: Path) -> None:
    """Attach the tailored `.docx` via `<input type=file>` or a file chooser dialog."""
    path = str(resume_path.resolve())
    try:
        page.locator('input[type="file"]').first.set_input_files(path, timeout=8_000)
        return
    except Exception:
        logger.debug("Direct file input upload failed")
    try:
        with page.expect_file_chooser(timeout=8_000) as fc_info:
            page.get_by_role("button", name="Attach").click(timeout=5_000)
        fc_info.value.set_files(path)
    except Exception:
        logger.debug("File chooser upload failed")


def _try_finalize(page: Page, dry_run: bool) -> None:
    """If not dry-run, click the first matching submit-style button we recognize."""
    if dry_run:
        return
    labels = (
        "Submit application",
        "Submit your application",
        "Apply",
        "Continue",
        "Next",
    )
    for label in labels:
        try:
            page.get_by_role("button", name=label).first.click(timeout=5_000)
            return
        except Exception:
            continue
    try:
        page.locator('button:has-text("Submit")').first.click(timeout=5_000)
    except Exception:
        logger.debug("Finalize submit click failed")


def apply_with_playwright(
    *,
    job_url: str,
    resume_path: Path,
    profile: dict[str, Any],
    platform: Platform,
    headless: bool,
    storage_state: Path | None,
    slow_mo_ms: int,
    dry_run: bool,
) -> None:
    """
    Opens the posting and runs platform-aware apply/upload heuristics.
    Extend selectors in _try_platform_apply for ATS variations.
    """
    with sync_playwright() as p:
        browser: Browser = p.chromium.launch(headless=headless, slow_mo=slow_mo_ms)
        ctx_args: dict[str, Any] = {}
        if storage_state and storage_state.is_file():
            ctx_args["storage_state"] = str(storage_state)
        context = browser.new_context(**ctx_args)
        page = context.new_page()
        try:
            page.goto(job_url, wait_until="domcontentloaded", timeout=120_000)
            _try_platform_apply(page, platform)
            time.sleep(0.6)  # Let client-side modals render after Apply click.
            _fill_common_fields(page, profile)
            _fill_compensation_fields(page, profile)
            _upload_resume(page, resume_path)
            time.sleep(0.5)
            _try_finalize(page, dry_run=dry_run)
        finally:
            context.close()
            browser.close()
