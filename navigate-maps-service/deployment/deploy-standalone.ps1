#!/usr/bin/env pwsh
# Deploy Navigate Maps Service (Standalone)
# Can run completely independent from main Navigate platform

param(
    [switch]$Build = $false,
    [switch]$Production = $false,
    [string]$Domain = "",
    [switch]$SSL = $false
)

Write-Host "🗺️  Deploying Navigate Maps Service (Standalone)" -ForegroundColor Cyan
Write-Host "======================================================" -ForegroundColor Cyan

$ENV_FILE = if ($Production) { ".env.production" } else { ".env.development" }

# Check if .env exists
if (-not (Test-Path $ENV_FILE)) {
    Write-Host "❌ $ENV_FILE not found. Creating from template..." -ForegroundColor Yellow
    Copy-Item ".env.example" $ENV_FILE
    Write-Host "⚠️  Please edit $ENV_FILE with your configuration" -ForegroundColor Yellow
    exit 1
}

# Load environment
Get-Content $ENV_FILE | ForEach-Object {
    if ($_ -match '^([^=]+)=(.*)$') {
        [Environment]::SetEnvironmentVariable($matches[1], $matches[2])
    }
}

if ($Build) {
    Write-Host "`n🔨 Building Docker images..." -ForegroundColor Yellow
    docker-compose -f docker-compose.standalone.yml build
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ Build failed" -ForegroundColor Red
        exit 1
    }
    
    Write-Host "✅ Build complete" -ForegroundColor Green
}

# Download OSM data if not exists
$OSM_FILE = "./osm-data/india-latest.osm.pbf"
if (-not (Test-Path $OSM_FILE)) {
    Write-Host "`n📥 Downloading India OSM data..." -ForegroundColor Yellow
    $OSM_DIR = "./osm-data"
    if (-not (Test-Path $OSM_DIR)) {
        New-Item -ItemType Directory -Path $OSM_DIR -Force | Out-Null
    }
    
    $url = "https://download.geofabrik.de/asia/india-latest.osm.pbf"
    Write-Host "Downloading from $url..." -ForegroundColor Gray
    Invoke-WebRequest -Uri $url -OutFile $OSM_FILE
    Write-Host "✅ OSM data downloaded" -ForegroundColor Green
}

# Configure domain if provided
if ($Domain) {
    Write-Host "`n🌐 Configuring domain: $Domain" -ForegroundColor Yellow
    
    # Update nginx config
    (Get-Content "./nginx.conf") -replace 'server_name _;', "server_name $Domain;" |
        Set-Content "./nginx.conf"
    
    if ($SSL) {
        Write-Host "🔒 SSL enabled. Make sure certificates are in ./ssl/" -ForegroundColor Yellow
    }
}

Write-Host "`n🚀 Starting Navigate Maps Service..." -ForegroundColor Yellow
docker-compose -f docker-compose.standalone.yml up -d

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Failed to start services" -ForegroundColor Red
    exit 1
}

Write-Host "`n⏳ Waiting for services to be healthy..." -ForegroundColor Yellow
Start-Sleep -Seconds 15

# Health checks
$services = @(
    @{Name="API Gateway"; Port=8000; Path="/health"},
    @{Name="Prometheus"; Port=9090; Path="/-/healthy"},
    @{Name="Grafana"; Port=3000; Path="/api/health"}
)

$allHealthy = $true
foreach ($service in $services) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:$($service.Port)$($service.Path)" -TimeoutSec 5 -UseBasicParsing
        if ($response.StatusCode -eq 200) {
            Write-Host "✅ $($service.Name) is healthy" -ForegroundColor Green
        } else {
            Write-Host "⚠️  $($service.Name) returned $($response.StatusCode)" -ForegroundColor Yellow
            $allHealthy = $false
        }
    } catch {
        Write-Host "❌ $($service.Name) is not responding" -ForegroundColor Red
        $allHealthy = $false
    }
}

Write-Host "`n======================================================" -ForegroundColor Cyan
Write-Host "🎯 Navigate Maps Service Status" -ForegroundColor Cyan
Write-Host "======================================================" -ForegroundColor Cyan

if ($allHealthy) {
    Write-Host "✅ All services running!" -ForegroundColor Green
} else {
    Write-Host "⚠️  Some services need attention" -ForegroundColor Yellow
}

$baseUrl = if ($Domain) { "https://$Domain" } else { "http://localhost:8000" }

Write-Host "`n📍 Service Endpoints:" -ForegroundColor White
Write-Host "  • API Gateway:        $baseUrl" -ForegroundColor Gray
Write-Host "  • Tiles API:          $baseUrl/v1/tiles/{style}/{z}/{x}/{y}.pbf" -ForegroundColor Gray
Write-Host "  • Routing API:        $baseUrl/v1/route" -ForegroundColor Gray
Write-Host "  • Geocoding API:      $baseUrl/v1/geocode" -ForegroundColor Gray
Write-Host "  • Tracking WebSocket: ws://$($Domain ?? 'localhost:8000')/v1/ws/track/{type}/{id}" -ForegroundColor Gray
Write-Host "  • Heatmap API:        $baseUrl/v1/heatmap/demand" -ForegroundColor Gray

Write-Host "`n📊 Monitoring:" -ForegroundColor White
Write-Host "  • Prometheus:         http://localhost:9090" -ForegroundColor Gray
Write-Host "  • Grafana:            http://localhost:3000 (admin/admin)" -ForegroundColor Gray

Write-Host "`n🔑 API Key Management:" -ForegroundColor White
Write-Host "  Create API key:" -ForegroundColor Gray
Write-Host "  docker exec navigate-redis redis-cli SET apikey:YOUR_KEY '{\"client_id\":\"client1\",\"tile_limit\":10000,\"route_limit\":1000}'" -ForegroundColor DarkGray

Write-Host "`n💡 Client SDK Usage:" -ForegroundColor White
Write-Host "  Flutter:" -ForegroundColor Gray
Write-Host "    final sdk = NavigateMapsSDK(NavigateMapsConfig(apiKey: 'YOUR_KEY'));" -ForegroundColor DarkGray
Write-Host "    final route = await sdk.calculateRoute(origin: origin, destination: dest);" -ForegroundColor DarkGray

Write-Host "`n📖 Documentation:" -ForegroundColor White
Write-Host "  • API Docs:           $baseUrl/docs" -ForegroundColor Gray
Write-Host "  • README:             ./README.md" -ForegroundColor Gray

Write-Host "`n🛑 Stop service:" -ForegroundColor White
Write-Host "  docker-compose -f docker-compose.standalone.yml down" -ForegroundColor Gray

Write-Host "`n🌍 White-Label Deployment:" -ForegroundColor White
Write-Host "  Clients can access at: $baseUrl" -ForegroundColor Gray
Write-Host "  Custom domain: Update DNS to point to this server" -ForegroundColor Gray
Write-Host "  SSL: Place certificates in ./ssl/" -ForegroundColor Gray

Write-Host "`n======================================================`n" -ForegroundColor Cyan

if ($Production) {
    Write-Host "🚀 PRODUCTION MODE ACTIVE" -ForegroundColor Green
    Write-Host "   - Configure firewall rules" -ForegroundColor Yellow
    Write-Host "   - Setup backup strategy" -ForegroundColor Yellow
    Write-Host "   - Enable monitoring alerts" -ForegroundColor Yellow
    Write-Host "   - Configure auto-scaling" -ForegroundColor Yellow
}
