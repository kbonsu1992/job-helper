"""
Generate a minimal `data/master_resume_template.docx` with docxtpl placeholders.

Replace styling in Word afterward; keep the `{{ ... }}` tags where you want AI-filled text.
"""
from __future__ import annotations

from pathlib import Path

from docx import Document


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    out = root / "data" / "master_resume_template.docx"
    out.parent.mkdir(parents=True, exist_ok=True)

    doc = Document()
    # Each line below is a docxtpl variable merged at apply time (see `job_apply/tailor.py`).
    doc.add_heading("{{ full_name }}", level=0)
    doc.add_paragraph("{{ contact_line }}")
    doc.add_heading("Professional Summary", level=1)
    doc.add_paragraph("{{ professional_summary }}")
    doc.add_heading("Skills", level=1)
    doc.add_paragraph("{{ skills_line }}")
    doc.add_heading("Experience", level=1)
    doc.add_paragraph("{{ experience_body }}")
    doc.add_heading("Education", level=1)
    doc.add_paragraph("{{ education_line }}")

    doc.save(str(out))
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
