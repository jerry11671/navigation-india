# Navigate Monorepo - Service URLs
# Run this script to see all accessible service URLs

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "   NAVIGATE MONOREPO - SERVICE URLs" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check Gateway status
try {
    $gatewayStatus = docker-compose ps gateway --format json 2>$null | ConvertFrom-Json
    if ($gatewayStatus.Status -like "*Up*") {
        Write-Host "Gateway: RUNNING" -ForegroundColor Green
    } else {
        Write-Host "Gateway: NOT RUNNING" -ForegroundColor Red
        Write-Host "  Run: docker-compose up -d gateway" -ForegroundColor Yellow
        Write-Host ""
    }
} catch {
    Write-Host "Gateway: Checking status..." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "--- API GATEWAY AND DOCUMENTATION ---" -ForegroundColor Yellow
Write-Host "  Swagger UI:     " -NoNewline; Write-Host "http://127.0.0.1:8080/docs" -ForegroundColor Green
Write-Host "  ReDoc:          " -NoNewline; Write-Host "http://127.0.0.1:8080/redoc" -ForegroundColor Green
Write-Host "  OpenAPI JSON:   " -NoNewline; Write-Host "http://127.0.0.1:8080/openapi.json" -ForegroundColor Green
Write-Host "  Health Check:   " -NoNewline; Write-Host "http://127.0.0.1:8080/health" -ForegroundColor Green
Write-Host "  Root Endpoint:  " -NoNewline; Write-Host "http://127.0.0.1:8080/" -ForegroundColor Green

Write-Host ""
Write-Host "--- OTHER SERVICES ---" -ForegroundColor Yellow
Write-Host "  Treasurer API:  " -NoNewline; Write-Host "http://127.0.0.1:8002" -ForegroundColor Green
Write-Host "  Offer Management:" -NoNewline; Write-Host "http://127.0.0.1:8003" -ForegroundColor Green

Write-Host ""
Write-Host "--- MONITORING ---" -ForegroundColor Yellow
Write-Host "  Prometheus:      " -NoNewline; Write-Host "http://127.0.0.1:9090" -ForegroundColor Green
Write-Host "  Grafana:         " -NoNewline; Write-Host "http://127.0.0.1:3000" -ForegroundColor Green
Write-Host "    Username: admin" -ForegroundColor Gray
Write-Host "    Password: admin" -ForegroundColor Gray

Write-Host ""
Write-Host "--- INFRASTRUCTURE ---" -ForegroundColor Yellow
Write-Host "  Redis:          " -NoNewline; Write-Host "127.0.0.1:6379" -ForegroundColor Green

Write-Host ""
Write-Host "--- QUICK COMMANDS ---" -ForegroundColor Yellow
Write-Host "  View Gateway Logs:    " -NoNewline; Write-Host "docker-compose logs -f gateway" -ForegroundColor Gray
Write-Host "  Restart Gateway:       " -NoNewline; Write-Host "docker-compose restart gateway" -ForegroundColor Gray
Write-Host "  Check All Services:    " -NoNewline; Write-Host "docker-compose ps" -ForegroundColor Gray

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
