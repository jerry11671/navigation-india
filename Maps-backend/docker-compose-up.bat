@echo off
REM Navigate Monorepo - Docker Compose with URL Display
REM This batch file runs docker-compose and displays service URLs

echo.
echo Starting Navigate Monorepo services...
echo.

docker-compose up -d --build

echo.
echo Waiting for services to start...
timeout /t 5 /nobreak >nul

echo.
echo ========================================
echo    NAVIGATE MONOREPO - SERVICE URLs
echo ========================================
echo.
echo --- API GATEWAY AND DOCUMENTATION ---
echo   Swagger UI:     http://127.0.0.1:8080/docs
echo   ReDoc:          http://127.0.0.1:8080/redoc
echo   Health Check:   http://127.0.0.1:8080/health
echo   Root Endpoint:  http://127.0.0.1:8080/
echo.
echo --- MONITORING ---
echo   Prometheus:     http://127.0.0.1:9090
echo   Grafana:        http://127.0.0.1:3000
echo     Username: admin
echo     Password: admin
echo.
echo --- OTHER SERVICES ---
echo   Treasurer API:  http://127.0.0.1:8002
echo   Offer Management: http://127.0.0.1:8003
echo.
echo ========================================
echo.
echo Quick Commands:
echo   View Logs:    docker-compose logs -f gateway
echo   Check Status: docker-compose ps
echo   Show URLs:    powershell -File show-urls.ps1
echo.
echo NOTE: In PowerShell, use: .\docker-compose-up.bat
echo.
