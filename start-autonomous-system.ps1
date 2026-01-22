# Navigate Autonomous System Startup Script
# PowerShell script for Windows

Write-Host "🚀 Starting Navigate 2100 Autonomous System..." -ForegroundColor Cyan

# Check if Docker is running
$dockerRunning = docker info 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Docker is not running. Please start Docker Desktop." -ForegroundColor Red
    exit 1
}

Write-Host "✓ Docker is running" -ForegroundColor Green

# Check environment variables
if (-not (Test-Path ".env")) {
    Write-Host "⚠️  .env file not found. Creating from .env.example..." -ForegroundColor Yellow
    Copy-Item ".env.example" ".env"
    Write-Host "📝 Please configure .env with your API keys before continuing." -ForegroundColor Yellow
    Write-Host "   - DIGILOCKER_CLIENT_ID" -ForegroundColor Yellow
    Write-Host "   - DIGILOCKER_CLIENT_SECRET" -ForegroundColor Yellow
    Write-Host "   - FCM_SERVER_KEY" -ForegroundColor Yellow
    Write-Host "   - FIREBASE_PROJECT_ID" -ForegroundColor Yellow
    exit 1
}

Write-Host "✓ Environment file found" -ForegroundColor Green

# Stop any existing containers
Write-Host ""
Write-Host "🧹 Cleaning up existing containers..." -ForegroundColor Cyan
docker-compose -f docker-compose.autonomous.yml down -v 2>&1 | Out-Null

# Build images
Write-Host ""
Write-Host "🔨 Building Docker images..." -ForegroundColor Cyan
docker-compose -f docker-compose.autonomous.yml build

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Build failed" -ForegroundColor Red
    exit 1
}

Write-Host "✓ Images built successfully" -ForegroundColor Green

# Start services
Write-Host ""
Write-Host "🚢 Starting all services..." -ForegroundColor Cyan
docker-compose -f docker-compose.autonomous.yml up -d

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Failed to start services" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "✓ All services started successfully!" -ForegroundColor Green
Write-Host ""

# Display service URLs
Write-Host "📡 Service URLs:" -ForegroundColor Cyan
Write-Host "   Fleet Service (Gold Premium, POA):    http://localhost:8050" -ForegroundColor White
Write-Host "   Compliance Service:                   http://localhost:8060" -ForegroundColor White
Write-Host "   Communications Service (Push):        http://localhost:8010" -ForegroundColor White
Write-Host "   Support Service:                      http://localhost:8055" -ForegroundColor White
Write-Host "   Negotiator Engine (Bids):             http://localhost:8006" -ForegroundColor White
Write-Host "   Support Portal:                       http://localhost:8070" -ForegroundColor White
Write-Host "   Admin Panel:                          http://localhost:3001" -ForegroundColor White
Write-Host ""
Write-Host "   PostgreSQL:                           localhost:5432" -ForegroundColor White
Write-Host "   Redis:                                localhost:6379" -ForegroundColor White
Write-Host ""

# Show running containers
Write-Host "📦 Running Containers:" -ForegroundColor Cyan
docker-compose -f docker-compose.autonomous.yml ps

Write-Host ""
Write-Host "💡 Commands:" -ForegroundColor Cyan
Write-Host "   View logs:          docker-compose -f docker-compose.autonomous.yml logs -f" -ForegroundColor White
Write-Host "   Stop system:        docker-compose -f docker-compose.autonomous.yml down" -ForegroundColor White
Write-Host "   Restart service:    docker-compose -f docker-compose.autonomous.yml restart <service>" -ForegroundColor White
Write-Host ""

# Wait for services to be healthy
Write-Host "⏳ Waiting for services to be healthy..." -ForegroundColor Cyan
Start-Sleep -Seconds 10

# Check service health
$services = @(
    @{Name="Fleet Service"; Url="http://localhost:8050/health"},
    @{Name="Compliance Service"; Url="http://localhost:8060/health"},
    @{Name="Communications Service"; Url="http://localhost:8010/health"},
    @{Name="Support Service"; Url="http://localhost:8055/health"},
    @{Name="Negotiator Engine"; Url="http://localhost:8006/health"}
)

Write-Host ""
Write-Host "🏥 Health Checks:" -ForegroundColor Cyan

foreach ($service in $services) {
    try {
        $response = Invoke-WebRequest -Uri $service.Url -TimeoutSec 5 -UseBasicParsing
        if ($response.StatusCode -eq 200) {
            Write-Host "   ✓ $($service.Name)" -ForegroundColor Green
        } else {
            Write-Host "   ⚠️  $($service.Name) - Status: $($response.StatusCode)" -ForegroundColor Yellow
        }
    } catch {
        Write-Host "   ❌ $($service.Name) - Not ready yet" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "🎉 Navigate Autonomous System is running!" -ForegroundColor Green
Write-Host ""
Write-Host "🤖 Autonomous Features Active:" -ForegroundColor Cyan
Write-Host "   • ML-powered auto-approval scheduler (15 days)" -ForegroundColor White
Write-Host "   • Autonomous compliance engine with state rules" -ForegroundColor White
Write-Host "   • Real-time bid ranking with 120fps WebSocket" -ForegroundColor White
Write-Host "   • Push notifications via Firebase/FCM" -ForegroundColor White
Write-Host "   • DigiLocker OAuth integration" -ForegroundColor White
Write-Host "   • Multi-level refund approval workflow" -ForegroundColor White
Write-Host "   • Immutable audit logging (7-year retention)" -ForegroundColor White
Write-Host ""
