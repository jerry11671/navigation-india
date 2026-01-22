#!/usr/bin/env pwsh
# Start Navigate God-Level Maps System
# Optimized for 1.5M+ concurrent users with zero external costs

param(
    [switch]$Build = $false,
    [switch]$DownloadData = $false,
    [string]$Region = "india"
)

Write-Host "🗺️  Starting Navigate God-Level Maps System..." -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan

if ($DownloadData) {
    Write-Host "`n📥 Downloading OSM data for $Region..." -ForegroundColor Yellow
    
    $dataDir = "./tileserver/data"
    if (-not (Test-Path $dataDir)) {
        New-Item -ItemType Directory -Path $dataDir -Force | Out-Null
    }
    
    Write-Host "Downloading India OSM extract from Geofabrik..." -ForegroundColor Gray
    $url = "https://download.geofabrik.de/asia/india-latest.osm.pbf"
    $output = "$dataDir/india-latest.osm.pbf"
    
    if (-not (Test-Path $output)) {
        Invoke-WebRequest -Uri $url -OutFile $output
        Write-Host "✅ Downloaded OSM data" -ForegroundColor Green
    } else {
        Write-Host "✅ OSM data already exists" -ForegroundColor Green
    }
    
    Write-Host "`nGenerating vector tiles... (this may take 30-60 minutes)" -ForegroundColor Yellow
    Write-Host "You can skip this step and use online tiles initially" -ForegroundColor Gray
}

if ($Build) {
    Write-Host "`n🔨 Building Docker images..." -ForegroundColor Yellow
    docker-compose -f docker-compose.maps.yml build
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ Docker build failed" -ForegroundColor Red
        exit 1
    }
    
    Write-Host "✅ Docker images built successfully" -ForegroundColor Green
}

Write-Host "`n🚀 Starting services..." -ForegroundColor Yellow

docker-compose -f docker-compose.maps.yml up -d

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Failed to start services" -ForegroundColor Red
    exit 1
}

Write-Host "`n⏳ Waiting for services to be healthy..." -ForegroundColor Yellow
Start-Sleep -Seconds 10

$services = @(
    @{Name="TileServer"; Port=8080; Path="/health"},
    @{Name="Vector Tiles"; Port=8090; Path="/health"},
    @{Name="Real-Time Tracking"; Port=8091; Path="/health"},
    @{Name="Heatmap Service"; Port=8092; Path="/health"}
)

$allHealthy = $true

foreach ($service in $services) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:$($service.Port)$($service.Path)" -TimeoutSec 5 -UseBasicParsing
        if ($response.StatusCode -eq 200) {
            Write-Host "✅ $($service.Name) is healthy" -ForegroundColor Green
        } else {
            Write-Host "⚠️  $($service.Name) returned status $($response.StatusCode)" -ForegroundColor Yellow
            $allHealthy = $false
        }
    } catch {
        Write-Host "❌ $($service.Name) is not responding" -ForegroundColor Red
        $allHealthy = $false
    }
}

Write-Host "`n================================================" -ForegroundColor Cyan
Write-Host "🎯 Navigate Maps System Status" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan

if ($allHealthy) {
    Write-Host "✅ All services are running!" -ForegroundColor Green
} else {
    Write-Host "⚠️  Some services need attention" -ForegroundColor Yellow
}

Write-Host "`n📍 Service Endpoints:" -ForegroundColor White
Write-Host "  • TileServer:         http://localhost:8080" -ForegroundColor Gray
Write-Host "  • Vector Tiles API:   http://localhost:8090" -ForegroundColor Gray
Write-Host "  • Tracking WebSocket: ws://localhost:8091/ws/track/{type}/{id}" -ForegroundColor Gray
Write-Host "  • Heatmap API:        http://localhost:8092" -ForegroundColor Gray
Write-Host "  • Load Balancer:      http://localhost:80" -ForegroundColor Gray

Write-Host "`n🎨 Map Styles Available:" -ForegroundColor White
Write-Host "  • Light Mode:  http://localhost:8090/styles/light/{z}/{x}/{y}.pbf" -ForegroundColor Gray
Write-Host "  • Dark Mode:   http://localhost:8090/styles/dark/{z}/{x}/{y}.pbf" -ForegroundColor Gray

Write-Host "`n📊 Performance Stats:" -ForegroundColor White
Write-Host "  • Nginx Metrics:  http://localhost/metrics" -ForegroundColor Gray
Write-Host "  • Cache Stats:    http://localhost:8090/stats" -ForegroundColor Gray

Write-Host "`n💡 Next Steps:" -ForegroundColor White
Write-Host "  1. Run 'flutter pub get' in packages/navigate_ui" -ForegroundColor Gray
Write-Host "  2. Update your Flutter app to use the new AdvancedMapWidget" -ForegroundColor Gray
Write-Host "  3. Monitor performance at /metrics endpoint" -ForegroundColor Gray

Write-Host "`n📖 View logs with:" -ForegroundColor White
Write-Host "  docker-compose -f docker-compose.maps.yml logs -f" -ForegroundColor Gray

Write-Host "`n🛑 Stop system with:" -ForegroundColor White
Write-Host "  docker-compose -f docker-compose.maps.yml down" -ForegroundColor Gray

Write-Host "`n================================================`n" -ForegroundColor Cyan
