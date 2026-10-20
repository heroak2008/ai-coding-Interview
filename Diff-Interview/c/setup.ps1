# Windows 环境初始化脚本 — Diff-Interview (C)
# 用法（任选其一）:
#   双击同目录 setup.cmd，或
#   powershell -NoProfile -ExecutionPolicy Bypass -File setup.ps1
#
# 本题标准构建方式是 Makefile（gcc + make）。
# Windows 上推荐在 WSL 或 MSYS2 环境中完成；本脚本负责检测并给出指引。

$ErrorActionPreference = "Stop"

Write-Host "Setting up Diff-Interview (C)..." -ForegroundColor Cyan

$gcc = Get-Command gcc -ErrorAction SilentlyContinue
$make = Get-Command make -ErrorAction SilentlyContinue
if (-not $make) { $make = Get-Command mingw32-make -ErrorAction SilentlyContinue }

if ($gcc -and $make) {
    Write-Host "检测到构建工具链:"
    Write-Host "  gcc  = $($gcc.Source)"
    Write-Host "  make = $($make.Source)"
    Write-Host "构建冒烟 (make all)..."
    Push-Location $PSScriptRoot
    try {
        & $make.Source all
        if ($LASTEXITCODE -ne 0) {

            Write-Host "[错误] make 失败，请检查上方编译错误。" -ForegroundColor Red
            exit 1
        }
        Write-Host ""
        Write-Host "Setup complete!" -ForegroundColor Green
        Write-Host "运行: make test && ./test_basic  # 详见 README.md" -ForegroundColor Yellow
    } finally {
        Pop-Location
    }
    exit 0
}

# 工具链不完整: 给指引
Write-Host "[提示] 未检测到完整的 gcc + make 工具链（当前: gcc=$([bool]$gcc), make=$([bool]$make)）。" -ForegroundColor Yellow
Write-Host ""
Write-Host "本题的 C 实现可通过以下任一方式完成:"
Write-Host "  1. WSL（推荐）: wsl --install 后在 Ubuntu 中 apt install build-essential，"
Write-Host "     然后在项目目录执行 make test"
Write-Host "  2. MSYS2: https://www.msys2.org/ 安装后 pacman -S mingw-w64-ucrt-x86_64-gcc make"
Write-Host "  3. 改做本题的 Python 版本（../python 目录），"
Write-Host "     仅标准库、无需编译器"
exit 1
