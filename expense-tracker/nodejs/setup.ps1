# Windows 环境初始化脚本 — expense-tracker (Node.js)
# 用法（任选其一）:
#   双击同目录 setup.cmd，或
#   powershell -NoProfile -ExecutionPolicy Bypass -File setup.ps1

$ErrorActionPreference = "Stop"
$MinMajor = 18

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
                if ([int]$Matches[1] -ge $MinMajor) { $nodeExe = $cmd.Source }
            }
        } catch { }
    }
}

if (-not $nodeExe) {
    Write-Host "[错误] 未找到可用的 Node.js $MinMajor+（跳过了 Windows 商店占位符）。" -ForegroundColor Red
    Write-Host "请任选其一安装后重试:" -ForegroundColor Yellow
    Write-Host "  1. https://nodejs.org/  下载 LTS 版本"
    Write-Host "  2. winget install OpenJS.NodeJS.LTS"
    Write-Host "  3. Microsoft Store 搜索 Node.js 安装（真实版本，非占位符）"
    exit 1
}

Write-Host "Setting up expense-tracker (Node.js)..." -ForegroundColor Cyan
$nodeVer = & $nodeExe --version
Write-Host "Node.js $nodeVer ($nodeExe)"

# ---- 2. 依赖安装（幂等；无依赖项目直接跳过）----
$pkg = Join-Path $PSScriptRoot "package.json"
$hasDeps = $false
if (Test-Path $pkg) {
    $raw = Get-Content $pkg -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($raw.dependencies -and $raw.dependencies.PSObject.Properties.Count -gt 0) { $hasDeps = $true }
}

if (-not $hasDeps) {
    Write-Host "本项目无外部依赖，无需 npm install。"
} else {
    if (Test-Path (Join-Path $PSScriptRoot "node_modules")) {
        Write-Host "node_modules already exists, skipping install (删除该目录可强制重装)."
    } else {
        Write-Host "Installing dependencies (npm install)..."
        Push-Location $PSScriptRoot
        try {
            npm install
            if ($LASTEXITCODE -ne 0) {
                Pop-Location
                Write-Host ""
                Write-Host "[错误] 依赖安装失败。常见原因:" -ForegroundColor Red
                Write-Host "  - 网络不通/需要代理: npm config set proxy / https-proxy 后重跑本脚本"
                Write-Host "  - 公司内网: npm config set registry <内部镜像> 后重跑"
                Write-Host "  - 手动安装: 在本目录执行 npm install"
                exit 1
            }
        } finally {
            Pop-Location
        }
    }
}

# ---- 3. 收尾提示 ----
Write-Host ""
Write-Host "Setup complete!" -ForegroundColor Green
Write-Host "运行: node main.js analyze --input ../sample-data/expenses.csv" -ForegroundColor Yellow
Write-Host "如需运行测试: npm test" -ForegroundColor Yellow
