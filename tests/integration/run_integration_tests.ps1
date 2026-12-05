param(
    [switch]$RunMutationExperiments
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host " Online Boutique - Integration Test Suite (Delivery 2)" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

# Verify Docker is running (required for Testcontainers)
docker info --format "{{.ServerVersion}}" | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "Docker daemon is not running. Start Docker Desktop before running integration tests."
}

Write-Host "`n[1/4] S1: cartservice (.NET) <-> Redis (Testcontainers)" -ForegroundColor Yellow
dotnet test (Join-Path $PSScriptRoot "s1_cart_redis\s1_cart_redis.csproj") --verbosity normal
if ($LASTEXITCODE -ne 0) { throw "S1 integration tests failed." }

Write-Host "`n[2/4] S2: checkoutservice (Go) <-> shippingservice (Go)" -ForegroundColor Yellow
Push-Location (Join-Path $PSScriptRoot "s2_checkout_shipping")
try {
    go test -v ./...
    if ($LASTEXITCODE -ne 0) { throw "S2 integration tests failed." }
} finally {
    Pop-Location
}

Write-Host "`n[3/4] S3: Consumer-Driven Contract (frontend <-> recommendationservice)" -ForegroundColor Yellow
Push-Location (Join-Path $PSScriptRoot "s3_contract\consumer")
try {
    go test -v ./...
    if ($LASTEXITCODE -ne 0) { throw "S3 consumer contract tests failed." }
} finally {
    Pop-Location
}

$pyCmd = if (Get-Command py -ErrorAction SilentlyContinue) { "py" } elseif (Get-Command python3 -ErrorAction SilentlyContinue) { "python3" } else { "python" }
& $pyCmd -m pytest -v (Join-Path $PSScriptRoot "s3_contract\provider\test_recommendation_provider_contract.py")
if ($LASTEXITCODE -ne 0) { throw "S3 provider contract tests failed." }

Write-Host "`n[4/4] S4: Business Flow (frontend -> cartservice -> Redis)" -ForegroundColor Yellow
Push-Location (Join-Path $PSScriptRoot "s4_flow")
try {
    go test -v ./...
    if ($LASTEXITCODE -ne 0) { throw "S4 business flow tests failed." }
} finally {
    Pop-Location
}

if ($RunMutationExperiments) {
    Write-Host "`n==========================================================" -ForegroundColor Magenta
    Write-Host " Running Section 3.5 Controlled Mutation Experiments" -ForegroundColor Magenta
    Write-Host " (Each experiment is expected to FAIL when mutant is active)" -ForegroundColor Magenta
    Write-Host "==========================================================" -ForegroundColor Magenta

    $experiments = @(
        @{ Name = "EXP-MUT-01 (Interface Drift)"; Dir = (Join-Path $PSScriptRoot "s3_contract\consumer"); Env = "MUTATE_INTERFACE_DRIFT"; Test = "TestEXP_MUT_01_InterfaceDriftExperiment" },
        @{ Name = "EXP-MUT-02 (Duplicate Data)";  Dir = (Join-Path $PSScriptRoot "s3_contract\consumer"); Env = "MUTATE_DUPLICATE_RECOMMENDATION"; Test = "TestEXP_MUT_02_DuplicateDataExperiment" },
        @{ Name = "EXP-MUT-03 (Timeout Mismatch)"; Dir = (Join-Path $PSScriptRoot "s2_checkout_shipping"); Env = "MUTATE_TIMEOUT_MISMATCH"; Test = "TestEXP_MUT_03_TimeoutMismatchExperiment" }
    )

    foreach ($exp in $experiments) {
        Write-Host "`n-> Running $($exp.Name)..." -ForegroundColor Yellow
        Push-Location $exp.Dir
        $previousValue = [Environment]::GetEnvironmentVariable($exp.Env)
        try {
            Set-Item -Path ("Env:" + $exp.Env) -Value "1"
            $testOutput = & go test -v -run $exp.Test ./... 2>&1
            $testExitCode = $LASTEXITCODE
            $testOutput | ForEach-Object { Write-Host $_ }
            if ($testExitCode -eq 0) {
                throw "Mutation experiment $($exp.Name) was NOT detected (unexpected PASS)."
            }
            $joinedOutput = $testOutput -join [Environment]::NewLine
            if ($joinedOutput -notmatch [regex]::Escape("--- FAIL: $($exp.Test)")) {
                throw "Mutation experiment $($exp.Name) failed for a reason other than the expected test assertion."
            }
            Write-Host "   [KILLED] $($exp.Name) detected by integration suite." -ForegroundColor Green
        } finally {
            if ($null -eq $previousValue) {
                Remove-Item -Path ("Env:" + $exp.Env) -ErrorAction SilentlyContinue
            } else {
                Set-Item -Path ("Env:" + $exp.Env) -Value $previousValue
            }
            Pop-Location
        }
    }
}

Write-Host "`nALL INTEGRATION SUITES PASSED SUCCESSFULLY." -ForegroundColor Green
