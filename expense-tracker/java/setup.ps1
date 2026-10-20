# Windows 环境初始化脚本 — expense-tracker (Java)
# 用法（任选其一）:
#   双击同目录 setup.cmd，或
#   powershell -NoProfile -ExecutionPolicy Bypass -File setup.ps1
#
# 本脚本校验 JDK 后，用 Maven Wrapper（mvnw.cmd）做一次编译验证。
# Maven 本身无需预装——wrapper 首次运行会自动下载。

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

Write-Host "Setting up expense-tracker (Java)..." -ForegroundColor Cyan
Write-Host "JAVA_HOME = $javaHome"
$javacVer = $versionText.Trim()
Write-Host $javacVer
Write-Host "PowerShell: `$env:JAVA_HOME = '$javaHome'" -ForegroundColor Yellow

# ---- 2. 确认 Maven Wrapper 就位 ----
$mvnw = Join-Path $PSScriptRoot "mvnw.cmd"
if (-not (Test-Path $mvnw) -or -not (Test-Path (Join-Path $PSScriptRoot ".mvn/wrapper/maven-wrapper.properties"))) {
    Write-Host "[错误] 未找到 mvnw.cmd（Maven Wrapper），请联系面试官重新打包。" -ForegroundColor Red
    exit 1
}

# ---- 3. 编译验证（首次运行 wrapper 会自动下载 Maven，需联网）----
Write-Host "Compiling (首次运行会自动下载 Maven 与依赖，需联网)..."
Push-Location $PSScriptRoot
try {
    & $mvnw -B -q test-compile
    if ($LASTEXITCODE -ne 0) {

        Write-Host ""
        Write-Host "[错误] 编译失败。常见原因:" -ForegroundColor Red
        Write-Host "  - 网络不通/需要代理: 配置代理后重跑（Maven 中央仓库 repo.maven.apache.org）"
        Write-Host "  - 公司内网: 在 %USERPROFILE%\\.m2\\settings.xml 配置内部镜像"
        Write-Host "  - 手动重试: 在本目录执行 mvnw.cmd compile"
        exit 1
    }
} finally {
    Pop-Location
}

# ---- 4. 收尾提示 ----
Write-Host ""
Write-Host "Setup complete!" -ForegroundColor Green
Write-Host '运行: .\mvnw.cmd exec:java "-Dexec.args=analyze --input ../sample-data/expenses.csv"' -ForegroundColor Yellow
