[CmdletBinding()]
param(
    [string]$Output
)

$ErrorActionPreference = "Stop"
$QuestionRoot = Split-Path -Parent $PSScriptRoot
$RepositoryRoot = Split-Path -Parent $QuestionRoot
$Packager = Join-Path $QuestionRoot "tools\prepare_candidate.py"

if ([string]::IsNullOrWhiteSpace($Output)) {
    $Output = Join-Path $RepositoryRoot "candidate-http-latency"
}

Write-Host "Preparing progressive L1-L3 candidate package..." -ForegroundColor Cyan
& python $Packager --output $Output
exit $LASTEXITCODE
