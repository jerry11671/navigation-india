# Deploy Navigate Platform to Google Cloud Platform
# Deploys services in correct order (leaf-to-root)

param(
    [string]$GcpProject = "navigate-platform",
    [string]$Version = "v1.0.0",
    [string]$Region = "us-central1",
    [switch]$DryRun = $false
)

Write-Host "🚀 Deploying Navigate Platform to GCP" -ForegroundColor Cyan
Write-Host "Project: $GcpProject" -ForegroundColor White
Write-Host "Region: $Region" -ForegroundColor White
Write-Host "Version: $Version" -ForegroundColor White
if ($DryRun) {
    Write-Host "Mode: DRY RUN (no actual deployment)" -ForegroundColor Yellow
}
Write-Host ""

# Check if gcloud is installed
if (-not (Get-Command gcloud -ErrorAction SilentlyContinue)) {
    Write-Host "❌ gcloud CLI not found. Please install Google Cloud SDK." -ForegroundColor Red
    Write-Host "   Download from: https://cloud.google.com/sdk/docs/install" -ForegroundColor White
    exit 1
}

# Verify authentication
Write-Host "🔐 Checking GCP authentication..." -ForegroundColor Cyan
$authCheck = gcloud auth list --filter=status:ACTIVE --format="value(account)" 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Not authenticated. Run: gcloud auth login" -ForegroundColor Red
    exit 1
}
Write-Host "  ✅ Authenticated as: $authCheck" -ForegroundColor Green
Write-Host ""

# Set project
Write-Host "📦 Setting GCP project..." -ForegroundColor Cyan
gcloud config set project $GcpProject
Write-Host ""

# Service deployment order (leaf to root)
$deploymentPhases = @(
    @{
        Phase = "1 - Leaf Services (No Dependencies)"
        Services = @(
            @{Name="auth-service"; Port=8001; Env=@{
                "JWT_SECRET"="CHANGE_ME"
                "JWT_EXPIRY"="3600"
                "SMS_API_KEY"="CHANGE_ME"
            }},
            @{Name="driver-verification-service"; Port=8002; Env=@{
                "API_SETU_CLIENT_ID"="CHANGE_ME"
                "API_SETU_API_KEY"="CHANGE_ME"
                "GCS_BUCKET_NAME"="navigate-driver-documents"
            }},
            @{Name="location-service"; Port=8003; Env=@{}},
            @{Name="notification-service"; Port=8004; Env=@{
                "FCM_SERVER_KEY"="CHANGE_ME"
            }}
        )
    },
    @{
        Phase = "2 - Branch Services (Depend on Leaves)"
        Services = @(
            @{Name="matching-service"; Port=8005; Env=@{}},
            @{Name="payment-service"; Port=8007; Env=@{
                "STRIPE_SECRET_KEY"="CHANGE_ME"
                "RAZORPAY_KEY_ID"="CHANGE_ME"
            }}
        )
    },
    @{
        Phase = "3 - Root Services (Depend on Everything)"
        Services = @(
            @{Name="booking-service"; Port=8006; Env=@{}}
        )
    }
)

$deployedUrls = @{}

foreach ($phase in $deploymentPhases) {
    Write-Host "═══════════════════════════════════════" -ForegroundColor Cyan
    Write-Host "PHASE $($phase.Phase)" -ForegroundColor Cyan
    Write-Host "═══════════════════════════════════════" -ForegroundColor Cyan
    Write-Host ""
    
    foreach ($service in $phase.Services) {
        $serviceName = $service.Name
        $port = $service.Port
        $imageName = "gcr.io/$GcpProject/${serviceName}:${Version}"
        
        Write-Host "📦 Deploying $serviceName..." -ForegroundColor Yellow
        Write-Host "   Image: $imageName" -ForegroundColor White
        Write-Host "   Port: $port" -ForegroundColor White
        
        if ($DryRun) {
            Write-Host "   [DRY RUN] Would deploy to Cloud Run" -ForegroundColor Gray
            $fakeUrl = "https://$serviceName-xxxxx-uc.a.run.app"
            $deployedUrls[$serviceName] = $fakeUrl
            Write-Host "   ✅ (Simulated) Deployed to: $fakeUrl" -ForegroundColor Green
        } else {
            # Build env var string
            $envVars = @("PORT=$port")
            
            # Add service-specific env vars
            foreach ($key in $service.Env.Keys) {
                $envVars += "$key=$($service.Env[$key])"
            }
            
            # Add dependency URLs
            foreach ($dep in $deployedUrls.Keys) {
                $depUrl = $deployedUrls[$dep]
                $envVarName = $dep.ToUpper().Replace("-", "_") + "_URL"
                $envVars += "$envVarName=$depUrl"
            }
            
            $envVarString = $envVars -join ","
            
            # Deploy to Cloud Run
            $deployCmd = @(
                "gcloud run deploy $serviceName",
                "--image $imageName",
                "--platform managed",
                "--region $Region",
                "--allow-unauthenticated",
                "--set-env-vars `"$envVarString`"",
                "--format=`"value(status.url)`""
            ) -join " "
            
            Write-Host "   Executing deployment..." -ForegroundColor White
            
            try {
                $serviceUrl = Invoke-Expression $deployCmd 2>&1 | Select-Object -Last 1
                
                if ($LASTEXITCODE -eq 0 -and $serviceUrl) {
                    $deployedUrls[$serviceName] = $serviceUrl.Trim()
                    Write-Host "   ✅ Deployed to: $($deployedUrls[$serviceName])" -ForegroundColor Green
                    
                    # Save URL to file
                    $urlsFile = Join-Path (Split-Path -Parent $PSScriptRoot) "deploy\.deployed_urls.json"
                    $deployedUrls | ConvertTo-Json | Set-Content $urlsFile
                } else {
                    Write-Host "   ❌ Deployment failed" -ForegroundColor Red
                    exit 1
                }
            } catch {
                Write-Host "   ❌ Deployment error: $_" -ForegroundColor Red
                exit 1
            }
        }
        
        Write-Host ""
        Start-Sleep -Seconds 2
    }
    
    Write-Host "✅ Phase complete!" -ForegroundColor Green
    Write-Host ""
}

# Summary
Write-Host "═══════════════════════════════════════" -ForegroundColor Cyan
Write-Host "Deployment Complete!" -ForegroundColor Green
Write-Host "═══════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""

if ($deployedUrls.Count -gt 0) {
    Write-Host "📝 Service URLs:" -ForegroundColor Cyan
    foreach ($key in $deployedUrls.Keys | Sort-Object) {
        Write-Host "  • ${key}: $($deployedUrls[$key])" -ForegroundColor White
    }
    Write-Host ""
}

Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "  1. Update mobile app configs with service URLs" -ForegroundColor White
Write-Host "  2. Configure custom domain (api.navigate.com)" -ForegroundColor White
Write-Host "  3. Set up API Gateway for routing" -ForegroundColor White
Write-Host "  4. Configure monitoring and alerts" -ForegroundColor White
Write-Host "  5. Run smoke tests" -ForegroundColor White
Write-Host ""

if ($DryRun) {
    Write-Host "This was a DRY RUN. To deploy for real, run without -DryRun flag." -ForegroundColor Yellow
}
