# ============================================================================
# LEVEL 2100 UNIFIED SYSTEM LAUNCHER - PRODUCTION ENVIRONMENT
# ============================================================================
# Usage: .\start-all-prod.ps1 [-SkipBuild] [-BackendOnly] [-NoWait]
# 
# SVP-First Architecture:
# 1. Infrastructure (Redis, Postgres, MinIO)
# 2. SVP Orchestrator (waits until healthy)
# 3. All other services (depend on SVP)
#
# IMPORTANT: Ensure .env.prod has all required secrets before running!
# ============================================================================

param(
    [switch]$SkipBuild,
    [switch]$BackendOnly,
    [switch]$NoWait
)

$ErrorActionPreference = "Stop"
$Host.UI.RawUI.WindowTitle = "Navigate Level 2100 - PRODUCTION"

# Environment
$ENV_FILE = ".env.prod"
$COMPOSE_FILE = "docker-compose.unified.yml"

function Write-Status {
    param([string]$Message, [string]$Color = "White")
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Write-Host "[$timestamp] $Message" -ForegroundColor $Color
}

function Test-RequiredEnvVars {
    $required = @(
        "REDIS_PASSWORD",
        "POSTGRES_USER",
        "POSTGRES_PASSWORD",
        "NAVIGATE_PSK",
        "NAVIGATE_JWT_SECRET",
        "JWT_SECRET"
    )
    
    $missing = @()
    foreach ($var in $required) {
        $value = [Environment]::GetEnvironmentVariable($var)
        if ([string]::IsNullOrEmpty($value) -or $value -match '^\$\{') {
            $missing += $var
        }
    }
    
    if ($missing.Count -gt 0) {
        Write-Status "FATAL: Missing required environment variables for production:" -Color Red
        $missing | ForEach-Object { Write-Host "  - $_" -ForegroundColor Red }
        Write-Host ""
        Write-Host "Please set these in .env.prod or as environment variables before running." -ForegroundColor Yellow
        exit 1
    }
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
    Write-Status "Level 2100 Production Startup Monitor" -Color Cyan
    Write-Status "Waiting for all critical services..." -Color Gray
    
    $startTime = Get-Date
    $lastHealthPercent = 0
    $consecutiveReady = 0
    $maxWait = 600  # 10 minutes max for production
    
    while ($true) {
        Start-Sleep -Seconds 5
        
        $elapsed = [math]::Round(((Get-Date) - $startTime).TotalSeconds)
        if ($elapsed -gt $maxWait) {
            Write-Status "CRITICAL: Timeout after ${maxWait}s - deployment may have failed" -Color Red
            Write-Status "Check logs: docker-compose -f $COMPOSE_FILE logs" -Color Yellow
            return $false
        }
        
        $status = Get-ServiceStatus
        
        if ($null -eq $status) {
            try {
                $health = Invoke-RestMethod -Uri "http://localhost:8050/health" -TimeoutSec 2 -ErrorAction SilentlyContinue
                Write-Status "  SVP initializing... (${elapsed}s)" -Color Gray
            } catch {
                Write-Status "  Waiting for SVP orchestrator... (${elapsed}s)" -Color Gray
            }
            continue
        }
        
        $healthPercent = $status.health_percent
        $ready = $status.ready
        $criticalServices = $status.critical_services
        
        if ($healthPercent -ne $lastHealthPercent) {
            Write-Status "  System Health: $healthPercent% (${elapsed}s elapsed)" -Color Yellow
            
            if ($criticalServices) {
                $criticalServices.PSObject.Properties | ForEach-Object {
                    $svcName = $_.Name
                    $svcUp = $_.Value
                    $icon = if ($svcUp) { "[READY]" } else { "[WAIT]" }
                    $color = if ($svcUp) { "Green" } else { "Yellow" }
                    Write-Host "    $icon $svcName" -ForegroundColor $color
                }
            }
            
            $lastHealthPercent = $healthPercent
        }
        
        if ($ready) {
            $consecutiveReady++
            if ($consecutiveReady -ge 3) {  # More strict for production
                Write-Status "PRODUCTION SYSTEM READY! (${elapsed}s)" -Color Green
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
Write-Host "============================================================" -ForegroundColor Magenta
Write-Host "  NAVIGATE LEVEL 2100 - PRODUCTION" -ForegroundColor Magenta
Write-Host "  SVP-First Orchestration Architecture" -ForegroundColor DarkMagenta
Write-Host "============================================================" -ForegroundColor Magenta
Write-Host ""

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

# Verify env file exists
if (-not (Test-Path $ENV_FILE)) {
    Write-Status "FATAL: Production environment file '$ENV_FILE' not found!" -Color Red
    Write-Status "Create .env.prod with all required secrets before deploying." -Color Yellow
    exit 1
}

# Load production environment
Write-Status "Loading production environment from $ENV_FILE" -Color Gray
Get-Content $ENV_FILE | ForEach-Object {
    if ($_ -match '^\s*([^#][^=]+)=(.*)$') {
        $name = $matches[1].Trim()
        $value = $matches[2].Trim()
        [Environment]::SetEnvironmentVariable($name, $value, "Process")
    }
}

# Validate required secrets
Write-Status "Validating production secrets..." -Color Gray
Test-RequiredEnvVars
Write-Status "  All required secrets present" -Color Green

# ============================================================================
# STEP 1: Start Backend Services (SVP-First Architecture)
# ============================================================================
Write-Status "[1/2] Starting Backend Services (SVP-First)..." -Color Yellow

# Phase 1: Infrastructure
Write-Status "  Phase 1: Starting infrastructure..." -Color Gray
docker-compose -f $COMPOSE_FILE --env-file $ENV_FILE up -d titanium-redis titanium-postgres minio

# Wait for infrastructure with strict timeout
$infraReady = $false
$infraWait = 0
while (-not $infraReady -and $infraWait -lt 120) {
    Start-Sleep -Seconds 5
    $infraWait += 5
    try {
        $redisHealth = docker inspect --format='{{.State.Health.Status}}' titanium-redis 2>$null
        $pgHealth = docker inspect --format='{{.State.Health.Status}}' titanium-postgres 2>$null
        $minioHealth = docker inspect --format='{{.State.Health.Status}}' minio 2>$null
        if ($redisHealth -eq "healthy" -and $pgHealth -eq "healthy" -and $minioHealth -eq "healthy") {
            $infraReady = $true
            Write-Status "  Infrastructure ready (${infraWait}s)" -Color Green
        } else {
            Write-Status "  Waiting for infrastructure... Redis:$redisHealth PG:$pgHealth MinIO:$minioHealth (${infraWait}s)" -Color Gray
        }
    } catch {
        Write-Status "  Waiting for infrastructure... (${infraWait}s)" -Color Gray
    }
}

if (-not $infraReady) {
    Write-Status "FATAL: Infrastructure failed to start within 120s" -Color Red
    exit 1
}

# Phase 2: Start SVP (the orchestrator) FIRST - CRITICAL FOR PRODUCTION
Write-Status "  Phase 2: Starting SVP orchestrator FIRST (CRITICAL)..." -Color Cyan
if ($SkipBuild) {
    docker-compose -f $COMPOSE_FILE --env-file $ENV_FILE up -d svp
} else {
    docker-compose -f $COMPOSE_FILE --env-file $ENV_FILE up -d --build svp
}

# Wait for SVP to be healthy - MANDATORY for production
$svpReady = $false
$svpWait = 0
while (-not $svpReady -and $svpWait -lt 120) {
    Start-Sleep -Seconds 5
    $svpWait += 5
    try {
        $response = Invoke-RestMethod -Uri "http://localhost:8050/health" -TimeoutSec 5 -ErrorAction SilentlyContinue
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
    Write-Status "FATAL: SVP orchestrator failed to start within 120s" -Color Red
    Write-Status "Check logs: docker logs svp" -Color Yellow
    exit 1
}

# Phase 3: Start all remaining services (they depend on SVP being healthy)
Write-Status "  Phase 3: Starting all services (SVP will orchestrate)..." -Color Gray
if ($SkipBuild) {
    docker-compose -f $COMPOSE_FILE --env-file $ENV_FILE up -d
} else {
    docker-compose -f $COMPOSE_FILE --env-file $ENV_FILE up -d --build
}

Write-Status "All services starting under SVP orchestration..." -Color Green

# ============================================================================
# STEP 2: Wait for System Ready (Mandatory for Production)
# ============================================================================
if (-not $NoWait) {
    Write-Host ""
    Write-Status "[2/2] Monitoring System Readiness (Production)..." -Color Yellow
    $systemReady = Wait-ForSystemReady
    
    if (-not $systemReady) {
        Write-Status "WARNING: System did not reach full readiness" -Color Yellow
        Write-Status "Some services may still be starting. Monitor SVP dashboard." -Color Yellow
    }
} else {
    Write-Status "[2/2] Skipping readiness wait (--NoWait) - NOT RECOMMENDED FOR PRODUCTION" -Color Yellow
}

# ============================================================================
# DONE
# ============================================================================
Write-Host ""
Write-Host "============================================================" -ForegroundColor Green
Write-Host "  LEVEL 2100 PRODUCTION SYSTEM DEPLOYED" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Green
Write-Host ""
Write-Host "  Environment: PRODUCTION" -ForegroundColor Magenta
Write-Host "  Config File: $ENV_FILE" -ForegroundColor Gray
Write-Host ""
Write-Host "  Backend Services:" -ForegroundColor White
Write-Host "    - API Gateway:    http://localhost:8000" -ForegroundColor Gray
Write-Host "    - SVP Dashboard:  http://localhost:8050" -ForegroundColor Gray
Write-Host "    - Identity:       http://localhost:8030" -ForegroundColor Gray
Write-Host ""
Write-Host "  SVP Orchestrator Endpoints:" -ForegroundColor White
Write-Host "    - Health:         http://localhost:8050/health" -ForegroundColor Gray
Write-Host "    - System Ready:   http://localhost:8050/system/ready" -ForegroundColor Gray
Write-Host ""
Write-Host "  IMPORTANT: Frontend UIs should be deployed separately in production" -ForegroundColor Yellow
Write-Host "  using proper build and CDN deployment pipelines." -ForegroundColor Yellow
Write-Host ""
