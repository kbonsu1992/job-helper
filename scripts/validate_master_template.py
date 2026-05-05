"""
Smoke-test your master `.docx`: render with dummy values for every docxtpl key.

Run from repo root; we add the project root to `sys.path` so `job_apply` imports work.
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

from docxtpl import DocxTemplate


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))

    from job_apply.template_keys import DOCXTPL_RENDER_KEYS

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "template",
        nargs="?",
        default="data/master_resume_template.docx",
        help="Path to .docx relative to repo root (default: data/master_resume_template.docx)",
    )
    args = parser.parse_args()

    path = root / args.template if not Path(args.template).is_absolute() else Path(args.template)
    if not path.is_file():
        raise SystemExit(f"Not found: {path}")

    ctx = {k: f"[{k}]" for k in sorted(DOCXTPL_RENDER_KEYS)}
    doc = DocxTemplate(str(path))
    doc.render(ctx)
    out = Path(tempfile.mkdtemp()) / "validate_render.docx"
    doc.save(str(out))
    print(f"OK — template renders. Sample output: {out}")


if __name__ == "__main__":
    main()
