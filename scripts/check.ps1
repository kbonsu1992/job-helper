# Windows-friendly equivalent of `make check` (Ruff + compileall).
# Run from the repository root so `job_apply` and `scripts` resolve correctly.

$ErrorActionPreference = "Stop"

# Prefer the Windows Python launcher when available.
$py = if (Get-Command py -ErrorAction SilentlyContinue) { "py" } elseif (Get-Command python -ErrorAction SilentlyContinue) { "python" } else { throw "Python not found on PATH." }
$pyArgs = @()
if ($py -eq "py") { $pyArgs = @("-3") }

& $py @pyArgs -m ruff check job_apply scripts
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

& $py @pyArgs -m compileall -q job_apply scripts
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

& $py @pyArgs scripts/sanity_check.py
