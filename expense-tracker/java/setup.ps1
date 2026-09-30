# Windows 环境初始化脚本 — expense-tracker (Java)
# 用法（任选其一）:
#   双击同目录 setup.cmd，或
#   powershell -NoProfile -ExecutionPolicy Bypass -File setup.ps1
#
# 本脚本校验 JDK 后，用 Maven Wrapper（mvnw.cmd）做一次编译验证。
# Maven 本身无需预装——wrapper 首次运行会自动下载。

$ErrorActionPreference = "Stop"
$MinJava = 17

# ---- 1. 解析可用的 JDK（javac 才代表 JDK；java 可能只是 JRE/占位符）----
$javaHome = $null
foreach ($name in @("javac", "java")) {
    $cmd = Get-Command $name -ErrorAction SilentlyContinue
    if (-not $cmd) { continue }
    if ($cmd.Source -match "\\\\WindowsApps\\\\") { continue }
    try {
        $ver = & $cmd.Source -version 2>&1
        if ($ver -match 'version "(\d+)') {
            $maj = [int]$Matches[1]
            # JDK8 的版本号是 1.8 形式，主版本取第二段
            if ($maj -eq 1 -and $ver -match 'version 1\.(\d+)') { $maj = [int]$Matches[1] }
            if ($maj -ge $MinJava) {
                # JAVA_HOME 取编译器所在目录向上推（jdk/bin/javac.exe -> jdk）
                $binDir = Split-Path $cmd.Source -Parent
                $javaHome = Split-Path $binDir -Parent
                break
            }
        }
    } catch { }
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
$env:PATH = "$javaHome\\bin;" + $env:PATH

Write-Host "Setting up expense-tracker (Java)..." -ForegroundColor Cyan
Write-Host "JAVA_HOME = $javaHome"
$javacVer = & (Join-Path $javaHome "bin" "javac.exe") -version 2>&1
Write-Host "javac $javacVer"

# ---- 2. 确认 Maven Wrapper 就位 ----
$mvnw = Join-Path $PSScriptRoot "mvnw.cmd"
if (-not (Test-Path $mvnw)) {
    Write-Host "[错误] 未找到 mvnw.cmd（Maven Wrapper），请联系面试官重新打包。" -ForegroundColor Red
    exit 1
}

# ---- 3. 编译验证（首次运行 wrapper 会自动下载 Maven，需联网）----
Write-Host "Compiling (首次运行会自动下载 Maven 与依赖，需联网)..."
Push-Location $PSScriptRoot
try {
    & cmd /c "mvnw.cmd -B -q compile"
    if ($LASTEXITCODE -ne 0) {
        Pop-Location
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
Write-Host "运行: mvnw.cmd exec:java "-Dexec.args=analyze --input ../sample-data/expenses.csv"" -ForegroundColor Yellow
