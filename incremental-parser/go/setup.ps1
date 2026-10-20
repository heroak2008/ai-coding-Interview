# Windows 环境初始化脚本 — incremental-parser (Go)
# 用法（任选其一）:
#   双击同目录 setup.cmd，或
#   powershell -NoProfile -ExecutionPolicy Bypass -File setup.ps1

$ErrorActionPreference = "Stop"
$MinGo = 21

# ---- 1. 解析可用的 Go ----
$goExe = $null
$cmd = Get-Command go -ErrorAction SilentlyContinue
if ($cmd) {
    try {
        $ver = & $cmd.Source version 2>&1
        if ($LASTEXITCODE -eq 0 -and $ver -match "go(\d+)\.(\d+)") {
            if ([int]$Matches[1] -gt 1 -or ([int]$Matches[1] -eq 1 -and [int]$Matches[2] -ge $MinGo)) { $goExe = $cmd.Source }
        }
    } catch { }
}

if (-not $goExe) {
    Write-Host "[错误] 未找到可用的 Go 1.$MinGo+（go.mod 声明的最低版本）。" -ForegroundColor Red
    Write-Host "请任选其一安装后重试:" -ForegroundColor Yellow
    Write-Host "  1. https://go.dev/dl/  下载安装（安装器默认配置 PATH）"
    Write-Host "  2. winget install GoLang.Go"
    exit 1
}

Write-Host "Setting up incremental-parser (Go)..." -ForegroundColor Cyan
$goVer = & $goExe version
Write-Host "$goVer ($goExe)"

# ---- 2. 构建冒烟（go.mod 无外部依赖时离线可过）----
Write-Host "Building (go build)..."
Push-Location $PSScriptRoot
try {
    & $goExe build ./...
    if ($LASTEXITCODE -ne 0) {

        Write-Host ""
        Write-Host "[错误] 构建失败。常见原因:" -ForegroundColor Red
        Write-Host "  - 网络不通/需要代理: go env -w GOPROXY=https://goproxy.cn,direct（国内镜像）"
        Write-Host "  - 手动重试: 在本目录执行 go build ./..."
        exit 1
    }
} finally {
    Pop-Location
}

# ---- 3. 收尾提示 ----
Write-Host ""
Write-Host "Setup complete!" -ForegroundColor Green
Write-Host '运行: go run main.go parse events.log' -ForegroundColor Yellow
