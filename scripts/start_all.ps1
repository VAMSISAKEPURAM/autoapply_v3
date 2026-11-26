# Launch Complete AutoApply AI Application Suite
$PSScriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location (Join-Path $PSScriptRoot "..")

Write-Host "=======================================================" -ForegroundColor Cyan
Write-Host "         AutoApply AI - Multi-Platform Suite           " -ForegroundColor Cyan
Write-Host "=======================================================" -ForegroundColor Cyan

Write-Host "[1/2] Launching Backend API Server..." -ForegroundColor Yellow
Start-Process "powershell" -ArgumentList "-NoExit", "-Command", "Set-Location '$((Get-Location).Path)'; .\venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000"

Start-Sleep -Seconds 3

Write-Host "[2/2] Opening Dashboard UI..." -ForegroundColor Green
Start-Process "http://127.0.0.1:8000/"

Write-Host "AutoApply AI is running at http://127.0.0.1:8000/" -ForegroundColor Green

