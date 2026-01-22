@echo off
REM ============================================================================
REM UNIFIED SYSTEM LAUNCHER - Start All Services + UIs
REM ============================================================================
REM Usage: start-all.bat
REM ============================================================================

title Navigate System Launcher

echo.
echo ============================================================
echo   NAVIGATE UNIFIED SYSTEM LAUNCHER
echo ============================================================
echo.

cd /d "%~dp0"

echo [1/3] Starting Backend Services...
docker-compose -f docker-compose.unified.yml up -d

echo.
echo [2/3] Waiting for system readiness (60 seconds)...
timeout /t 60 /nobreak > nul

echo.
echo [3/3] Starting Flutter UIs...

REM Customer UI
if exist "customer-ui" (
    echo   Starting Customer UI on port 3000...
    start "Customer UI" cmd /k "cd customer-ui && flutter run -d chrome --web-port=3000 --dart-define=API_BASE_URL=http://localhost:8000 --dart-define=SVP_URL=http://localhost:8050"
)

REM Driver UI
if exist "driver-ui" (
    echo   Starting Driver UI on port 3001...
    start "Driver UI" cmd /k "cd driver-ui && flutter run -d chrome --web-port=3001 --dart-define=API_BASE_URL=http://localhost:8000 --dart-define=SVP_URL=http://localhost:8050"
)

REM Admin Panel
if exist "admin-panel" (
    echo   Starting Admin Panel on port 3002...
    start "Admin Panel" cmd /k "cd admin-panel && npm start"
)

echo.
echo ============================================================
echo   SYSTEM LAUNCHED
echo ============================================================
echo.
echo   Backend:      http://localhost:8000
echo   Customer App: http://localhost:3000
echo   Driver App:   http://localhost:3001
echo   Admin Panel:  http://localhost:3002
echo   SVP Status:   http://localhost:8050/system/ready
echo.
pause
