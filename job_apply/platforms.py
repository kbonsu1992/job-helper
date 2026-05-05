"""
Detect job board from URL and build stable fingerprints for dedupe.

`url_fingerprint` prefers platform IDs (e.g. Indeed `jk`) over raw URLs.
"""

from __future__ import annotations

import re
from enum import Enum
from urllib.parse import parse_qs, urlparse


class Platform(str, Enum):
    """Which apply heuristics / browser storage bucket to use."""

    INDEED = "indeed"
    DICE = "dice"
    LINKEDIN = "linkedin"
    GENERIC = "generic"


def detect_platform(url: str, hint: str | None = None) -> Platform:
    """Use explicit `platform` from YAML when valid; else infer from hostname."""
    if hint:
        h = hint.strip().lower()
        try:
            return Platform(h)
        except ValueError:
            pass
    host = urlparse(url).netloc.lower()
    if "indeed." in host or host.endswith("indeed.com"):
        return Platform.INDEED
    if "dice.com" in host:
        return Platform.DICE
    if "linkedin.com" in host:
        return Platform.LINKEDIN
    return Platform.GENERIC


def url_fingerprint(url: str) -> str:
    """
    Stable key per posting for dedupe. Prefers platform IDs over raw URLs when possible.
    """
    raw = url.strip()
    p = urlparse(raw)
    host = p.netloc.lower().removeprefix("www.")
    path = p.path.rstrip("/")
    qs = parse_qs(p.query)

    if "indeed." in host or host.endswith("indeed.com"):
        jk = (qs.get("jk") or [None])[0]
        if jk:
            return f"indeed:{jk.strip()}"
        m = re.search(r"[?&]jk=([^&]+)", raw)
        if m:
            return f"indeed:{m.group(1)}"
        return f"indeed:url:{canonical_url(url)}"

    if "dice.com" in host:
        parts = [seg for seg in path.split("/") if seg]
        if parts:
            return f"dice:path:{parts[-1]}"
        return f"dice:url:{canonical_url(url)}"

    if "linkedin.com" in host:
        m = re.search(r"/jobs/view/(\d+)", raw)
        if m:
            return f"linkedin:view:{m.group(1)}"
        jid = (qs.get("currentJobId") or [None])[0]
        if jid:
            return f"linkedin:id:{jid}"
        return f"linkedin:url:{canonical_url(url)}"

    return f"generic:url:{canonical_url(url)}"


# Query params stripped when building a canonical URL (tracking / attribution).
_TRACKING_KEYS = frozenset(
    k.lower()
    for k in (
        "utm_source",
        "utm_medium",
        "utm_campaign",
        "utm_content",
        "utm_term",
        "gclid",
        "fbclid",
        "msclkid",
        "refId",
        "trk",
        "mc_id",
        "src",
        "sc_o",
        "sc_o_pos",
        "spm",
        # Indeed job-search / mobile nav attribution
        "from",
    )
)


def canonical_url(url: str) -> str:
    """Same path and meaningful query keys, without common tracking parameters."""
    p = urlparse(url.strip())
    pairs = []
    for k, vals in sorted(parse_qs(p.query).items()):
        if k.lower() in _TRACKING_KEYS:
            continue
        for v in vals:
            pairs.append((k, v))
    q = "&".join(f"{k}={v}" for k, v in pairs) if pairs else ""
    netloc = p.netloc.lower()
    scheme = (p.scheme or "https").lower()
    path = p.path or "/"
    return f"{scheme}://{netloc}{path}" + (f"?{q}" if q else "")
