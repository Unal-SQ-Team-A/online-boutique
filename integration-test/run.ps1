$ErrorActionPreference = "Stop"
$composeFile = Join-Path $PSScriptRoot "compose.yaml"
$testExitCode = 1

docker compose -f $composeFile down --volumes --remove-orphans
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

try {
    docker compose -f $composeFile up --build --abort-on-container-exit --exit-code-from implementation-test
    $testExitCode = $LASTEXITCODE
}
finally {
    docker compose -f $composeFile down --volumes --remove-orphans
    if ($testExitCode -eq 0 -and $LASTEXITCODE -ne 0) {
        $testExitCode = $LASTEXITCODE
    }
}

exit $testExitCode
