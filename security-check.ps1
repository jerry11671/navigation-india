# Security Check Script - Navigate India Platform
# Run this before sharing code or committing to Git

Write-Host "=== Navigate India Security Check ===" -ForegroundColor Cyan
Write-Host ""

$errors = 0
$warnings = 0

# Check 1: .env file exists and is gitignored
Write-Host "[CHECK 1] Verifying .env is not in Git..." -ForegroundColor Yellow
if (Test-Path .env) {
    $gitCheck = git check-ignore .env 2>$null
    if ($gitCheck) {
        Write-Host "  ✓ .env is gitignored" -ForegroundColor Green
    } else {
        Write-Host "  ✗ ERROR: .env is NOT gitignored!" -ForegroundColor Red
        $errors++
    }
} else {
    Write-Host "  ⚠ WARNING: .env file not found (using .env.example?)" -ForegroundColor Yellow
    $warnings++
}

# Check 2: No hardcoded passwords in code
Write-Host "[CHECK 2] Scanning for hardcoded credentials..." -ForegroundColor Yellow
$patterns = @("password\s*=\s*['\"]", "api_key\s*=\s*['\"]", "secret\s*=\s*['\"]")
$foundCredentials = $false

Get-ChildItem -Path . -Recurse -Include *.py,*.js,*.ts,*.dart -Exclude node_modules,flutter,.git | ForEach-Object {
    $content = Get-Content $_.FullName -Raw
    foreach ($pattern in $patterns) {
        if ($content -match $pattern) {
            Write-Host "  ⚠ Potential credential in: $($_.FullName)" -ForegroundColor Yellow
            $foundCredentials = $true
        }
    }
}

if (-not $foundCredentials) {
    Write-Host "  ✓ No obvious hardcoded credentials found" -ForegroundColor Green
} else {
    Write-Host "  ⚠ WARNING: Review files above for hardcoded credentials" -ForegroundColor Yellow
    $warnings++
}

# Check 3: Docker files are optimized
Write-Host "[CHECK 3] Verifying Docker optimization..." -ForegroundColor Yellow
$dockerfiles = Get-ChildItem -Path . -Recurse -Filter "Dockerfile*" -Exclude node_modules,flutter | Where-Object { $_.Name -match "Dockerfile\.(prod|dev)" }
if ($dockerfiles.Count -gt 0) {
    Write-Host "  ✓ Found $($dockerfiles.Count) optimized Docker files" -ForegroundColor Green
} else {
    Write-Host "  ✗ ERROR: No Dockerfile.prod or Dockerfile.dev found!" -ForegroundColor Red
    $errors++
}

# Check 4: No test files in production images
Write-Host "[CHECK 4] Checking .dockerignore..." -ForegroundColor Yellow
if (Test-Path .dockerignore) {
    $dockerignore = Get-Content .dockerignore
    if ($dockerignore -match "test" -and $dockerignore -match "e2e") {
        Write-Host "  ✓ .dockerignore properly excludes test files" -ForegroundColor Green
    } else {
        Write-Host "  ⚠ WARNING: .dockerignore may not exclude all test files" -ForegroundColor Yellow
        $warnings++
    }
} else {
    Write-Host "  ✗ ERROR: .dockerignore not found!" -ForegroundColor Red
    $errors++
}

# Check 5: Verify no sensitive files tracked
Write-Host "[CHECK 5] Checking for sensitive files in Git..." -ForegroundColor Yellow
$sensitiveFiles = @("*.pem", "*.key", "*.crt", "service-account*.json", ".env")
$tracked = $false
foreach ($pattern in $sensitiveFiles) {
    $found = git ls-files $pattern 2>$null
    if ($found) {
        Write-Host "  ✗ ERROR: Sensitive file tracked: $found" -ForegroundColor Red
        $tracked = $true
        $errors++
    }
}
if (-not $tracked) {
    Write-Host "  ✓ No sensitive files tracked in Git" -ForegroundColor Green
}

# Check 6: Documentation up to date
Write-Host "[CHECK 6] Verifying documentation..." -ForegroundColor Yellow
$docs = @("README.md", "DEPLOYMENT.md", "ARCHITECTURE.md")
$missingDocs = $false
foreach ($doc in $docs) {
    if (-not (Test-Path $doc)) {
        Write-Host "  ✗ Missing: $doc" -ForegroundColor Red
        $missingDocs = $true
        $errors++
    }
}
if (-not $missingDocs) {
    Write-Host "  ✓ All essential documentation present" -ForegroundColor Green
}

# Summary
Write-Host ""
Write-Host "=== Security Check Summary ===" -ForegroundColor Cyan
Write-Host "Errors: $errors" -ForegroundColor $(if ($errors -eq 0) { "Green" } else { "Red" })
Write-Host "Warnings: $warnings" -ForegroundColor $(if ($warnings -eq 0) { "Green" } else { "Yellow" })
Write-Host ""

if ($errors -eq 0 -and $warnings -eq 0) {
    Write-Host "✓ All checks passed! Code is safe to share." -ForegroundColor Green
    exit 0
} elseif ($errors -eq 0) {
    Write-Host "⚠ Passed with warnings. Review warnings before sharing." -ForegroundColor Yellow
    exit 0
} else {
    Write-Host "✗ FAILED! Fix errors before sharing code." -ForegroundColor Red
    exit 1
}
