"""
Resume tailoring: OpenAI JSON → docxtpl render into a new `.docx` per job.

`build_user_prompt` strips compensation from the LLM payload unless opted in.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from docxtpl import DocxTemplate
from openai import OpenAI

from job_apply.ats_keywords import extract_keywords
from job_apply.template_keys import DOCXTPL_RENDER_KEYS, LLM_RESUME_JSON_KEYS

# System instructions sent with every tailoring request (keep rules in sync with code).
SYSTEM_PROMPT = (
    "You are a resume writer for ATS systems and human reviewers.\n"
    "Rules:\n"
    "- Never invent employers, titles, dates, degrees, certifications, or metrics "
    "the user did not supply.\n"
    "- You may reorganize wording and emphasize overlap with the job description "
    "using ONLY supported facts.\n"
    "- Use clear section headings: Professional Summary, Skills, Experience, "
    "Education.\n"
    "- Prefer strong verbs and concrete outcomes where the user provided them.\n"
    "- Skills line: comma-separated technologies and domains; mirror important "
    "JD terms when they match inventory.\n"
    "- Experience: 4-8 bullets max, each one line where possible.\n"
    "- Professional Summary: 2-3 sentences, tightly matched to the role.\n"
    "- Output strictly valid JSON with keys: professional_summary, skills_line, "
    "experience_bullets (array of strings), education_line.\n"
)


def fetch_job_description_text(url: str, entry: dict[str, Any]) -> str:
    """JD text from the queue row (`description_text`); URL-only rows need you to paste."""
    if entry.get("description_text"):
        return str(entry["description_text"]).strip()
    return ""


def build_user_prompt(
    profile: dict[str, Any],
    job_description: str,
    keywords: list[str],
) -> str:
    """Serialize profile + JD for the chat completion (optionally hide pay fields)."""
    lean = dict(profile)
    include_comp = bool(lean.pop("resume_include_compensation", False))
    if not include_comp:
        lean.pop("compensation", None)
    return json.dumps(
        {
            "candidate_profile": lean,
            "job_description": job_description,
            "ats_keyword_candidates": keywords,
            "instruction": "Tailor the resume fields. Map JD language to candidate facts.",
        },
        ensure_ascii=False,
    )


def tailor_resume_json(
    client: OpenAI,
    model: str,
    profile: dict[str, Any],
    job_description: str,
) -> dict[str, Any]:
    """Call OpenAI and parse strict JSON with the resume field keys we expect."""
    keywords = extract_keywords(job_description)
    user = build_user_prompt(profile, job_description, keywords)
    resp = client.chat.completions.create(
        model=model,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user},
        ],
        temperature=0.3,
    )
    raw = resp.choices[0].message.content or "{}"
    data = json.loads(raw)
    for key in LLM_RESUME_JSON_KEYS:
        if key not in data:
            raise ValueError(f"Model output missing key: {key}")
    if not isinstance(data["experience_bullets"], list):
        raise ValueError("experience_bullets must be a list")
    return data


def slugify(s: str, max_len: int = 60) -> str:
    """Filesystem-safe fragment for output filenames."""
    s = re.sub(r"[^\w\s-]", "", s, flags=re.UNICODE).strip().lower()
    s = re.sub(r"[-\s]+", "-", s)
    return s[:max_len] or "resume"


def render_docx(
    template_path: Path,
    context: dict[str, Any],
    output_path: Path,
) -> None:
    """Fill the Word template and write `output_path`."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    missing = DOCXTPL_RENDER_KEYS - set(context)
    if missing:
        raise ValueError(f"docxtpl context missing keys: {sorted(missing)}")
    doc = DocxTemplate(str(template_path))
    doc.render(context)
    doc.save(str(output_path))


def run_tailor(
    *,
    template_path: Path,
    output_dir: Path,
    client: OpenAI,
    model: str,
    profile: dict[str, Any],
    job_description: str,
    job_label: str,
) -> Path:
    """End-to-end: LLM → context dict → docxtpl file under `output_dir`."""
    data = tailor_resume_json(client, model, profile, job_description)
    bullets = data["experience_bullets"]
    experience_body = "\n".join(f"• {b}" for b in bullets)
    bits = [
        profile.get("email"),
        profile.get("phone"),
        profile.get("city_state"),
        profile.get("linkedin"),
    ]
    contact_line = " | ".join(str(b) for b in bits if b)
    context = {
        "full_name": profile.get("full_name", ""),
        "contact_line": contact_line,
        "professional_summary": data["professional_summary"],
        "skills_line": data["skills_line"],
        "experience_body": experience_body,
        "education_line": data["education_line"],
    }
    ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    name = f"{ts}_{slugify(job_label)}.docx"
    out = output_dir / name
    render_docx(template_path, context, out)
    return out
