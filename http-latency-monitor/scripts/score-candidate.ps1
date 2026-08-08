[CmdletBinding()]
param(
    [ValidateSet("auto", "L1", "L2", "L3")]
    [string]$Level = "auto",

    [string]$CandidateRoot
)

$ErrorActionPreference = "Stop"
$QuestionRoot = Split-Path -Parent $PSScriptRoot
$RepositoryRoot = Split-Path -Parent $QuestionRoot
$Scorer = Join-Path $QuestionRoot "auto-judgement\auto_score.py"

if ([string]::IsNullOrWhiteSpace($CandidateRoot)) {
    $CandidateRoot = Join-Path $RepositoryRoot "candidate-http-latency"
}

$CandidatePython = Join-Path $CandidateRoot "python"
Write-Host "Scoring progressive candidate with mode $Level at $CandidatePython..." -ForegroundColor Cyan
& python $Scorer $CandidatePython --level $Level
exit $LASTEXITCODE
