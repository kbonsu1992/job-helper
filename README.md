# Auto job apply

Tailors a **Word** resume to each job description (OpenAI + docxtpl), optionally fills apply forms with **Playwright**, and can run on a **schedule**. Supports **Indeed**, **Dice**, **LinkedIn**, and generic ATS pages.

This repo does **not** scrape job boards or read your email. You supply each posting’s **URL** and **job description text** in the queue (paste in YAML), or send JSON from **Make.com / Zapier** and merge it in.

**Run on Windows, MacBook, or use the GitHub repo:** [docs/HOW_TO_RUN.md](docs/HOW_TO_RUN.md).

**Make.com / Zapier → queue:** [docs/MAKE_ZAPIER.md](docs/MAKE_ZAPIER.md) and `scripts/merge_incoming_queue.py`.

---

## How to start auto-applying (first time)

Do these **in order** from the **repository root** (so `config/` and `job_apply/` resolve correctly).

1. **Python 3.10+** and a virtualenv:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   playwright install chromium
   ```

2. **Config & profile** (local files; do not commit secrets):

   ```powershell
   copy config\config.example.yaml config\config.yaml
   copy data\profile.example.yaml data\profile.yaml
   ```

   Edit **`data/profile.yaml`** with your real contact info, experience text, skills, and optional **`compensation`** ranges.

3. **OpenAI API key** — any one of:

   - Environment variable **`OPENAI_API_KEY`** (name is configurable via `openai.api_key_env` in `config/config.yaml`), and/or  
   - A **`.env`** file in the repo root with that variable, and/or  
   - **`openai.api_key_file`** in `config/config.yaml`: path to a text file (ideally outside git). First non-comment line, or a line like `OPENAI_API_KEY=sk-...`.

4. **Master resume (`.docx`)** — set **`paths.master_template`** in `config/config.yaml` to your file. That document must include the docxtpl placeholders:

   `{{ full_name }}`, `{{ contact_line }}`, `{{ professional_summary }}`, `{{ skills_line }}`, `{{ experience_body }}`, `{{ education_line }}`

   Either add them to your existing resume in Word, or generate a starter with `python scripts/create_template.py` and then restyle.

   Validate:

   ```powershell
   python scripts/validate_master_template.py "path\to\your\master.docx"
   ```

5. **Browser logins (once per site)** — saves cookies for Playwright:

   ```powershell
   python scripts/save_browser_state.py --platform indeed
   python scripts/save_browser_state.py --platform dice
   python scripts/save_browser_state.py --platform linkedin
   ```

   Paths must match **`playwright.storage_states`** in `config/config.yaml`.

6. **Job queue** — edit **`data/jobs_queue.yaml`** (path configurable as **`jobs.queue_file`**). Under **`pending`**, use **single job posting URLs** (e.g. Indeed `viewjob?jk=...`), not search or home pages. Example:

   ```yaml
   pending:
     - url: "https://www.indeed.com/viewjob?jk=..."
       company: "Example Corp"
       title_hint: "Senior DevOps Engineer"
       description_text: |
         Paste the full job description here.
   ```

   **`title_hint`** may be a string or a list of strings. The tailor reads the JD from **`description_text`** only (empty → row is skipped and left in **`pending`** until you add text).

7. **Dry run first** — in `config/config.yaml` keep **`playwright.dry_run: true`**, then:

   ```powershell
   python -m job_apply
   ```

   Optional config path: `python -m job_apply --config path\to\config.yaml`.

   Inspect **`data/tailored/`** and **`data/applied_log.jsonl`**. Tune **`job_apply/apply_playwright.py`** selectors for your common apply flows if needed.

8. **Live apply** — when you trust navigation and uploads, set **`playwright.dry_run: false`**. Successful **non–dry-run** applies append URL and optional company+title fingerprints to **`data/applied_fingerprints.json`** so the same posting is skipped later. Skipped duplicates, role filters, and errors are still logged.

9. **Schedule (optional, Windows)** — same venv Python, repo as working directory:

   ```powershell
   .\scripts\register_schedule.ps1 -RepoRoot "C:\path\to\Auto-job-apply"
   ```

   Task times follow the machine clock; use **Eastern** timezone if you want EST runs.

---

## What the app does

| Step | What happens |
|------|----------------|
| Queue | Reads **`pending`** from the configured queue YAML (default **`data/jobs_queue.yaml`**). |
| Dedupe | Skips if URL or normalized company+title fingerprint is already in **`jobs.dedupe_file`** (updated after each successful **non–dry-run** apply). |
| Role filter | Optional keywords in **`jobs.role_filters`** must appear in title fields and/or JD text. |
| Resume | Builds a tailored `.docx` per job into **`paths.output_dir`**. |
| Apply | Playwright opens the URL, runs site-specific “Apply” heuristics, fills basics + compensation, uploads the new resume. |

**Merge helper:** `scripts/merge_incoming_queue.py` appends JSON jobs to **`pending`** and skips rows whose URL fingerprint matches anything already in **`pending`**, **`applied`**, or **`dedupe_file`**.

**Logs:** **`jobs.applied_log`** (default **`data/applied_log.jsonl`**) — JSON lines with `status` such as **`applied`**, **`skipped_duplicate`**, **`skipped_role_filter`**, **`skipped_missing_description`**, **`error`**.

---

## Configuration (short)

| File | Purpose |
|------|---------|
| `config/config.yaml` | Paths, OpenAI model and key resolution, queue paths, role filters, Playwright flags. |
| `data/profile.yaml` | Your facts, pay ranges, resume source text for the LLM. |
| `data/jobs_queue.yaml` | `pending` / `applied`: URLs, **`description_text`**, optional `company` / `employer` / `title_hint` / `platform`. |

**Environment:** optional **`LOG_LEVEL`** (default `INFO`; use **`DEBUG`** for verbose Playwright attempts). The OpenAI key is resolved as described in step 3 above.

---

## Development & CI

```bash
pip install -r requirements-dev.txt
make check
```

`make check` runs **Ruff**, **`compileall`**, and **`scripts/sanity_check.py`** (loads config, smoke-tests dedupe/merge helpers).

On Windows without `make`:

```powershell
.\scripts\check.ps1
```

**Scripts that `import job_apply`:** run them from the repo root. If you see `ModuleNotFoundError: No module named 'job_apply'`, set the repo on `PYTHONPATH` for that shell, for example:

```powershell
$env:PYTHONPATH = (Get-Location).Path
python scripts\merge_incoming_queue.py data\incoming_jobs.json
```

(`python -m job_apply` does not need this when run from the repo root.)

GitHub Actions runs **`make check`** on every push and pull request (`.github/workflows/ci.yml`).

---

## Legal and limits

Automated applying can conflict with a site’s terms; flows change, captchas appear, and Easy Apply vs external ATS differs per employer. Start with **`dry_run: true`**, review each path, and only then enable real submits.
