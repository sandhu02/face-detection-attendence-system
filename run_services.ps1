# PowerShell Script to run all services on Windows

$ScriptDir = $PSScriptRoot
if (-not $ScriptDir) {
    $ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
}
Set-Location $ScriptDir

Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "  Starting Attendance System Services" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

# 1. Docker Compose
Write-Host "[1/4] Starting Docker containers (Database)..." -ForegroundColor Yellow
try {
    docker compose up -d
} catch {
    docker-compose up -d
}
Write-Host ""

# Determine Python executable
$PythonCmd = "python"
if (Test-Path "$ScriptDir\.venv\Scripts\python.exe") {
    $PythonCmd = "$ScriptDir\.venv\Scripts\python.exe"
} elseif (Test-Path "$ScriptDir\venv\Scripts\python.exe") {
    $PythonCmd = "$ScriptDir\venv\Scripts\python.exe"
}

Write-Host "Using Python: $PythonCmd" -ForegroundColor Gray
Write-Host ""

# Run System & DB Initialization
Write-Host "Running system initialization and database migrations..." -ForegroundColor Yellow
& $PythonCmd init.py
Write-Host ""

# 2. Backend Service
Write-Host "[2/4] Launching Backend Service (backend.main)..." -ForegroundColor Yellow
Start-Process cmd -ArgumentList "/k", "`"$PythonCmd`" -m backend.main" -WorkingDirectory $ScriptDir

# 3. Vision Camera Service
Write-Host "[3/4] Launching Vision Camera Service (vision.camera)..." -ForegroundColor Yellow
Start-Process cmd -ArgumentList "/k", "`"$PythonCmd`" -m vision.camera" -WorkingDirectory $ScriptDir

# 4. Frontend Service
Write-Host "[4/4] Launching Frontend Dev Server (npm run dev)..." -ForegroundColor Yellow
if (-not (Test-Path "$ScriptDir\frontend\node_modules")) {
    Write-Host "Frontend node_modules not found. Running npm install..." -ForegroundColor Yellow
    Start-Process cmd -ArgumentList "/c", "cd /d `"$ScriptDir\frontend`" && npm install" -Wait -NoNewWindow
}
Start-Process cmd -ArgumentList "/k", "cd /d `"$ScriptDir\frontend`" && npm run dev" -WorkingDirectory $ScriptDir

Write-Host ""
Write-Host "=========================================" -ForegroundColor Green
Write-Host "  All services launched in separate windows!" -ForegroundColor Green
Write-Host "=========================================" -ForegroundColor Green
