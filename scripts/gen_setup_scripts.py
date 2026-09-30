# -*- coding: utf-8 -*-
"""按统一模板生成 11 道题的 setup.ps1 + setup.cmd。"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# 题名 | 用法提示（两段式：激活后命令示例）
SPECS = {
    "cron-doctor":       ("cron-doctor",       'python main.py lint mycrontab'),
    "csv-query":         ("csv-query",         'python main.py select --csv data.csv --columns name,age'),
    "git-analyzer":      ("git-analyzer",      'python main.py summary  # 在任意 git 仓库目录下运行'),
    "json-diff":         ("json-diff",         'python main.py diff a.json b.json'),
    "key-value-store":   ("key-value-store",   'uvicorn main:app --reload --port 3000'),
    "log-analyzer":      ("log-analyzer",      'python main.py summary access.log'),
    "proc-monitor":      ("proc-monitor",      'python main.py inspect 1001'),
    "task-manager-api":  ("task-manager-api",  'uvicorn main:app --reload --port 3000'),
    "todo-cli":          ("todo-cli",          'python main.py add "买牛奶"'),
    "url-shortener-api": ("url-shortener-api", 'uvicorn main:app --reload --port 3000'),
    "inventory-manager": ("inventory-manager", 'uvicorn main:app --reload --port 3000'),
}

PS_TEMPLATE = '''# Windows 环境初始化脚本 — {title} (Python)
# 用法（任选其一）:
#   双击同目录 setup.cmd，或
#   powershell -NoProfile -ExecutionPolicy Bypass -File setup.ps1

$ErrorActionPreference = "Stop"
$VenvDir = Join-Path $PSScriptRoot ".venv"
$MinMajor, $MinMinor = 3, 10

function Fail($msg) {{
    Write-Host ""
    Write-Host "[错误] $msg" -ForegroundColor Red
    exit 1
}}

# ---- 1. 解析可用的 Python（py -3 -> python -> python3）----
$pythonExe = $null
foreach ($name in @("py", "python", "python3")) {{
    $cmd = Get-Command $name -ErrorAction SilentlyContinue
    if (-not $cmd) {{ continue }}
    # Windows 商店占位符判定：路径位于 WindowsApps 下
    if ($cmd.Source -match "\\\\WindowsApps\\\\") {{ continue }}
    try {{
        $ver = & $cmd.Source --version 2>&1
        if ($LASTEXITCODE -ne 0) {{ continue }}
        if ($ver -match "Python (\\d+)\\.(\\d+)") {{
            $maj, $min = [int]$Matches[1], [int]$Matches[2]
            if ($maj -gt $MinMajor -or ($maj -eq $MinMajor -and $min -ge $MinMinor)) {{
                # py 启动器需加 -3；其余直接用解析到的可执行文件
                if ($name -eq "py") {{ $pythonExe = @($cmd.Source, "-3") }}
                else {{ $pythonExe = @($cmd.Source) }}
                break
            }}
        }}
    }} catch {{ continue }}
}}

if (-not $pythonExe) {{
    Write-Host "[错误] 未找到可用的 Python $MinMajor.$MinMinor+（跳过了 Windows 商店占位符）。" -ForegroundColor Red
    Write-Host "请任选其一安装后重试:" -ForegroundColor Yellow
    Write-Host "  1. https://www.python.org/downloads/  安装时勾选 'Add python.exe to PATH'"
    Write-Host "  2. winget install Python.Python.3.12"
    Write-Host "  3. Microsoft Store 搜索 Python 安装（真实版本，非占位符）"
    exit 1
}}

Write-Host "Setting up {title} (Python)..." -ForegroundColor Cyan

# ---- 2. 创建虚拟环境（幂等：已存在则复用）----
if (Test-Path (Join-Path $VenvDir "Scripts")) {{
    Write-Host "Virtual environment already exists, reusing."
}} else {{
    Write-Host "Creating virtual environment..."
    & $pythonExe[0] $pythonExe[1..($pythonExe.Count-1)] -m venv $VenvDir
    if ($LASTEXITCODE -ne 0) {{ Fail "虚拟环境创建失败，请把上方错误信息发给面试官。" }}
}}

# ---- 3. 以 venv 内 python -m pip 安装依赖（不依赖 PATH pip，无需激活）----
$venvPython = Join-Path (Join-Path $VenvDir "Scripts") "python.exe"
$req = Join-Path $PSScriptRoot "requirements.txt"
if (Test-Path $req) {{
    Write-Host "Installing dependencies..."
    & $venvPython -m pip install -r $req
    if ($LASTEXITCODE -ne 0) {{
        Write-Host ""
        Write-Host "[错误] 依赖安装失败。常见原因:" -ForegroundColor Red
        Write-Host "  - 网络不通/需要代理: 配置代理后重跑本脚本"
        Write-Host "  - 公司内网: pip config set global.index-url <内部镜像> 后重跑"
        Write-Host "  - 手动安装: .\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt"
        exit 1
    }}
}} else {{
    Write-Host "No requirements.txt found, skipping dependency install."
}}

# ---- 4. 收尾提示（命令给用户自己的终端，脚本内激活不会保留）----
Write-Host ""
Write-Host "Setup complete!" -ForegroundColor Green
Write-Host "在当前终端激活虚拟环境（每次开新终端需执行一次）:"
Write-Host "  .\\.venv\\Scripts\\Activate.ps1" -ForegroundColor Yellow
Write-Host "若提示执行策略受限，可改用:"
Write-Host "  powershell -NoProfile -ExecutionPolicy Bypass -Command .\\.venv\\Scripts\\Activate.ps1" -ForegroundColor Yellow
Write-Host "激活后运行: {usage}" -ForegroundColor Yellow
'''

CMD_TEMPLATE = '''@echo off
rem {title} environment setup launcher (bypasses PowerShell execution policy)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1"
pause
'''

# ---- Node.js 侧 ----
# 题名 | 用法提示 | Node 门槛（test script 用 node --test 需 >=18；
# REST 题验收走 --env-file 需 >=20.6）| 是否有外部依赖
NODE_SPECS = {
    "cron-doctor":       ("cron-doctor (Node.js)",       'node index.js lint mycrontab',            18, False),
    "csv-query":         ("csv-query (Node.js)",         'node index.js select --csv data.csv --columns name,age', 18, False),
    "event-scheduler":   ("event-scheduler (Node.js)",   'node index.js  # 服务启动后见 README 端点说明', 20, True),
    "expense-tracker":   ("expense-tracker (Node.js)",   'node main.js analyze --input ../sample-data/expenses.csv', 18, False),
    "git-analyzer":      ("git-analyzer (Node.js)",      'node index.js summary  # 在任意 git 仓库目录下运行', 18, False),
    "gpa-calculator":    ("gpa-calculator (Node.js)",    'node index.js gpa  # 用法见 FEATURES.md', 18, False),
    "habit-tracker":     ("habit-tracker (Node.js)",     'node index.js habit  # 用法见 FEATURES.md', 18, False),
    "inventory-manager": ("inventory-manager (Node.js)", 'node index.js  # 服务启动后见 README 端点说明', 20, True),
    "json-diff":         ("json-diff (Node.js)",         'node index.js diff a.json b.json',         18, False),
    "key-value-store":   ("key-value-store (Node.js)",   'node index.js  # 服务启动后见 README 端点说明', 20, True),
    "log-analyzer":      ("log-analyzer (Node.js)",      'node index.js summary access.log',         18, False),
    "proc-monitor":      ("proc-monitor (Node.js)",      'node index.js inspect 1001',               18, False),
    "task-manager-api":  ("task-manager-api (Node.js)",  'node index.js  # 服务启动后见 README 端点说明', 20, True),
    "todo-cli":          ("todo-cli (Node.js)",          'node index.js add "买牛奶"',                18, False),
    "url-shortener-api": ("url-shortener-api (Node.js)", 'node index.js  # 服务启动后见 README 端点说明', 20, True),
}

NODE_PS_TEMPLATE = '''# Windows 环境初始化脚本 — {title}
# 用法（任选其一）:
#   双击同目录 setup.cmd，或
#   powershell -NoProfile -ExecutionPolicy Bypass -File setup.ps1

$ErrorActionPreference = "Stop"
$MinMajor = {min_node}

function Fail($msg) {{
    Write-Host ""
    Write-Host "[错误] $msg" -ForegroundColor Red
    exit 1
}}

# ---- 1. 解析可用的 Node.js ----
$nodeExe = $null
$cmd = Get-Command node -ErrorAction SilentlyContinue
if ($cmd) {{
    # Windows 商店占位符判定：路径位于 WindowsApps 下
    if ($cmd.Source -notmatch "\\\\WindowsApps\\\\") {{
        try {{
            $ver = & $cmd.Source --version 2>&1
            if ($LASTEXITCODE -eq 0 -and $ver -match "v(\\d+)\\.") {{
                if ([int]$Matches[1] -ge $MinMajor) {{ $nodeExe = $cmd.Source }}
            }}
        }} catch {{ }}
    }}
}}

if (-not $nodeExe) {{
    Write-Host "[错误] 未找到可用的 Node.js $MinMajor+（跳过了 Windows 商店占位符）。" -ForegroundColor Red
    Write-Host "请任选其一安装后重试:" -ForegroundColor Yellow
    Write-Host "  1. https://nodejs.org/  下载 LTS 版本"
    Write-Host "  2. winget install OpenJS.NodeJS.LTS"
    Write-Host "  3. Microsoft Store 搜索 Node.js 安装（真实版本，非占位符）"
    exit 1
}}

Write-Host "Setting up {title}..." -ForegroundColor Cyan
$nodeVer = & $nodeExe --version
Write-Host "Node.js $nodeVer ($nodeExe)"

# ---- 2. 依赖安装（幂等；无依赖项目直接跳过）----
$pkg = Join-Path $PSScriptRoot "package.json"
$hasDeps = $false
if (Test-Path $pkg) {{
    $raw = Get-Content $pkg -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($raw.dependencies -and $raw.dependencies.PSObject.Properties.Count -gt 0) {{ $hasDeps = $true }}
}}

if (-not $hasDeps) {{
    Write-Host "本项目无外部依赖，无需 npm install。"
}} else {{
    if (Test-Path (Join-Path $PSScriptRoot "node_modules")) {{
        Write-Host "node_modules already exists, skipping install (删除该目录可强制重装)."
    }} else {{
        Write-Host "Installing dependencies (npm install)..."
        Push-Location $PSScriptRoot
        try {{
            npm install
            if ($LASTEXITCODE -ne 0) {{
                Pop-Location
                Write-Host ""
                Write-Host "[错误] 依赖安装失败。常见原因:" -ForegroundColor Red
                Write-Host "  - 网络不通/需要代理: npm config set proxy / https-proxy 后重跑本脚本"
                Write-Host "  - 公司内网: npm config set registry <内部镜像> 后重跑"
                Write-Host "  - 手动安装: 在本目录执行 npm install"
                exit 1
            }}
        }} finally {{
            Pop-Location
        }}
    }}
}}

# ---- 3. 收尾提示 ----
Write-Host ""
Write-Host "Setup complete!" -ForegroundColor Green
Write-Host "运行: {usage}" -ForegroundColor Yellow
Write-Host "如需运行测试: npm test" -ForegroundColor Yellow
'''


def write_node_engines(target: Path, min_node: int) -> None:
    """package.json 注入 engines.node（已存在则更新）。"""
    import json
    pkg_path = target / "package.json"
    if not pkg_path.exists():
        return
    data = json.loads(pkg_path.read_text(encoding="utf-8"))
    data["engines"] = {"node": f">={min_node}"}
    pkg_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    for dirname, (title, usage) in SPECS.items():
        target = ROOT / dirname / "python"
        if not target.is_dir():
            print(f"SKIP missing dir: {target}")
            continue
        ps = PS_TEMPLATE.format(title=title, usage=usage)
        # UTF-8 with BOM: Windows PowerShell 5.1 对无 BOM 的 UTF-8 按 ANSI 解析，中文会乱码
        (target / "setup.ps1").write_bytes(b"\xef\xbb\xbf" + ps.encode("utf-8"))
        (target / "setup.cmd").write_bytes(CMD_TEMPLATE.format(title=title).encode("ascii"))
        print(f"OK {dirname}")

    for dirname, (title, usage, min_node, _has_deps) in NODE_SPECS.items():
        target = ROOT / dirname / "nodejs"
        if not target.is_dir():
            print(f"SKIP missing dir: {target}")
            continue
        ps = NODE_PS_TEMPLATE.format(title=title, usage=usage, min_node=min_node)
        (target / "setup.ps1").write_bytes(b"\xef\xbb\xbf" + ps.encode("utf-8"))
        (target / "setup.cmd").write_bytes(CMD_TEMPLATE.format(title=title).encode("ascii"))
        write_node_engines(target, min_node)
        print(f"OK {dirname}/nodejs (node>={min_node})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
