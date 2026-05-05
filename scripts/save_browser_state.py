"""
Save Playwright storage state after you log in manually (cookies for automated runs).

Run once per site; output paths should match `playwright.storage_states` in config.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

# Signed-in landing pages; sites redirect to login if the session is empty.
DEFAULT_TARGETS = {
    "indeed": (
        "https://ca.indeed.com/?from=gnav-jobsearch--indeedmobile",
        "data/browser_state_indeed.json",
    ),
    "dice": ("https://www.dice.com/home-feed", "data/browser_state_dice.json"),
    "linkedin": ("https://www.linkedin.com/feed/", "data/browser_state_linkedin.json"),
}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Save Playwright storage state after manual login.",
    )
    parser.add_argument(
        "--platform",
        choices=sorted(DEFAULT_TARGETS.keys()),
        help="Use default login URL and output path for this platform",
    )
    parser.add_argument("--url", help="Page to open for login (overrides --platform URL)")
    parser.add_argument(
        "--out",
        help="Output JSON path relative to repo root (overrides --platform default)",
    )
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    # Resolve target URL and output path from flags.
    if args.url and args.out:
        target_url = args.url
        out = root / args.out
    elif args.platform:
        u, rel = DEFAULT_TARGETS[args.platform]
        target_url = args.url or u
        out = root / (args.out or rel)
    else:
        target_url = args.url or "https://ca.indeed.com/?from=gnav-jobsearch--indeedmobile"
        out = root / (args.out or "data/browser_state.json")

    out.parent.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()
        page.goto(target_url, wait_until="domcontentloaded", timeout=120_000)
        input("Finish logging in in the browser, then press Enter here to save session state… ")
        context.storage_state(path=str(out))
        context.close()
        browser.close()
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
