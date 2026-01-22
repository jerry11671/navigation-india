# Production Cleanup Script
# Removes temporary files, dev artifacts, and reorganizes for deployment

Write-Host "🧹 Starting Production Cleanup..." -ForegroundColor Cyan

$rootDir = Split-Path -Parent $PSScriptRoot

# Directories to remove completely
$removeDirectories = @(
    "temp",
    "tmp",
    ".vscode",
    ".idea",
    "node_modules",
    ".dart_tool",
    "build",
    "dist"
)

# File patterns to remove
$removePatterns = @(
    "*.log",
    "*.pyc",
    "__pycache__",
    ".DS_Store",
    "*.tmp",
    ".env"  # Keep only .env.example
)

# Remove directories
foreach ($dir in $removeDirectories) {
    $paths = Get-ChildItem -Path $rootDir -Filter $dir -Recurse -Directory -ErrorAction SilentlyContinue
    foreach ($path in $paths) {
        Write-Host "  Removing: $($path.FullName)" -ForegroundColor Yellow
        Remove-Item -Path $path.FullName -Recurse -Force -ErrorAction SilentlyContinue
    }
}

# Remove file patterns
foreach ($pattern in $removePatterns) {
    $files = Get-ChildItem -Path $rootDir -Filter $pattern -Recurse -File -ErrorAction SilentlyContinue
    foreach ($file in $files) {
        Write-Host "  Removing: $($file.FullName)" -ForegroundColor Yellow
        Remove-Item -Path $file.FullName -Force -ErrorAction SilentlyContinue
    }
}

# Remove empty directories
Write-Host "`n📁 Removing empty directories..." -ForegroundColor Cyan
Get-ChildItem -Path $rootDir -Recurse -Directory -ErrorAction SilentlyContinue |
    Where-Object { (Get-ChildItem $_.FullName -Recurse -File).Count -eq 0 } |
    ForEach-Object {
        Write-Host "  Removing empty: $($_.FullName)" -ForegroundColor Yellow
        Remove-Item -Path $_.FullName -Force -Recurse -ErrorAction SilentlyContinue
    }

# Verify critical files exist
Write-Host "`n✅ Verifying critical files..." -ForegroundColor Cyan
$criticalFiles = @(
    "services\driver-verification-service\Dockerfile",
    "services\driver-verification-service\requirements.txt",
    "MICROSERVICES_ARCHITECTURE.md",
    "API_SETU_INTEGRATION_GUIDE.md"
)

$allExist = $true
foreach ($file in $criticalFiles) {
    $fullPath = Join-Path $rootDir $file
    if (Test-Path $fullPath) {
        Write-Host "  ✓ $file" -ForegroundColor Green
    } else {
        Write-Host "  ✗ $file (MISSING)" -ForegroundColor Red
        $allExist = $false
    }
}

if ($allExist) {
    Write-Host "`n✨ Production cleanup complete!" -ForegroundColor Green
    Write-Host "Next steps:" -ForegroundColor Cyan
    Write-Host "  1. Review MICROSERVICES_ARCHITECTURE.md" -ForegroundColor White
    Write-Host "  2. Configure .env files for each service" -ForegroundColor White
    Write-Host "  3. Run deploy\build_all_services.ps1" -ForegroundColor White
    Write-Host "  4. Deploy services in order (see deployment guide)" -ForegroundColor White
} else {
    Write-Host "`n⚠️  Some critical files are missing!" -ForegroundColor Red
    exit 1
}
