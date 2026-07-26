[CmdletBinding()]
param(
    [ValidateSet("L1", "L2", "L3")]
    [string]$Level = "L1"
)

$ErrorActionPreference = "Stop"
$CandidateRoot = Split-Path -Parent $PSScriptRoot
$Program = Join-Path $CandidateRoot "python\main.py"
$L1Fixture = Join-Path $CandidateRoot "fixtures\grouped-statistics.jsonl"
$L2Fixture = Join-Path $CandidateRoot "fixtures\slow-response.jsonl"
$L3Fixture = Join-Path $CandidateRoot "fixtures\disorder-timeout.jsonl"

Write-Host "[L1] Grouping by apiName..." -ForegroundColor Cyan
& python $Program analyze --input $L1Fixture --group-by apiName
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

Write-Host "[L1] Grouping by target..." -ForegroundColor Cyan
& python $Program analyze --input $L1Fixture --group-by target
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

if ($Level -eq "L1") {
    Write-Host "L1 sample commands completed. Inspect the JSON output and run your tests." -ForegroundColor Green
    exit 0
}

Write-Host "[L2] Percentiles and slow requests..." -ForegroundColor Cyan
& python $Program analyze --input $L2Fixture --percentiles --slow-threshold-ms 100
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

if ($Level -eq "L2") {
    Write-Host "L1-L2 sample commands completed. Inspect the JSON output and run your tests." -ForegroundColor Green
    exit 0
}

Write-Host "[L3] Disorder, deduplication, and timeout..." -ForegroundColor Cyan
& python $Program analyze --input $L3Fixture --timeout-ms 5000 --now-ms 10000
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

Write-Host "L1-L3 sample commands completed. Inspect the JSON output and run your tests." -ForegroundColor Green
exit 0
