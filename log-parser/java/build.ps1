param([switch]$Test)
$ErrorActionPreference = 'Stop'
$javac = if ($env:JAVA_HOME) { Join-Path $env:JAVA_HOME 'bin/javac.exe' } else { (Get-Command javac -ErrorAction Stop).Source }
$java = Join-Path (Split-Path $javac -Parent) 'java.exe'
Push-Location $PSScriptRoot
try {
    $classes = Join-Path $PSScriptRoot 'target/classes'
    New-Item -ItemType Directory -Force $classes | Out-Null
    $sources = @(Get-ChildItem 'src/main/java' -Recurse -Filter '*.java' | ForEach-Object { $_.FullName })
    & $javac --release 17 -encoding UTF-8 -d $classes @sources
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    if ($Test) {
        $tests = @(Get-ChildItem 'src/test/java' -Recurse -Filter '*.java' | ForEach-Object { $_.FullName })
        $testClasses = Join-Path $PSScriptRoot 'target/test-classes'
        New-Item -ItemType Directory -Force $testClasses | Out-Null
        & $javac --release 17 -encoding UTF-8 -cp $classes -d $testClasses @tests
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        & $java '-Dfile.encoding=UTF-8' -cp "$classes;$testClasses" com.interview.logparser.EnvironmentTest
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
} finally { Pop-Location }
