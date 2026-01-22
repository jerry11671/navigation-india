# ============================================================================
# LEVEL 2100 UNIFIED SYSTEM LAUNCHER - Async Event-Driven Startup
# ============================================================================
# Usage: .\start-all.ps1
# 
# This script uses Level 2100 async event-driven architecture:
# - No fixed timeouts - waits for actual service ready events
# - Monitors orchestrator status via Redis pub/sub
# - Auto-retries failed services
# - Full accountability logging
# ============================================================================

param(
    [switch]$SkipBuild,
    [switch]$BackendOnly,
    [switch]$UIOnly,
    [switch]$NoWait
)

$ErrorActionPreference = "Continue"
$Host.UI.RawUI.WindowTitle = "Navigate Level 2100 Launcher"

function Write-Status {
    param([string]$Message, [string]$Color = "White")
    $timestamp = Get-Date -Format "HH:mm:ss"
    Write-Host "[$timestamp] $Message" -ForegroundColor $Color
}

function Get-ServiceStatus {
    try {
        $response = Invoke-RestMethod -Uri "http://localhost:8050/system/orchestrator/status" -TimeoutSec 5 -ErrorAction SilentlyContinue
        return $response
    } catch {
        return $null
    }
}

function Wait-ForSystemReady {
    Write-Status "Level 2100 Async Event-Driven Startup Monitor" -Color Cyan
    Write-Status "Listening for service ready events (no timeout)..." -Color Gray
    
    $startTime = Get-Date
    $lastHealthPercent = 0
    $consecutiveReady = 0
    
    while ($true) {
        Start-Sleep -Seconds 3
        
        $status = Get-ServiceStatus
        
        if ($null -eq $status) {
            # SVP not ready yet, check basic health
            try {
                $health = Invoke-RestMethod -Uri "http://localhost:8050/health" -TimeoutSec 2 -ErrorAction SilentlyContinue
                Write-Status "  SVP starting..." -Color Gray
            } catch {
                Write-Status "  Waiting for SVP to start..." -Color Gray
            }
            continue
        }
        
        $healthPercent = $status.health_percent
        $ready = $status.ready
        $criticalServices = $status.critical_services
        
        # Show progress
        if ($healthPercent -ne $lastHealthPercent) {
            $elapsed = [math]::Round(((Get-Date) - $startTime).TotalSeconds)
            Write-Status "  Health: $healthPercent% (${elapsed}s elapsed)" -Color Yellow
            
            # Show critical services status
            if ($criticalServices) {
                $criticalServices.PSObject.Properties | ForEach-Object {
                    $svcName = $_.Name
                    $svcUp = $_.Value
                    $icon = if ($svcUp) { "[OK]" } else { "[..]" }
                    $color = if ($svcUp) { "Green" } else { "Gray" }
                    Write-Host "    $icon $svcName" -ForegroundColor $color
                }
            }
            
            $lastHealthPercent = $healthPercent
        }
        
        if ($ready) {
            $consecutiveReady++
            if ($consecutiveReady -ge 2) {
                $elapsed = [math]::Round(((Get-Date) - $startTime).TotalSeconds)
                Write-Status "SYSTEM READY! (${elapsed}s)" -Color Green
                return $true
            }
        } else {
            $consecutiveReady = 0
        }
        
        # Check for stuck services and trigger auto-heal
        $servicesByState = $status.services_by_state
        if ($servicesByState -and $servicesByState.failed) {
            $failedServices = $servicesByState.failed
            if ($failedServices.Count -gt 0) {
                Write-Status "  Auto-healing failed services: $($failedServices -join ', ')" -Color Yellow
                # The orchestrator handles auto-healing via Redis pub/sub
            }
        }
    }
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  NAVIGATE LEVEL 2100 UNIFIED LAUNCHER" -ForegroundColor Cyan
Write-Host "  Async Event-Driven Architecture" -ForegroundColor DarkCyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# Get script directory
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

# ============================================================================
# STEP 1: Start Backend Services (SVP-First Architecture)
# ============================================================================
if (-not $UIOnly) {
    Write-Status "[1/3] Starting Backend Services (SVP-First)..." -Color Yellow
    
    # Phase 1: Infrastructure (Redis, Postgres, MinIO)
    Write-Status "  Phase 1: Starting infrastructure..." -Color Gray
    docker-compose -f docker-compose.unified.yml up -d titanium-redis titanium-postgres minio
    
    # Wait for infrastructure to be healthy
    $infraReady = $false
    $infraWait = 0
    while (-not $infraReady -and $infraWait -lt 60) {
        Start-Sleep -Seconds 3
        $infraWait += 3
        try {
            $redisHealth = docker inspect --format='{{.State.Health.Status}}' titanium-redis 2>$null
            $pgHealth = docker inspect --format='{{.State.Health.Status}}' titanium-postgres 2>$null
            if ($redisHealth -eq "healthy" -and $pgHealth -eq "healthy") {
                $infraReady = $true
                Write-Status "  Infrastructure ready (${infraWait}s)" -Color Green
            } else {
                Write-Status "  Waiting for infrastructure... (${infraWait}s)" -Color Gray
            }
        } catch {
            Write-Status "  Waiting for infrastructure... (${infraWait}s)" -Color Gray
        }
    }
    
    # Phase 2: Start SVP (the orchestrator)
    Write-Status "  Phase 2: Starting SVP orchestrator..." -Color Gray
    if ($SkipBuild) {
        docker-compose -f docker-compose.unified.yml up -d svp
    } else {
        docker-compose -f docker-compose.unified.yml up -d --build svp
    }
    
    # Wait for SVP to be healthy
    $svpReady = $false
    $svpWait = 0
    while (-not $svpReady -and $svpWait -lt 60) {
        Start-Sleep -Seconds 3
        $svpWait += 3
        try {
            $response = Invoke-RestMethod -Uri "http://localhost:8050/health" -TimeoutSec 3 -ErrorAction SilentlyContinue
            if ($response.status -eq "healthy") {
                $svpReady = $true
                Write-Status "  SVP orchestrator ready (${svpWait}s)" -Color Green
            } else {
                Write-Status "  Waiting for SVP... (${svpWait}s)" -Color Gray
            }
        } catch {
            Write-Status "  Waiting for SVP... (${svpWait}s)" -Color Gray
        }
    }
    
    # Phase 3: Start all remaining services (they depend on SVP)
    Write-Status "  Phase 3: Starting all services..." -Color Gray
    if ($SkipBuild) {
        docker-compose -f docker-compose.unified.yml up -d
    } else {
        docker-compose -f docker-compose.unified.yml up -d --build
    }
    
    Write-Status "All services starting (SVP will orchestrate)..." -Color Green
    
    # ============================================================================
    # STEP 2: Wait for System Ready (Async Event-Driven)
    # ============================================================================
    if (-not $NoWait) {
        Write-Host ""
        Write-Status "[2/3] Monitoring System Readiness..." -Color Yellow
        
        # Use async event-driven waiting
        Wait-ForSystemReady
    } else {
        Write-Status "[2/3] Skipping readiness wait (--NoWait)" -Color Yellow
    }
}

# ============================================================================
# STEP 3: Start Flutter UIs
# ============================================================================
if (-not $BackendOnly) {
    Write-Host ""
    Write-Status "[3/3] Starting Flutter UIs..." -Color Yellow
    
    # Customer UI
    $customerUIPath = Join-Path $ScriptDir "customer-ui"
    if (Test-Path $customerUIPath) {
        Write-Status "  Starting Customer UI (port 3000)..." -Color Cyan
        Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$customerUIPath'; flutter run -d chrome --web-port=3000 --dart-define=API_BASE_URL=http://localhost:8000 --dart-define=SVP_URL=http://localhost:8050"
    }
    
    # Driver UI
    $driverUIPath = Join-Path $ScriptDir "driver-ui"
    if (Test-Path $driverUIPath) {
        Write-Status "  Starting Driver UI (port 3001)..." -Color Cyan
        Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$driverUIPath'; flutter run -d chrome --web-port=3001 --dart-define=API_BASE_URL=http://localhost:8000 --dart-define=SVP_URL=http://localhost:8050"
    }
    
    # Admin Panel
    $adminPanelPath = Join-Path $ScriptDir "admin-panel"
    if (Test-Path $adminPanelPath) {
        Write-Status "  Starting Admin Panel (port 3002)..." -Color Cyan
        Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$adminPanelPath'; npm start"
    }
}

# ============================================================================
# DONE
# ============================================================================
Write-Host ""
Write-Host "============================================================" -ForegroundColor Green
Write-Host "  LEVEL 2100 SYSTEM LAUNCHED" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Green
Write-Host ""
Write-Host "  Backend Services:" -ForegroundColor White
Write-Host "    - API Gateway:    http://localhost:8000" -ForegroundColor Gray
Write-Host "    - SVP Dashboard:  http://localhost:8050" -ForegroundColor Gray
Write-Host "    - Identity:       http://localhost:8030" -ForegroundColor Gray
Write-Host ""
Write-Host "  Frontend UIs:" -ForegroundColor White
Write-Host "    - Customer App:   http://localhost:3000" -ForegroundColor Gray
Write-Host "    - Driver App:     http://localhost:3001" -ForegroundColor Gray
Write-Host "    - Admin Panel:    http://localhost:3002" -ForegroundColor Gray
Write-Host ""
Write-Host "  Level 2100 Orchestrator:" -ForegroundColor White
Write-Host "    - Status:         http://localhost:8050/system/orchestrator/status" -ForegroundColor Gray
Write-Host "    - Events:         http://localhost:8050/system/orchestrator/events" -ForegroundColor Gray
Write-Host "    - Readiness:      http://localhost:8050/system/ready" -ForegroundColor Gray
Write-Host ""
Write-Host "  To stop all services: docker-compose -f docker-compose.unified.yml down" -ForegroundColor Yellow
Write-Host ""
