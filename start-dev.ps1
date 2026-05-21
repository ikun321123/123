$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$backendDir = Join-Path $repoRoot "backend"
$frontendDir = Join-Path $repoRoot "frontend"
$backendPython = Join-Path $backendDir ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $backendDir)) {
    throw "Backend directory not found: $backendDir"
}

if (-not (Test-Path -LiteralPath $frontendDir)) {
    throw "Frontend directory not found: $frontendDir"
}

if (-not (Test-Path -LiteralPath $backendPython)) {
    throw "Backend virtualenv Python not found: $backendPython"
}

if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    throw "npm was not found in PATH."
}

$backendCommand = @(
    "/k",
    "cd /d `"$backendDir`" && `"$backendPython`" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"
)

$frontendCommand = @(
    "/k",
    "cd /d `"$frontendDir`" && npm run dev -- -H 127.0.0.1 -p 3000"
)

Start-Process -FilePath "cmd.exe" -ArgumentList $backendCommand -WindowStyle Normal
Start-Sleep -Seconds 1
Start-Process -FilePath "cmd.exe" -ArgumentList $frontendCommand -WindowStyle Normal

Write-Host ""
Write-Host "Backend starting at:  http://127.0.0.1:8000"
Write-Host "Frontend starting at: http://127.0.0.1:3000"
Write-Host ""
Write-Host "Two new terminal windows were opened for the backend and frontend."
