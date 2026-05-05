# How to run — Windows, MacBook, and GitHub

This project is **Python + Playwright**. You run the job pipeline **on your own machine** (Windows or macOS). **GitHub** hosts the code and can run **checks only** (lint + compile); it does **not** run Playwright against job sites unless you add your own workflow with secrets (not included).

---

## 1. From GitHub (get the code)

```bash
git clone <YOUR_REPO_OR_FORK_URL>.git
cd Auto-job-apply
```

If you don’t use Git yet, download the repository as a ZIP from GitHub and unzip it, then `cd` into that folder in a terminal.

---

## 2. Windows (local)

Open **PowerShell** in the project folder.

### Install

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install chromium
```

### Config

```powershell
copy config\config.example.yaml config\config.yaml
copy data\profile.example.yaml data\profile.yaml
```

Edit `config\config.yaml` and `data\profile.yaml`. Set `OPENAI_API_KEY` in the environment or a `.env` file in the repo root.

### Validate template and run once

```powershell
python scripts\validate_master_template.py "C:\path\to\your\master.docx"
python -m job_apply
```

### Quality checks (optional)

```powershell
pip install -r requirements-dev.txt
.\scripts\check.ps1
```

Or, if you have **Make** (e.g. Git Bash): `make check`.

### Schedule (optional)

From an elevated or normal PowerShell (adjust paths):

```powershell
.\scripts\register_schedule.ps1 -RepoRoot "C:\path\to\Auto-job-apply"
```

Point the scheduled task at `.venv\Scripts\python.exe` if `python` is not on the task’s PATH.

---

## 3. MacBook (macOS, local)

Open **Terminal** (or iTerm) in the project folder.

### Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

If `python3` is missing, install Python 3.10+ from [python.org](https://www.python.org/downloads/) or `brew install python`.

### Config

```bash
cp config/config.example.yaml config/config.yaml
cp data/profile.example.yaml data/profile.yaml
```

Edit `config/config.yaml` and `data/profile.yaml`. Use **absolute paths** for `master_template`, for example:

```yaml
paths:
  master_template: "/Users/yourname/Documents/resume.docx"
```

Set `OPENAI_API_KEY` in the environment or a `.env` file in the repo root.

### Browser state (headed login)

```bash
python3 scripts/save_browser_state.py --platform linkedin
```

Repeat for `indeed` / `dice` as needed. Complete login in the window, then press Enter in the terminal.

### Run

```bash
python3 scripts/validate_master_template.py "/Users/yourname/Documents/resume.docx"
python3 -m job_apply
```

### Quality checks (optional)

```bash
pip install -r requirements-dev.txt
make check
```

If `make` is not installed: `python3 -m ruff check job_apply scripts` then `python3 -m compileall -q job_apply scripts`.

### Schedule (optional)

**cron** example (three times per day — times are in the **server’s local timezone**; adjust paths):

```cron
0 8,15,23 * * * cd /Users/yourname/path/Auto-job-apply && /Users/yourname/path/Auto-job-apply/.venv/bin/python3 -m job_apply
```

Edit with `crontab -e`. For GUI logins, the Mac must be awake and logged in for headed Playwright if you re-run save scripts.

---

## 4. GitHub (repository + Actions CI)

### What the repo gives you

- **Source** and **config examples** (`config/config.example.yaml`, `data/profile.example.yaml`).
- **CI** (`.github/workflows/ci.yml`): on every push and pull request it installs `requirements-dev.txt` and runs **`make check`** (Ruff + `compileall`). It does **not** install app dependencies from `requirements.txt` for runtime; that’s intentional for a fast lint gate.

### Enable Actions

On GitHub: **Settings → Actions → General** — allow Actions if disabled. Pushes to your default branch will run the workflow.

### Do **not** commit secrets

Keep **out of git** (use `.gitignore` as already set):

- `config/config.yaml` (if it contains personal paths; you may choose to commit a non-secret template only)
- `.env` with `OPENAI_API_KEY`
- `data/browser_state*.json`, `data/profile.yaml`, logs, tailored outputs

Use **GitHub Secrets** only if you add a **custom** workflow that needs an API key in CI — the stock workflow does not use OpenAI or Playwright.

### Running the real pipeline in CI

Running **Playwright job apply** on GitHub-hosted runners is possible but **not configured here** (different ethics, captchas, and you’d have to inject secrets and persistent storage). For auto-apply, **run `python -m job_apply` on your own Windows PC or MacBook** as above.

---

## Quick reference

| Goal | Command |
|------|---------|
| One run (after config) | `python -m job_apply` or `python3 -m job_apply` |
| Save Indeed cookies | `python scripts/save_browser_state.py --platform indeed` |
| Validate Word template | `python scripts/validate_master_template.py path/to.docx` |
| Lint + syntax compile | `make check` or `.\scripts\check.ps1` (Windows) |

For the full first-time checklist (queue, dry run, etc.), see the main [README.md](../README.md).
