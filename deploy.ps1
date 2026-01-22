# ============================================================================
# Navigate Platform - One-Command Deployment Script
# ============================================================================
# Usage:
#   .\deploy.ps1                    # Deploy everything
#   .\deploy.ps1 -Build             # Build images first
#   .\deploy.ps1 -Down              # Stop all containers
#   .\deploy.ps1 -Logs              # View logs
#   .\deploy.ps1 -Status            # Check status
# ============================================================================

param(
    [switch]$Build = $false,
    [switch]$Down = $false,
    [switch]$Logs = $false,
    [switch]$Status = $false,
    [switch]$Clean = $false
)

$ErrorActionPreference = "Stop"

Write-Host "════════════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "   Navigate Platform - Autonomous Deployment System" -ForegroundColor Cyan
Write-Host "   8-Container Optimized Architecture" -ForegroundColor Cyan
Write-Host "════════════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""

# ============================================================================
# STOP CONTAINERS
# ============================================================================
if ($Down) {
    Write-Host "🛑 Stopping all containers..." -ForegroundColor Yellow
    docker-compose down
    Write-Host "✅ All containers stopped" -ForegroundColor Green
    exit 0
}

# ============================================================================
# VIEW LOGS
# ============================================================================
if ($Logs) {
    Write-Host "📋 Viewing container logs (Ctrl+C to exit)..." -ForegroundColor Yellow
    docker-compose logs -f --tail=100
    exit 0
}

# ============================================================================
# CHECK STATUS
# ============================================================================
if ($Status) {
    Write-Host "📊 Container Status:" -ForegroundColor Cyan
    Write-Host ""
    docker-compose ps
    Write-Host ""
    
    Write-Host "🏥 Health Checks:" -ForegroundColor Cyan
    Write-Host ""
    
    $services = @(
        @{Name="Core API"; URL="http://localhost:8000/health"},
        @{Name="Location Service"; URL="http://localhost:8003/health"},
        @{Name="Booking & Payment"; URL="http://localhost:8006/health"},
        @{Name="Notification"; URL="http://localhost:8004/health"},
        @{Name="Nginx Gateway"; URL="http://localhost/health"}
    )
    
    foreach ($svc in $services) {
        try {
            $response = Invoke-WebRequest -Uri $svc.URL -UseBasicParsing -TimeoutSec 5
            if ($response.StatusCode -eq 200) {
                Write-Host "  ✅ $($svc.Name)" -ForegroundColor Green
            } else {
                Write-Host "  ⚠️  $($svc.Name) (HTTP $($response.StatusCode))" -ForegroundColor Yellow
            }
        } catch {
            Write-Host "  ❌ $($svc.Name) (Unreachable)" -ForegroundColor Red
        }
    }
    
    Write-Host ""
    Write-Host "📦 Service URLs:" -ForegroundColor Cyan
    Write-Host "  Core API:          http://localhost:8000" -ForegroundColor White
    Write-Host "  Location Service:  http://localhost:8003" -ForegroundColor White
    Write-Host "  Booking & Payment: http://localhost:8006" -ForegroundColor White
    Write-Host "  Notification:      http://localhost:8004" -ForegroundColor White
    Write-Host "  Admin Panel:       http://localhost:3000" -ForegroundColor White
    Write-Host "  API Gateway:       http://localhost" -ForegroundColor White
    Write-Host ""
    
    exit 0
}

# ============================================================================
# CLEAN BUILD
# ============================================================================
if ($Clean) {
    Write-Host "🧹 Cleaning Docker environment..." -ForegroundColor Yellow
    
    Write-Host "  Stopping containers..." -ForegroundColor White
    docker-compose down -v
    
    Write-Host "  Removing dangling images..." -ForegroundColor White
    docker image prune -f
    
    Write-Host "  Removing build cache..." -ForegroundColor White
    docker builder prune -f
    
    Write-Host "✅ Clean complete" -ForegroundColor Green
    exit 0
}

# ============================================================================
# PRE-DEPLOYMENT CHECKS
# ============================================================================
Write-Host "🔍 Running pre-deployment checks..." -ForegroundColor Cyan
Write-Host ""

# Check Docker
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Host "❌ Docker not found. Please install Docker Desktop." -ForegroundColor Red
    exit 1
}
Write-Host "  ✅ Docker installed" -ForegroundColor Green

# Check Docker Compose
if (-not (Get-Command docker-compose -ErrorAction SilentlyContinue)) {
    Write-Host "❌ docker-compose not found." -ForegroundColor Red
    exit 1
}
Write-Host "  ✅ docker-compose installed" -ForegroundColor Green

# Check if Docker is running
try {
    docker ps | Out-Null
    Write-Host "  ✅ Docker daemon running" -ForegroundColor Green
} catch {
    Write-Host "❌ Docker daemon not running. Please start Docker Desktop." -ForegroundColor Red
    exit 1
}

# Check .env file
if (-not (Test-Path ".env")) {
    Write-Host "⚠️  .env file not found. Creating from .env.example..." -ForegroundColor Yellow
    if (Test-Path ".env.example") {
        Copy-Item ".env.example" ".env"
        Write-Host "  ⚠️  Please edit .env file with your credentials before deploying!" -ForegroundColor Yellow
        Write-Host "  Required: API_SETU_*, FCM_*, RAZORPAY_*, SMS_*, etc." -ForegroundColor Yellow
        Write-Host ""
        Write-Host "Press Enter to continue or Ctrl+C to abort..." -ForegroundColor Yellow
        Read-Host
    } else {
        Write-Host "❌ .env.example not found. Cannot create .env file." -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "  ✅ .env file exists" -ForegroundColor Green
}

# Check required directories
$requiredDirs = @("services/core-api", "services/location-service", "services/booking-payment", "services/notification", "nginx", "postgres")
$allExist = $true
foreach ($dir in $requiredDirs) {
    if (Test-Path $dir) {
        Write-Host "  ✅ $dir" -ForegroundColor Green
    } else {
        Write-Host "  ❌ $dir (Missing)" -ForegroundColor Red
        $allExist = $false
    }
}

if (-not $allExist) {
    Write-Host ""
    Write-Host "❌ Some required directories are missing. Cannot deploy." -ForegroundColor Red
    exit 1
}

Write-Host ""

# ============================================================================
# BUILD IMAGES (if requested)
# ============================================================================
if ($Build) {
    Write-Host "🔨 Building Docker images..." -ForegroundColor Cyan
    Write-Host ""
    
    docker-compose build --parallel
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host ""
        Write-Host "❌ Build failed!" -ForegroundColor Red
        exit 1
    }
    
    Write-Host ""
    Write-Host "✅ All images built successfully" -ForegroundColor Green
    Write-Host ""
}

# ============================================================================
# DEPLOY CONTAINERS
# ============================================================================
Write-Host "🚀 Deploying containers..." -ForegroundColor Cyan
Write-Host ""

# Start containers with dependency order (docker-compose handles this)
if ($Build) {
    docker-compose up -d --build
} else {
    docker-compose up -d
}

if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "❌ Deployment failed!" -ForegroundColor Red
    Write-Host "Run 'docker-compose logs' to view errors" -ForegroundColor Yellow
    exit 1
}

Write-Host ""
Write-Host "⏳ Waiting for services to be healthy..." -ForegroundColor Yellow

# Wait for health checks
$maxWait = 120  # 2 minutes
$waited = 0
$allHealthy = $false

while ($waited -lt $maxWait) {
    Start-Sleep -Seconds 5
    $waited += 5
    
    # Check health status
    $containers = docker-compose ps --format json | ConvertFrom-Json
    $unhealthy = $containers | Where-Object { $_.Health -ne "healthy" -and $_.Service -ne "nginx" }
    
    if ($unhealthy.Count -eq 0) {
        $allHealthy = $true
        break
    }
    
    Write-Host "  ⏳ Waiting... ($waited/$maxWait seconds)" -ForegroundColor Gray
}

Write-Host ""

if ($allHealthy) {
    Write-Host "════════════════════════════════════════════════════════════" -ForegroundColor Green
    Write-Host "   ✅ DEPLOYMENT SUCCESSFUL!" -ForegroundColor Green
    Write-Host "════════════════════════════════════════════════════════════" -ForegroundColor Green
    Write-Host ""
    
    Write-Host "📦 All 8 containers are running:" -ForegroundColor Cyan
    docker-compose ps
    Write-Host ""
    
    Write-Host "🌐 Access Points:" -ForegroundColor Cyan
    Write-Host "  API Gateway:       http://localhost" -ForegroundColor White
    Write-Host "  Admin Panel:       http://localhost:3000" -ForegroundColor White
    Write-Host "  Core API:          http://localhost:8000" -ForegroundColor White
    Write-Host "  Location Service:  http://localhost:8003 (WebSocket)" -ForegroundColor White
    Write-Host "  Booking & Payment: http://localhost:8006" -ForegroundColor White
    Write-Host "  Notification:      http://localhost:8004" -ForegroundColor White
    Write-Host "  PostgreSQL:        localhost:5432" -ForegroundColor White
    Write-Host "  Redis:             localhost:6379" -ForegroundColor White
    Write-Host ""
    
    Write-Host "📚 API Routes (via Gateway):" -ForegroundColor Cyan
    Write-Host "  POST   /api/auth/send-otp" -ForegroundColor White
    Write-Host "  POST   /api/auth/verify-otp" -ForegroundColor White
    Write-Host "  POST   /api/driver/verify-documents" -ForegroundColor White
    Write-Host "  POST   /api/matching/find-driver" -ForegroundColor White
    Write-Host "  POST   /api/booking/create" -ForegroundColor White
    Write-Host "  POST   /api/booking/start" -ForegroundColor White
    Write-Host "  POST   /api/booking/complete" -ForegroundColor White
    Write-Host "  POST   /api/wallet/add-money" -ForegroundColor White
    Write-Host "  GET    /api/location/nearby-drivers" -ForegroundColor White
    Write-Host ""
    
    Write-Host "🔧 Management Commands:" -ForegroundColor Cyan
    Write-Host "  View logs:    .\deploy.ps1 -Logs" -ForegroundColor White
    Write-Host "  Check status: .\deploy.ps1 -Status" -ForegroundColor White
    Write-Host "  Stop all:     .\deploy.ps1 -Down" -ForegroundColor White
    Write-Host "  Rebuild:      .\deploy.ps1 -Build" -ForegroundColor White
    Write-Host "  Clean build:  .\deploy.ps1 -Clean" -ForegroundColor White
    Write-Host ""
    
    Write-Host "📖 Documentation:" -ForegroundColor Cyan
    Write-Host "  Architecture:  OPTIMIZED_ARCHITECTURE.md" -ForegroundColor White
    Write-Host "  Deployment:    SIMPLE_DEPLOYMENT_GUIDE.md" -ForegroundColor White
    Write-Host "  API Docs:      http://localhost:8000/docs (Swagger)" -ForegroundColor White
    Write-Host ""
    
    Write-Host "✨ System is ready to accept requests!" -ForegroundColor Green
    
} else {
    Write-Host "════════════════════════════════════════════════════════════" -ForegroundColor Yellow
    Write-Host "   ⚠️  DEPLOYMENT COMPLETED WITH WARNINGS" -ForegroundColor Yellow
    Write-Host "════════════════════════════════════════════════════════════" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Some services may still be starting up." -ForegroundColor Yellow
    Write-Host "Run '.\deploy.ps1 -Status' to check health status." -ForegroundColor Yellow
    Write-Host "Run '.\deploy.ps1 -Logs' to view container logs." -ForegroundColor Yellow
    Write-Host ""
}
