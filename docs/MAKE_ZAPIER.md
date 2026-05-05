# Make.com / Zapier → `jobs_queue.yaml`

Your app **does not read email directly**. Instead, use Make or Zapier to turn **job-alert emails** (or RSS/API steps) into **JSON**, then merge that JSON into **`data/jobs_queue.yaml`** with the helper script.

---

## 1. JSON shape (what to produce)

Either a **top-level array** or an object with a **`jobs`** array:

```json
[
  {
    "url": "https://www.indeed.com/viewjob?jk=…",
    "company": "Acme Corp",
    "title_hint": "Senior DevOps Engineer",
    "description_text": "Optional: full JD text. If empty, the pipeline skips until you paste it."
  }
]
```

Same keys as in `jobs_queue.yaml` per row: **`url`** (required), optional **`company`**, **`title_hint`** (string or list), **`description_text`**, **`platform`**.

---

## 2. Merge into the queue (local)

From the **repo root**:

```bash
python scripts/merge_incoming_queue.py path/to/incoming.json
```

Or pipe JSON on stdin:

```bash
type incoming.json | python scripts/merge_incoming_queue.py
```

Then run the pipeline:

```bash
python -m job_apply
```

**Dedupe:** the merge step skips URLs that already appear in **`pending`**, **`applied`**, or **`applied_fingerprints.json`** (same fingerprint logic as the main app).

---

## 3. Make.com — high-level scenarios

### A) File on disk (simplest for a home PC)

1. **Scenario:** Make saves a file to **Google Drive / Dropbox / OneDrive** that your PC syncs (e.g. `…/Auto-job-apply/data/incoming_jobs.json`).
2. **Scenario:** Make sends you an email with an attachment; you save it as `incoming_jobs.json`.
3. **Windows Task Scheduler** (or cron on Mac): every N minutes run  
   `python scripts/merge_incoming_queue.py data/incoming_jobs.json`  
   then optionally `python -m job_apply`.

Make modules to explore: **Gmail** (new email) → **Text parser** (extract URL with a pattern) → **Tools → JSON** (compose array) → **Google Drive → Upload file** (or **HTTP** to a relay you host).

### B) HTTP webhook (needs a public URL)

Make can **HTTP → Make a request** to `https://your-server/ingest` with the JSON body.

- Your **laptop** is usually not reachable from the internet unless you use **ngrok**, **Cloudflare Tunnel**, or a small **VPS** that writes the JSON file into a synced folder or calls your merge over SSH.
- This repo **does not** ship a long-running webhook server; add your own tiny service if you go this route, or use **Make’s** built-in storage + scheduled export.

### C) Google Sheet as a buffer

1. Make: new email → **append row** to Sheet (columns: `url`, `company`, `title_hint`, `description_text`).
2. Export or script: convert Sheet rows to the JSON array above (Apps Script, manual export, or a second Make scenario).
3. Run **`merge_incoming_queue.py`** on that JSON.

---

## 4. Zapier

Same idea: **Trigger** (Gmail / Email Parser) → **Code** or **Formatter** → **Write** to Google Drive / Webhook / Dropbox file → local **`merge_incoming_queue.py`** + **`python -m job_apply`**.

---

## 5. Limits you should plan for

- **Job description:** alert emails often only include a **snippet**. For reliable tailoring you still want the **full JD** in `description_text` (second Make step: open URL with browser automation, or paste manually).
- **LinkedIn / Indeed** HTML changes; fragile parsers need maintenance.
- **Rate limits** and **terms of use** apply to scraping and automation.

---

## 6. Quick test

Create `data/incoming_jobs.json`:

```json
[{"url": "https://example.com/job1", "company": "TestCo", "title_hint": "DevOps Engineer"}]
```

Run:

```powershell
python scripts/merge_incoming_queue.py data/incoming_jobs.json
```

Check that `data/jobs_queue.yaml` gained a `pending` row (and that `example.com` is only for testing—you will replace with real Indeed/Dice/LinkedIn URLs).
