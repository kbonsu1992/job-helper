"""
Cheap keyword extraction from a job description for LLM context (ATS hints).

Not a full NLP pipeline: token counts minus a small stopword list.
"""

from __future__ import annotations

import re
from collections import Counter


def extract_keywords(job_description: str, top_n: int = 25) -> list[str]:
    """Return the most frequent non-trivial tokens (for resume tailoring hints)."""
    text = job_description.lower()
    text = re.sub(r"[^a-z0-9+#./\s-]", " ", text)
    tokens = [t for t in text.split() if len(t) >= 3]
    # Common English / JD boilerplate — trimmed from the signal.
    stop = {
        "and",
        "the",
        "for",
        "with",
        "you",
        "our",
        "are",
        "will",
        "this",
        "that",
        "from",
        "your",
        "have",
        "has",
        "not",
        "all",
        "any",
        "can",
        "may",
        "but",
        "was",
        "were",
        "been",
        "being",
        "such",
        "into",
        "more",
        "than",
        "also",
        "what",
        "when",
        "where",
        "which",
        "while",
        "who",
        "how",
        "about",
        "after",
        "before",
        "each",
        "other",
        "some",
        "their",
        "them",
        "they",
        "must",
        "should",
        "could",
        "would",
        "years",
        "year",
        "team",
        "work",
        "role",
        "job",
        "position",
        "company",
        "including",
        "strong",
        "excellent",
        "preferred",
        "required",
        "ability",
        "skills",
        "experience",
        "responsibilities",
        "requirements",
        "overview",
        "description",
    }
    filtered = [t for t in tokens if t not in stop and not t.isdigit()]
    counts = Counter(filtered)
    return [w for w, _ in counts.most_common(top_n)]
