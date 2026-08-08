[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$QuestionRoot = Split-Path -Parent $PSScriptRoot
$PythonRoot = Join-Path $QuestionRoot "python"
$Program = Join-Path $PythonRoot "main.py"
$Fixture = Join-Path $QuestionRoot "fixtures\baseline.jsonl"
$Scorer = Join-Path $QuestionRoot "auto-judgement\auto_score.py"

Write-Host "[1/3] Running baseline CLI..." -ForegroundColor Cyan
& python $Program analyze --input $Fixture
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

Write-Host "[2/3] Running unit tests..." -ForegroundColor Cyan
$testExitCode = 1
Push-Location $PythonRoot
try {
    & python -m unittest discover -s tests -v
    $testExitCode = $LASTEXITCODE
}
finally {
    Pop-Location
}
if ($testExitCode -ne 0) {
    exit $testExitCode
}

Write-Host "[3/3] Scoring baseline..." -ForegroundColor Cyan
& python $Scorer $PythonRoot --level baseline
exit $LASTEXITCODE
