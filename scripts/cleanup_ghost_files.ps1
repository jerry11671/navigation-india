# Cleanup Ghost Files Script
# Removes unused files and services

Write-Host "🗑️ Cleaning up ghost files and unused services..." -ForegroundColor Cyan

# Remove root level scripts
$filesToRemove = @(
    "dev_runner.py",
    "build_adamantium.ps1",
    "hydrate_assets.ps1",
    "launch_grid.ps1",
    "sentinel.py",
    "seed_admin.sql",
    ".support_encryption_key.local",
    "docker-compose.singularity.yml",
    "docker-compose.singularity.chaos.yml"
)

foreach ($file in $filesToRemove) {
    if (Test-Path $file) {
        Remove-Item $file -Force
        Write-Host "  ✅ Removed: $file" -ForegroundColor Green
    }
}

# Remove superseded documentation
$docsToRemove = @(
    "OPTIMIZATION_REPORT.md",
    "EXTREME_OPTIMIZATION_20K.md",
    "REVISED_COST_WITH_ZOHO.md",
    "IMPLEMENTATION_STATUS.md",
    "DEPLOYMENT_SUMMARY.md"
)

foreach ($doc in $docsToRemove) {
    if (Test-Path $doc) {
        Remove-Item $doc -Force
        Write-Host "  ✅ Removed: $doc" -ForegroundColor Green
    }
}

# Remove unused services (optional - comment out if want to keep)
# $servicesToRemove = @(
#     "communications-service",
#     "feedback-service",
#     "dispatcher-service",
#     "monitoring",
#     "god-mode-dashboard"
# )

# foreach ($service in $servicesToRemove) {
#     if (Test-Path $service) {
#         Remove-Item $service -Recurse -Force
#         Write-Host "  ✅ Removed service: $service" -ForegroundColor Green
#     }
# }

Write-Host "`n✅ Cleanup complete!" -ForegroundColor Green
Write-Host "Removed ghost files and superseded documentation" -ForegroundColor Cyan
