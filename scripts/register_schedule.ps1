# Registers one Windows Scheduled Task that runs `python -m job_apply` three times per day.
# Times are in the PC's local clock — set Windows to Eastern (US & Canada) if you want EST.
param(
    [string]$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
)

# Resolve Python executable used by the task (prefer explicit venv path in production).
$py = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $py) {
    Write-Error "python not found on PATH."
    exit 1
}

$arg = "-m job_apply"
$taskName = "AutoJobApply-ResumePipeline"

# Replace any previous registration with the same name.
Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue

$action = New-ScheduledTaskAction -Execute $py -Argument $arg -WorkingDirectory $RepoRoot
$triggers = @(
    (New-ScheduledTaskTrigger -Daily -At "8:00AM"),
    (New-ScheduledTaskTrigger -Daily -At "3:00PM"),
    (New-ScheduledTaskTrigger -Daily -At "11:00PM")
)
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $triggers -Settings $settings `
    -Description "Runs resume tailoring + apply pipeline (Python job_apply)"

Write-Host "Registered task '$taskName' — verify Time zone in Windows is set to Eastern for EST."
