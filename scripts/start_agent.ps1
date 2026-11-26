# Start AutoApply AI Autonomous Agent
param(
    [string]$Action = "run",
    [string]$Sites = "",
    [switch]$DryRun
)

$PSScriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location (Join-Path $PSScriptRoot "..")

$cmdArgs = @("-m", "agent.main", $Action)
if ($Sites) { $cmdArgs += @("--sites", $Sites) }
if ($DryRun) { $cmdArgs += "--dry-run" }

Write-Host "[INFO] Launching Agent: python $($cmdArgs -join ' ')..." -ForegroundColor Cyan
& ".\venv\Scripts\python.exe" $cmdArgs

