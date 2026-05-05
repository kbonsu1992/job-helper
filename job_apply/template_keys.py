"""
Constants shared by the resume tailor and template validation.

Changing these requires matching edits in your Word `.docx` placeholders.
"""

from __future__ import annotations

# Keys injected into the Word template (docxtpl).
DOCXTPL_RENDER_KEYS: frozenset[str] = frozenset(
    {
        "full_name",
        "contact_line",
        "professional_summary",
        "skills_line",
        "experience_body",
        "education_line",
    }
)

# Keys required from the OpenAI JSON response.
LLM_RESUME_JSON_KEYS: tuple[str, ...] = (
    "professional_summary",
    "skills_line",
    "experience_bullets",
    "education_line",
)
