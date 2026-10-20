# Windows 环境初始化脚本 — event-scheduler (Python)
# 用法（任选其一）:
#   双击同目录 setup.cmd，或
#   powershell -NoProfile -ExecutionPolicy Bypass -File setup.ps1

$ErrorActionPreference = "Stop"
$VenvDir = Join-Path $PSScriptRoot ".venv"
$MinMajor, $MinMinor = 3, 10

function Fail($msg) {
    Write-Host ""
    Write-Host "[错误] $msg" -ForegroundColor Red
    exit 1
}

# ---- 1. 解析可用的 Python（py -3 -> python -> python3）----
$pythonExe = $null
$pythonArgs = @()
foreach ($name in @("py", "python", "python3")) {
    $cmd = Get-Command $name -ErrorAction SilentlyContinue
    if (-not $cmd) { continue }
    # Windows 商店占位符判定：路径位于 WindowsApps 下
    if ($cmd.Source -match "\\WindowsApps\\") { continue }
    try {
        $probeArgs = @("--version")
        if ($name -eq "py") { $probeArgs = @("-3", "--version") }
        $ver = & $cmd.Source @probeArgs 2>&1
        if ($LASTEXITCODE -ne 0) { continue }
        if ($ver -match "Python (\d+)\.(\d+)") {
            $maj, $min = [int]$Matches[1], [int]$Matches[2]
            if ($maj -gt $MinMajor -or ($maj -eq $MinMajor -and $min -ge $MinMinor)) {
                # py 启动器需加 -3；其余直接用解析到的可执行文件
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
    Write-Host "  3. Microsoft Store 搜索 Python 安装（真实版本，非占位符）"
    exit 1
}

Write-Host "Setting up event-scheduler (Python)..." -ForegroundColor Cyan

# ---- 2. 创建虚拟环境（幂等：已存在则复用）----
if (Test-Path (Join-Path $VenvDir "Scripts/python.exe")) {
    Write-Host "Virtual environment already exists, reusing."
} else {
    Write-Host "Creating virtual environment..."
    & $pythonExe[0] @pythonArgs -m venv $VenvDir
    if ($LASTEXITCODE -ne 0) { Fail "虚拟环境创建失败，请把上方错误信息发给面试官。" }
}

# ---- 3. 以 venv 内 python -m pip 安装依赖（不依赖 PATH pip，无需激活）----
$venvPython = Join-Path (Join-Path $VenvDir "Scripts") "python.exe"
$req = Join-Path $PSScriptRoot "requirements.txt"
if (Test-Path $req) {
    Write-Host "Installing dependencies..."
    $pipArgs = @("-m", "pip", "install", "-r", $req)
    if (Test-Path (Join-Path $PSScriptRoot "tests/conftest.py")) { $pipArgs += "pytest" }
    & $venvPython @pipArgs
    if ($LASTEXITCODE -ne 0) {
        Write-Host ""
        Write-Host "[错误] 依赖安装失败。常见原因:" -ForegroundColor Red
        Write-Host "  - 网络不通/需要代理: 配置代理后重跑本脚本"
        Write-Host "  - 公司内网: pip config set global.index-url <内部镜像> 后重跑"
        Write-Host "  - 手动安装: .\.venv\Scripts\python.exe -m pip install -r requirements.txt"
        exit 1
    }
} else {
    Write-Host "No requirements.txt found, skipping dependency install."
}

# ---- 4. 收尾提示（命令给用户自己的终端，脚本内激活不会保留）----
Write-Host ""
Write-Host "Setup complete!" -ForegroundColor Green
Write-Host "在当前终端激活虚拟环境（每次开新终端需执行一次）:" -ForegroundColor Yellow
Write-Host "  .\.venv\Scripts\Activate.ps1" -ForegroundColor Yellow
Write-Host "也可直接使用虚拟环境中的 python.exe（无需激活）:" -ForegroundColor Yellow
Write-Host "  .\.venv\Scripts\python.exe -m uvicorn main:app --port 3000" -ForegroundColor Yellow
Write-Host '激活后运行: uvicorn main:app --reload --port 3000' -ForegroundColor Yellow
