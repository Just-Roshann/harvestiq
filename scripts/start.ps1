# HARVESTIQ Local Development Launcher (Windows PowerShell)
# Starts FastAPI backend (http://localhost:8000) and Next.js frontend (http://localhost:3000)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$BackendPython = Join-Path $Root "backend\.venv\Scripts\python.exe"

if (-not (Test-Path $BackendPython)) {
    Write-Error "Backend virtual environment not found at $BackendPython. Run python -m venv backend\.venv and install backend\requirements.txt."
    exit 1
}

Write-Host "=====================================================" -ForegroundColor DarkGreen
Write-Host "  HARVESTIQ - Starting Full-Stack Platform" -ForegroundColor Yellow
Write-Host "  Backend API  : http://localhost:8000" -ForegroundColor White
Write-Host "  API Docs     : http://localhost:8000/docs" -ForegroundColor White
Write-Host "  Frontend App : http://localhost:3000" -ForegroundColor White
Write-Host "=====================================================" -ForegroundColor DarkGreen

$BackendJob = Start-Process -FilePath $BackendPython `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--app-dir", "backend", "--reload", "--host", "0.0.0.0", "--port", "8000" `
    -WorkingDirectory $Root `
    -PassThru -NoNewWindow

try {
    npm --prefix "$Root\frontend" run dev
} finally {
    if ($BackendJob -and -not $BackendJob.HasExited) {
        Stop-Process -Id $BackendJob.Id -Force -ErrorAction SilentlyContinue
    }
}
