# Navigate Monorepo - Docker Compose with URL Display
# This script runs docker-compose up and then displays service URLs

param(
    [switch]$Build,
    [string]$Service = ""
)

Write-Host ""
Write-Host "Starting Navigate Monorepo services..." -ForegroundColor Cyan
Write-Host ""

# Build docker-compose command
$cmd = "docker-compose up -d"
if ($Build) {
    $cmd += " --build"
}
if ($Service) {
    $cmd += " $Service"
}

# Run docker-compose
Invoke-Expression $cmd

Write-Host ""
Write-Host "Waiting for services to start..." -ForegroundColor Yellow
Start-Sleep -Seconds 5

# Display URLs
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "   NAVIGATE MONOREPO - SERVICE URLs" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "--- API GATEWAY AND DOCUMENTATION ---" -ForegroundColor Yellow
Write-Host "  Swagger UI:     " -NoNewline; Write-Host "http://localhost:8080/docs" -ForegroundColor Green
Write-Host "  ReDoc:          " -NoNewline; Write-Host "http://localhost:8080/redoc" -ForegroundColor Green
Write-Host "  OpenAPI JSON:   " -NoNewline; Write-Host "http://localhost:8080/openapi.json" -ForegroundColor Green
Write-Host "  Health Check:   " -NoNewline; Write-Host "http://localhost:8080/health" -ForegroundColor Green
Write-Host "  Root Endpoint:  " -NoNewline; Write-Host "http://localhost:8080/" -ForegroundColor Green

Write-Host ""
Write-Host "--- OTHER SERVICES ---" -ForegroundColor Yellow
Write-Host "  Treasurer API:  " -NoNewline; Write-Host "http://localhost:8002" -ForegroundColor Green
Write-Host "  Offer Management:" -NoNewline; Write-Host "http://localhost:8003" -ForegroundColor Green

Write-Host ""
Write-Host "--- MONITORING ---" -ForegroundColor Yellow
Write-Host "  Prometheus:      " -NoNewline; Write-Host "http://localhost:9090" -ForegroundColor Green
Write-Host "  Grafana:         " -NoNewline; Write-Host "http://localhost:3000" -ForegroundColor Green
Write-Host "    Username: admin" -ForegroundColor Gray
Write-Host "    Password: admin" -ForegroundColor Gray

Write-Host ""
Write-Host "--- QUICK COMMANDS ---" -ForegroundColor Yellow
Write-Host "  View Logs:       " -NoNewline; Write-Host "docker-compose logs -f gateway" -ForegroundColor Gray
Write-Host "  Check Status:    " -NoNewline; Write-Host "docker-compose ps" -ForegroundColor Gray
Write-Host "  Show URLs Again: " -NoNewline; Write-Host "powershell -File show-urls.ps1" -ForegroundColor Gray

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
