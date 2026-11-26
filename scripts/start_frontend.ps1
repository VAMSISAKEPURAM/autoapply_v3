# Start AutoApply AI Frontend
$PSScriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location (Join-Path $PSScriptRoot "..")

Write-Host "[INFO] Opening AutoApply AI Dashboard..." -ForegroundColor Cyan
Start-Process "http://127.0.0.1:8000/"

