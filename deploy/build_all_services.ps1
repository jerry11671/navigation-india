# Build All Docker Images for Navigate Platform
# This script builds all microservices in the correct order

param(
    [string]$GcpProject = "navigate-platform",
    [string]$Version = "v1.0.0",
    [switch]$Push = $false
)

Write-Host "🚀 Building Navigate Platform Services" -ForegroundColor Cyan
Write-Host "Project: $GcpProject" -ForegroundColor White
Write-Host "Version: $Version" -ForegroundColor White
Write-Host ""

$rootDir = Split-Path -Parent $PSScriptRoot
$servicesDir = Join-Path $rootDir "services"

# Service definitions (leaf services first)
$services = @(
    @{Name="auth-service"; Port=8001; Type="Leaf"},
    @{Name="driver-verification-service"; Port=8002; Type="Leaf"},
    @{Name="location-service"; Port=8003; Type="Leaf"},
    @{Name="notification-service"; Port=8004; Type="Leaf"},
    @{Name="matching-service"; Port=8005; Type="Branch"},
    @{Name="payment-service"; Port=8007; Type="Branch"},
    @{Name="booking-service"; Port=8006; Type="Root"}
)

$builtServices = @()
$failedServices = @()

foreach ($service in $services) {
    $serviceName = $service.Name
    $serviceType = $service.Type
    $serviceDir = Join-Path $servicesDir $serviceName
    
    Write-Host "📦 Building $serviceName ($serviceType)" -ForegroundColor Yellow
    
    if (-not (Test-Path $serviceDir)) {
        Write-Host "  ⚠️  Service directory not found: $serviceDir" -ForegroundColor Red
        $failedServices += $serviceName
        continue
    }
    
    # Check if Dockerfile exists
    $dockerfilePath = Join-Path $serviceDir "Dockerfile"
    if (-not (Test-Path $dockerfilePath)) {
        Write-Host "  ⚠️  Dockerfile not found in $serviceDir" -ForegroundColor Red
        $failedServices += $serviceName
        continue
    }
    
    # Build Docker image
    $imageName = "gcr.io/$GcpProject/$serviceName"
    $imageTag = "${imageName}:${Version}"
    
    Write-Host "  Building: $imageTag" -ForegroundColor White
    
    Push-Location $serviceDir
    try {
        $buildOutput = docker build -t $imageTag . 2>&1
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  ✅ Build successful" -ForegroundColor Green
            $builtServices += @{
                Name = $serviceName
                Tag = $imageTag
                Type = $serviceType
            }
            
            # Push to GCR if requested
            if ($Push) {
                Write-Host "  📤 Pushing to GCR..." -ForegroundColor Cyan
                docker push $imageTag
                
                if ($LASTEXITCODE -eq 0) {
                    Write-Host "  ✅ Push successful" -ForegroundColor Green
                } else {
                    Write-Host "  ⚠️  Push failed" -ForegroundColor Red
                }
            }
        } else {
            Write-Host "  ❌ Build failed" -ForegroundColor Red
            Write-Host $buildOutput -ForegroundColor Red
            $failedServices += $serviceName
        }
    } finally {
        Pop-Location
    }
    
    Write-Host ""
}

# Summary
Write-Host "═══════════════════════════════════════" -ForegroundColor Cyan
Write-Host "Build Summary" -ForegroundColor Cyan
Write-Host "═══════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""
Write-Host "✅ Successfully built: $($builtServices.Count)" -ForegroundColor Green
foreach ($svc in $builtServices) {
    Write-Host "  • $($svc.Name) ($($svc.Type))" -ForegroundColor White
}

if ($failedServices.Count -gt 0) {
    Write-Host ""
    Write-Host "❌ Failed to build: $($failedServices.Count)" -ForegroundColor Red
    foreach ($svc in $failedServices) {
        Write-Host "  • $svc" -ForegroundColor White
    }
}

Write-Host ""
if ($failedServices.Count -eq 0) {
    Write-Host "🎉 All services built successfully!" -ForegroundColor Green
    
    if (-not $Push) {
        Write-Host ""
        Write-Host "To push images to GCR, run:" -ForegroundColor Cyan
        Write-Host "  .\deploy\build_all_services.ps1 -Push" -ForegroundColor White
    }
    
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor Cyan
    Write-Host "  1. Configure environment variables for each service" -ForegroundColor White
    Write-Host "  2. Deploy services using: .\deploy\deploy_to_gcp.ps1" -ForegroundColor White
    Write-Host "  3. Follow deployment order in MICROSERVICES_ARCHITECTURE.md" -ForegroundColor White
} else {
    Write-Host "⚠️  Some services failed to build. Fix errors and retry." -ForegroundColor Red
    exit 1
}
