# Build script for AutoApply AI Desktop Executable (v2)
param(
    [string]$CloudApiUrl = ""
)

$ErrorActionPreference = "Stop"
$RepoRoot = "D:\D_Drive\Job_search_apply_agent"

Write-Host "[1/3] Building React/Vite frontend..."
Set-Location "$RepoRoot\frontend"
npm run build

Write-Host "[2/3] Packaging Windows executable via PyInstaller..."
Set-Location $RepoRoot
.\venv\Scripts\pyinstaller.exe --noconfirm --clean "$RepoRoot\scripts\installer\AutoApplyAI_v2.spec"

if ($CloudApiUrl -ne "") {
    Write-Host "[3/3] Writing CLOUD_API_URL=$CloudApiUrl to dist .env..."
    "CLOUD_API_URL=$CloudApiUrl" | Out-File -FilePath "$RepoRoot\dist\AutoApplyAI_v2\.env" -Encoding utf8 -Force
}

Write-Host "Build complete: $RepoRoot\dist\AutoApplyAI_v2\AutoApplyAI.exe"
