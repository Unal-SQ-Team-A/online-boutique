param(
    [switch]$Deploy,
    [switch]$TearDown,
    [switch]$InstallDeps
)

$ErrorActionPreference = "Stop"
$RepoRoot = $PSScriptRoot
$TestsDir = Join-Path $RepoRoot "system-tests"

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host " Online Boutique - System Test Suite (Delivery 3)" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

$pyCmd = if (Get-Command py -ErrorAction SilentlyContinue) { "py" } elseif (Get-Command python3 -ErrorAction SilentlyContinue) { "python3" } else { "python" }

if ($Deploy) {
    Write-Host "`n[1/3] Deploying Online Boutique via Docker Compose..." -ForegroundColor Yellow
    Push-Location $RepoRoot
    try {
        docker compose up -d --build
        if ($LASTEXITCODE -ne 0) { throw "docker compose up failed." }
    } finally {
        Pop-Location
    }
}

if ($InstallDeps) {
    Write-Host "`n[2/3] Installing Python dependencies..." -ForegroundColor Yellow
    & $pyCmd -m pip install -r (Join-Path $TestsDir "requirements.txt")
    if ($LASTEXITCODE -ne 0) { throw "pip install failed." }
}

Write-Host "`n[3/3] Running pytest system suite..." -ForegroundColor Yellow
Push-Location $TestsDir
try {
    & $pyCmd -m pytest -v
    $testExit = $LASTEXITCODE
} finally {
    Pop-Location
}

if ($TearDown) {
    Write-Host "`nTearing down Docker Compose stack..." -ForegroundColor Yellow
    Push-Location $RepoRoot
    try {
        docker compose down -v
    } finally {
        Pop-Location
    }
}

exit $testExit
