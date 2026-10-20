# Windows 环境初始化脚本 — expense-tracker (Node.js)
# 用法（任选其一）:
#   双击同目录 setup.cmd，或
#   powershell -NoProfile -ExecutionPolicy Bypass -File setup.ps1

$ErrorActionPreference = "Stop"
$MinMajor = 18
$MinVersion = [version] "$MinMajor.0.0"
if ($MinMajor -eq 20) { $MinVersion = [version] "20.6.0" }

function Fail($msg) {
    Write-Host ""
    Write-Host "[错误] $msg" -ForegroundColor Red
    exit 1
}

# ---- 1. 解析可用的 Node.js ----
$nodeExe = $null
$cmd = Get-Command node -ErrorAction SilentlyContinue
if ($cmd) {
    # Windows 商店占位符判定：路径位于 WindowsApps 下
    if ($cmd.Source -notmatch "\\WindowsApps\\") {
        try {
            $ver = & $cmd.Source --version 2>&1
            if ($LASTEXITCODE -eq 0 -and $ver -match "v(\d+)\.") {
                if ([version]($ver.Trim().TrimStart("v")) -ge $MinVersion) { $nodeExe = $cmd.Source }
            }
        } catch { }
    }
}

if (-not $nodeExe) {
    Write-Host "[错误] 未找到可用的 Node.js $MinVersion+（跳过了 Windows 商店占位符）。" -ForegroundColor Red
    Write-Host "请任选其一安装后重试:" -ForegroundColor Yellow
    Write-Host "  1. https://nodejs.org/  下载 LTS 版本"
    Write-Host "  2. winget install OpenJS.NodeJS.LTS"
    Write-Host "  3. Microsoft Store 搜索 Node.js 安装（真实版本，非占位符）"
    exit 1
}

Write-Host "Setting up expense-tracker (Node.js)..." -ForegroundColor Cyan
$nodeVer = & $nodeExe --version
Write-Host "Node.js $nodeVer ($nodeExe)"

# ---- 2. Install runtime and development dependencies; repair partial installs ----
$pkg = Join-Path $PSScriptRoot "package.json"
$hasDeps = $false
if (Test-Path $pkg) {
    $raw = Get-Content $pkg -Raw -Encoding UTF8 | ConvertFrom-Json
    foreach ($section in @("dependencies", "devDependencies")) {
        if ($raw.$section -and @($raw.$section.PSObject.Properties).Count -gt 0) { $hasDeps = $true }
    }
}
if (-not $hasDeps) {
    Write-Host "No external dependencies; npm install is unnecessary."
} else {
    # npm.cmd avoids execution-policy failures caused by npm.ps1.
    $npm = Get-Command npm.cmd -ErrorAction SilentlyContinue
    if (-not $npm) { Fail "npm.cmd not found; reinstall Node.js with npm." }
    Push-Location $PSScriptRoot
    try {
        & $npm.Source install --include=dev
        if ($LASTEXITCODE -ne 0) { Fail "npm install failed; check network/proxy/registry and retry." }
    } finally { Pop-Location }
}

# ---- 3. 收尾提示 ----
Write-Host ""
Write-Host "Setup complete!" -ForegroundColor Green
Write-Host '运行: node main.js analyze --input ../sample-data/expenses.csv' -ForegroundColor Yellow
Write-Host "如需运行测试: npm test" -ForegroundColor Yellow
