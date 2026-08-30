@echo off
setlocal enabledelayedexpansion

echo =========================================
echo   Starting Attendance System Services
echo =========================================
echo.

:: 1. Docker Compose for Database
echo [1/4] Starting Docker containers (Database)...
docker compose up -d >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo Trying docker-compose...
    docker-compose up -d
)
echo.

:: Determine Python executable from venv if available
set "PYTHON_CMD=python"
if exist ".venv\Scripts\python.exe" (
    set "PYTHON_CMD=.venv\Scripts\python.exe"
) else if exist "venv\Scripts\python.exe" (
    set "PYTHON_CMD=venv\Scripts\python.exe"
)

echo Using Python: %PYTHON_CMD%
echo.

:: Run System & Database Initialization
echo Running system initialization and database migrations...
%PYTHON_CMD% init.py
echo.

:: 2. Backend Service
echo [2/4] Launching Backend Service (backend.main)...
start "Backend Service" cmd /k "%PYTHON_CMD% -m backend.main"

:: 3. Vision Camera Service
echo [3/4] Launching Vision Camera Service (vision.camera)...
start "Vision Camera Service" cmd /k "%PYTHON_CMD% -m vision.camera"

:: 4. Frontend Service
echo [4/4] Launching Frontend Dev Server (npm run dev)...
if not exist "frontend\node_modules" (
    echo Frontend node_modules not found. Running npm install...
    pushd frontend
    call npm install
    popd
)
start "Frontend Service" cmd /k "cd frontend && npm run dev"

echo.
echo =========================================
echo   All services launched in separate windows!
echo =========================================
echo.
pause
