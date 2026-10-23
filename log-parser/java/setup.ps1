# Windows 环境初始化脚本 — log-parser (Java)
# 用法（任选其一）:
#   双击同目录 setup.cmd，或
#   powershell -NoProfile -ExecutionPolicy Bypass -File setup.ps1
#
# 本脚本校验 JDK 后，用独立 build.ps1 编译并执行环境测试。
# 仅需 JDK 17+，不下载 Maven 或第三方依赖。

$ErrorActionPreference = "Stop"
$MinJava = 17

# ---- 1. Locate a complete JDK, including JAVA_HOME and PATH shims ----
$javaHome = $null
$javaCandidates = @()
if ($env:JAVA_HOME) { $javaCandidates += (Join-Path $env:JAVA_HOME "bin/java.exe") }
foreach ($name in @("javac", "java")) {
    $candidate = Get-Command $name -ErrorAction SilentlyContinue
    if ($candidate -and $candidate.Source -notmatch '\\WindowsApps\\') {
        $javaCandidates += (Join-Path (Split-Path $candidate.Source -Parent) "java.exe")
    }
}
foreach ($javaExe in ($javaCandidates | Select-Object -Unique)) {
    if (-not (Test-Path -LiteralPath $javaExe)) { continue }
    $previousPreference = $ErrorActionPreference
    try {
        # java and javac print versions to stderr under Windows PowerShell 5.1.
        $ErrorActionPreference = "Continue"
        $settings = (& $javaExe -XshowSettings:properties -version 2>&1 | Out-String)
        if ($LASTEXITCODE -ne 0 -or $settings -notmatch '(?m)^\s*java\.home\s*=\s*(.+)\r?$') { continue }
        $candidateHome = $Matches[1].Trim()
        $compiler = Join-Path $candidateHome "bin/javac.exe"
        if (-not (Test-Path -LiteralPath $compiler)) { continue }
        $versionText = (& $compiler -version 2>&1 | Out-String)
        if ($LASTEXITCODE -eq 0 -and $versionText -match 'javac\s+(\d+)' -and [int]$Matches[1] -ge $MinJava) {
            $javaHome = $candidateHome
            break
        }
    } catch { continue } finally { $ErrorActionPreference = $previousPreference }
}

if (-not $javaHome) {
    Write-Host "[错误] 未找到 JDK $MinJava+（javac）。注意: 仅装 JRE 或 Windows 商店占位符不够。" -ForegroundColor Red
    Write-Host "请任选其一安装后重试:" -ForegroundColor Yellow
    Write-Host "  1. https://adoptium.net/  下载 Temurin JDK 17+ LTS"
    Write-Host "  2. winget install EclipseAdoptium.Temurin.17.JDK"
    Write-Host "  3. IntelliJ IDEA / VS Code 的 Java 扩展会引导安装 JDK"
    exit 1
}

$env:JAVA_HOME = $javaHome
$env:PATH = (Join-Path $javaHome "bin") + ";" + $env:PATH

Write-Host "Setting up log-parser (Java)..." -ForegroundColor Cyan
Write-Host "JAVA_HOME = $javaHome"
$javacVer = $versionText.Trim()
Write-Host $javacVer
Write-Host "PowerShell: `$env:JAVA_HOME = '$javaHome'" -ForegroundColor Yellow

# ---- 2. Check standalone build script ----
$buildScript = Join-Path $PSScriptRoot "build.ps1"
if (-not (Test-Path $buildScript)) { Write-Error "build.ps1 missing"; exit 1 }

# ---- 3. 编译验证（首次运行 wrapper 会自动下载 Maven，需联网）----
Write-Host "Compiling with JDK only (no external dependencies)..."
Push-Location $PSScriptRoot
try {
    & (Join-Path $PSScriptRoot "build.ps1") -Test
    if ($LASTEXITCODE -ne 0) {

        Write-Host ""
        Write-Host "[错误] 编译失败。常见原因:" -ForegroundColor Red
        Write-Host "  - 请确认使用完整 JDK 17+，不是 JRE。"
        Write-Host "  - 手动重试: 在本目录执行 build.cmd -Test"
        exit 1
    }
} finally {
    Pop-Location
}

# ---- 4. 收尾提示 ----
Write-Host ""
Write-Host "Setup complete!" -ForegroundColor Green
Write-Host '运行: .\build.cmd -Test' -ForegroundColor Yellow
