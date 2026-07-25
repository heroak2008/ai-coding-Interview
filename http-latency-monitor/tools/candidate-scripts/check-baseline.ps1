[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$CandidateRoot = Split-Path -Parent $PSScriptRoot
$PythonRoot = Join-Path $CandidateRoot "python"
$Program = Join-Path $PythonRoot "main.py"
$Fixture = Join-Path $CandidateRoot "fixtures\baseline.jsonl"

Write-Host "[1/2] Running baseline CLI..." -ForegroundColor Cyan
& python $Program analyze --input $Fixture
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

Write-Host "[2/2] Running unit tests..." -ForegroundColor Cyan
$testExitCode = 1
Push-Location $PythonRoot
try {
    & python -m unittest discover -s tests -v
    $testExitCode = $LASTEXITCODE
}
finally {
    Pop-Location
}

exit $testExitCode
