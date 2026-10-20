# Windows 环境初始化脚本 — http-latency-monitor (Python)
# 用法（任选其一）:
#   双击同目录 setup.cmd，或
#   powershell -NoProfile -ExecutionPolicy Bypass -File setup.ps1

$ErrorActionPreference = "Stop"
$MinMajor, $MinMinor = 3, 10

Write-Host "Setting up http-latency-monitor (Python)..." -ForegroundColor Cyan

# ---- 校验 Python（本项目仅标准库，无需安装依赖）----
$pythonExe = $null
$pythonArgs = @()
foreach ($name in @("py", "python", "python3")) {
    $cmd = Get-Command $name -ErrorAction SilentlyContinue
    if (-not $cmd) { continue }
    if ($cmd.Source -match "\\WindowsApps\\") { continue }
    try {
        $probeArgs = @("--version")
        if ($name -eq "py") { $probeArgs = @("-3", "--version") }
        $ver = & $cmd.Source @probeArgs 2>&1
        if ($LASTEXITCODE -eq 0 -and $ver -match "Python (\d+)\.(\d+)") {
            $maj, $min = [int]$Matches[1], [int]$Matches[2]
            if ($maj -gt $MinMajor -or ($maj -eq $MinMajor -and $min -ge $MinMinor)) {
                $pythonExe = @($cmd.Source)
                if ($name -eq "py") { $pythonArgs = @("-3") }
                break
            }
        }
    } catch { continue }
}

if (-not $pythonExe) {
    Write-Host "[错误] 未找到可用的 Python $MinMajor.$MinMinor+（跳过了 Windows 商店占位符）。" -ForegroundColor Red
    Write-Host "请任选其一安装后重试:" -ForegroundColor Yellow
    Write-Host "  1. https://www.python.org/downloads/  安装时勾选 'Add python.exe to PATH'"
    Write-Host "  2. winget install Python.Python.3.12"
    exit 1
}

Write-Host "本项目仅使用 Python 标准库，无需安装依赖。"
$smokeCode = 0
Push-Location $PSScriptRoot
try {
    & $pythonExe[0] @pythonArgs main.py --help 2>&1 | Out-Null
    $smokeCode = $LASTEXITCODE
} catch {
    $smokeCode = 1
} finally {
    Pop-Location
}
if ($smokeCode -ne 0) {
    Write-Host "[提示] CLI 冒烟检查未通过（可能尚有未实现的 TODO），这不影响环境初始化。" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Setup complete!" -ForegroundColor Green
Write-Host '运行: python main.py analyze --input ../fixtures/baseline.jsonl' -ForegroundColor Yellow
