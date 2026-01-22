param(
    [Parameter(ValueFromRemainingArguments=$true)]
    [string[]]$Args
)

$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Monorepo = $null
$Candidates = @()
if (-not [string]::IsNullOrWhiteSpace($env:NEXUS_MONOREPO_DIR)) {
    $Candidates += $env:NEXUS_MONOREPO_DIR
}
$Candidates += @(
    (Join-Path $Root "Maps-backend"),
    (Join-Path $Root "maps-monorepo"),
    (Join-Path $Root "Navigate-monorepo")
)

foreach ($c in $Candidates) {
    if ([string]::IsNullOrWhiteSpace($c)) {
        continue
    }
    if (-not (Test-Path -LiteralPath $c)) {
        continue
    }

    $composeFile = Join-Path $c "docker-compose.yml"
    if (Test-Path -LiteralPath $composeFile) {
        $Monorepo = $c
        break
    }
}

if (-not $Monorepo) {
    Write-Host "Could not locate monorepo folder containing docker-compose.yml. Set NEXUS_MONOREPO_DIR." -ForegroundColor Red
    exit 2
}
$DegradedFlag = Join-Path $Monorepo ".degraded"
$HealthUrl = $env:NEXUS_HEALTH_URL
if (-not $HealthUrl) { $HealthUrl = "http://localhost:8080/health" }

function Invoke-Compose {
    param([string[]]$ComposeArgs)
    Push-Location $Monorepo
    try {
        & docker compose -f docker-compose.yml -f docker-compose.override.yml @ComposeArgs
        return $LASTEXITCODE
    }
    finally {
        Pop-Location
    }
}

function Wait-Health200 {
    param([int]$TimeoutSeconds = 30)
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        try {
            $resp = Invoke-WebRequest -Uri $HealthUrl -Method GET -TimeoutSec 2 -UseBasicParsing
            if ($resp.StatusCode -eq 200) { return $true }
        }
        catch {
        }
        Start-Sleep -Seconds 1
    }
    return $false
}

if ($Args.Count -lt 1) {
    Write-Host "Usage: nexus <start|stop|restart|chaos blackout|chaos restore>" -ForegroundColor Yellow
    exit 2
}

$cmd = $Args[0]

switch ($cmd) {
    "start" {
        exit (Invoke-Compose @("up","-d","--build"))
    }
    "stop" {
        exit (Invoke-Compose @("down"))
    }
    "restart" {
        $code = Invoke-Compose @("down")
        if ($code -ne 0) { exit $code }
        exit (Invoke-Compose @("up","-d","--build"))
    }
    "chaos" {
        if ($Args.Count -lt 2) { exit 2 }
        $sub = $Args[1]
        if ($sub -eq "blackout") {
            New-Item -ItemType File -Path $DegradedFlag -Force | Out-Null
            exit (Invoke-Compose @("stop","redis"))
        }
        if ($sub -eq "restore") {
            Remove-Item -Path $DegradedFlag -Force -ErrorAction SilentlyContinue
            $code = Invoke-Compose @("start","redis")
            if ($code -ne 0) { exit $code }
            if (-not (Wait-Health200 -TimeoutSeconds 30)) { exit 1 }
            exit 0
        }
        exit 2
    }
    default {
        exit 2
    }
}
