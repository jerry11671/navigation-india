# ============================================================================
# LEVEL 2100 UNIFIED SYSTEM LAUNCHER - DEVELOPMENT ENVIRONMENT
# ============================================================================
# Usage: .\start-all-dev.ps1 [-SkipBuild] [-BackendOnly] [-UIOnly] [-NoWait]
# 
# SVP-First Architecture:
# 1. Infrastructure (Redis, Postgres, MinIO)
# 2. SVP Orchestrator (waits until healthy)
# 3. All other services (depend on SVP)
# ============================================================================

param(
    [switch]$SkipBuild,
    [switch]$BackendOnly,
    [switch]$UIOnly,
    [switch]$NoWait
)

$ErrorActionPreference = "Continue"
$Host.UI.RawUI.WindowTitle = "Navigate Level 2100 - DEVELOPMENT"

# Environment
$ENV_FILE = ".env.dev"
$COMPOSE_FILE = "docker-compose.unified.yml"

function Write-Status {
    param([string]$Message, [string]$Color = "White")
    $timestamp = Get-Date -Format "HH:mm:ss"
    Write-Host "[$timestamp] $Message" -ForegroundColor $Color
}

function Get-ServiceStatus {
    try {
        $response = Invoke-RestMethod -Uri "http://localhost:8050/system/ready" -TimeoutSec 5 -ErrorAction SilentlyContinue
        return $response
    } catch {
        return $null
    }
}

function Wait-ForSystemReady {
    Write-Status "Level 2100 Async Event-Driven Startup Monitor" -Color Cyan
    Write-Status "Listening for service ready events..." -Color Gray
    
    $startTime = Get-Date
    $lastHealthPercent = 0
    $consecutiveReady = 0
    $maxWait = 300  # 5 minutes max for dev
    
    while ($true) {
        Start-Sleep -Seconds 3
        
        $elapsed = [math]::Round(((Get-Date) - $startTime).TotalSeconds)
        if ($elapsed -gt $maxWait) {
            Write-Status "WARNING: Timeout after ${maxWait}s - some services may not be ready" -Color Yellow
            return $false
        }
        
        $status = Get-ServiceStatus
        
        if ($null -eq $status) {
            try {
                $health = Invoke-RestMethod -Uri "http://localhost:8050/health" -TimeoutSec 2 -ErrorAction SilentlyContinue
                Write-Status "  SVP starting... (${elapsed}s)" -Color Gray
            } catch {
                Write-Status "  Waiting for SVP... (${elapsed}s)" -Color Gray
            }
            continue
        }
        
        $healthPercent = $status.health_percent
        $ready = $status.ready
        $criticalServices = $status.critical_services
        
        if ($healthPercent -ne $lastHealthPercent) {
            Write-Status "  Health: $healthPercent% (${elapsed}s elapsed)" -Color Yellow
            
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
                Write-Status "SYSTEM READY! (${elapsed}s)" -Color Green
                return $true
            }
        } else {
            $consecutiveReady = 0
        }
    }
}

# ============================================================================
# MAIN
# ============================================================================
Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  NAVIGATE LEVEL 2100 - DEVELOPMENT" -ForegroundColor Cyan
Write-Host "  SVP-First Orchestration Architecture" -ForegroundColor DarkCyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

# Load dev environment
if (Test-Path $ENV_FILE) {
    Write-Status "Loading environment from $ENV_FILE" -Color Gray
    Get-Content $ENV_FILE | ForEach-Object {
        if ($_ -match '^\s*([^#][^=]+)=(.*)$') {
            $name = $matches[1].Trim()
            $value = $matches[2].Trim()
            # Don't override existing env vars
            if (-not [Environment]::GetEnvironmentVariable($name)) {
                [Environment]::SetEnvironmentVariable($name, $value, "Process")
            }
        }
    }
}

# ============================================================================
# STEP 1: Start Backend Services (SVP-First Architecture)
# ============================================================================
if (-not $UIOnly) {
    Write-Status "[1/3] Starting Backend Services (SVP-First)..." -Color Yellow
    
    # Phase 1: Infrastructure
    Write-Status "  Phase 1: Starting infrastructure..." -Color Gray
    docker-compose -f $COMPOSE_FILE --env-file $ENV_FILE up -d titanium-redis titanium-postgres minio
    
    # Wait for infrastructure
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
    
    # Phase 2: Start SVP (the orchestrator) FIRST
    Write-Status "  Phase 2: Starting SVP orchestrator FIRST..." -Color Cyan
    if ($SkipBuild) {
        docker-compose -f $COMPOSE_FILE --env-file $ENV_FILE up -d svp
    } else {
        docker-compose -f $COMPOSE_FILE --env-file $ENV_FILE up -d --build svp
    }
    
    # Wait for SVP to be healthy before starting other services
    $svpReady = $false
    $svpWait = 0
    while (-not $svpReady -and $svpWait -lt 90) {
        Start-Sleep -Seconds 3
        $svpWait += 3
        try {
            $response = Invoke-RestMethod -Uri "http://localhost:8050/health" -TimeoutSec 3 -ErrorAction SilentlyContinue
            if ($response.status -eq "healthy") {
                $svpReady = $true
                Write-Status "  SVP orchestrator HEALTHY (${svpWait}s)" -Color Green
            } else {
                Write-Status "  Waiting for SVP... (${svpWait}s)" -Color Gray
            }
        } catch {
            Write-Status "  Waiting for SVP... (${svpWait}s)" -Color Gray
        }
    }
    
    if (-not $svpReady) {
        Write-Status "  WARNING: SVP not healthy after 90s, continuing anyway..." -Color Yellow
    }
    
    # Phase 3: Start all remaining services (they depend on SVP being healthy)
    Write-Status "  Phase 3: Starting all services (SVP will orchestrate)..." -Color Gray
    if ($SkipBuild) {
        docker-compose -f $COMPOSE_FILE --env-file $ENV_FILE up -d
    } else {
        docker-compose -f $COMPOSE_FILE --env-file $ENV_FILE up -d --build
    }
    
    Write-Status "All services starting..." -Color Green
    
    # ============================================================================
    # STEP 2: Wait for System Ready
    # ============================================================================
    if (-not $NoWait) {
        Write-Host ""
        Write-Status "[2/3] Monitoring System Readiness..." -Color Yellow
        Wait-ForSystemReady
    } else {
        Write-Status "[2/3] Skipping readiness wait (--NoWait)" -Color Yellow
    }
}

# ============================================================================
# STEP 3: Start Flutter UIs (Development)
# ============================================================================
if (-not $BackendOnly) {
    Write-Host ""
    Write-Status "[3/3] Starting Flutter UIs (Development)..." -Color Yellow
    
    $customerUIPath = Join-Path $ScriptDir "customer-ui"
    if (Test-Path $customerUIPath) {
        Write-Status "  Starting Customer UI (port 3000)..." -Color Cyan
        Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$customerUIPath'; flutter run -d chrome --web-port=3000 --dart-define=API_BASE_URL=http://localhost:8000 --dart-define=SVP_URL=http://localhost:8050 --dart-define=MAPS_API_KEY=dev_maps_key"
    }
    
    $driverUIPath = Join-Path $ScriptDir "driver-ui"
    if (Test-Path $driverUIPath) {
        Write-Status "  Starting Driver UI (port 3001)..." -Color Cyan
        Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$driverUIPath'; flutter run -d chrome --web-port=3001 --dart-define=API_BASE_URL=http://localhost:8000 --dart-define=SVP_URL=http://localhost:8050 --dart-define=MAPS_API_KEY=dev_maps_key"
    }
    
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
Write-Host "  LEVEL 2100 DEVELOPMENT SYSTEM LAUNCHED" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Green
Write-Host ""
Write-Host "  Environment: DEVELOPMENT" -ForegroundColor Yellow
Write-Host "  Config File: $ENV_FILE" -ForegroundColor Gray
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
Write-Host "  SVP Orchestrator Endpoints:" -ForegroundColor White
Write-Host "    - Health:         http://localhost:8050/health" -ForegroundColor Gray
Write-Host "    - System Ready:   http://localhost:8050/system/ready" -ForegroundColor Gray
Write-Host ""
