# -*- coding: utf-8 -*-
"""按统一模板生成各题各语言目录的 setup.ps1 + setup.cmd（Python/Node.js/Java/Go/C）。"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# maven-wrapper 模板（scripts/assets/mvnw/ 下三件套：mvnw.cmd + .mvn/wrapper/*）
MVNW_ASSETS = ROOT / "scripts" / "assets" / "mvnw"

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

PS_TEMPLATE = r'''# Windows 环境初始化脚本 — {title} (Python)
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
$pythonArgs = @()
foreach ($name in @("py", "python", "python3")) {{
    $cmd = Get-Command $name -ErrorAction SilentlyContinue
    if (-not $cmd) {{ continue }}
    # Windows 商店占位符判定：路径位于 WindowsApps 下
    if ($cmd.Source -match "\\WindowsApps\\") {{ continue }}
    try {{
        $probeArgs = @("--version")
        if ($name -eq "py") {{ $probeArgs = @("-3", "--version") }}
        $ver = & $cmd.Source @probeArgs 2>&1
        if ($LASTEXITCODE -ne 0) {{ continue }}
        if ($ver -match "Python (\d+)\.(\d+)") {{
            $maj, $min = [int]$Matches[1], [int]$Matches[2]
            if ($maj -gt $MinMajor -or ($maj -eq $MinMajor -and $min -ge $MinMinor)) {{
                # py 启动器需加 -3；其余直接用解析到的可执行文件
                $pythonExe = @($cmd.Source)
                if ($name -eq "py") {{ $pythonArgs = @("-3") }}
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
if (Test-Path (Join-Path $VenvDir "Scripts/python.exe")) {{
    Write-Host "Virtual environment already exists, reusing."
}} else {{
    Write-Host "Creating virtual environment..."
    & $pythonExe[0] @pythonArgs -m venv $VenvDir
    if ($LASTEXITCODE -ne 0) {{ Fail "虚拟环境创建失败，请把上方错误信息发给面试官。" }}
}}

# ---- 3. 以 venv 内 python -m pip 安装依赖（不依赖 PATH pip，无需激活）----
$venvPython = Join-Path (Join-Path $VenvDir "Scripts") "python.exe"
$req = Join-Path $PSScriptRoot "requirements.txt"
if (Test-Path $req) {{
    Write-Host "Installing dependencies..."
    $pipArgs = @("-m", "pip", "install", "-r", $req)
    if (Test-Path (Join-Path $PSScriptRoot "tests/conftest.py")) {{ $pipArgs += "pytest" }}
    & $venvPython @pipArgs
    if ($LASTEXITCODE -ne 0) {{
        Write-Host ""
        Write-Host "[错误] 依赖安装失败。常见原因:" -ForegroundColor Red
        Write-Host "  - 网络不通/需要代理: 配置代理后重跑本脚本"
        Write-Host "  - 公司内网: pip config set global.index-url <内部镜像> 后重跑"
        Write-Host "  - 手动安装: .\.venv\Scripts\python.exe -m pip install -r requirements.txt"
        exit 1
    }}
}} else {{
    Write-Host "No requirements.txt found, skipping dependency install."
}}

# ---- 4. 收尾提示（命令给用户自己的终端，脚本内激活不会保留）----
Write-Host ""
Write-Host "Setup complete!" -ForegroundColor Green
Write-Host "在当前终端激活虚拟环境（每次开新终端需执行一次）:"
Write-Host "  .\.venv\Scripts\Activate.ps1" -ForegroundColor Yellow
Write-Host "也可直接使用虚拟环境中的 python.exe（无需激活）:"
Write-Host "  .\.venv\Scripts\python.exe --version" -ForegroundColor Yellow
Write-Host '激活后运行: {usage}' -ForegroundColor Yellow
'''

CMD_TEMPLATE = r'''@echo off
setlocal
rem {title} environment setup launcher
pushd "%~dp0"
if errorlevel 1 exit /b 1
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1"
set "_setup_exit=%errorlevel%"
popd
if /i not "%~1"=="--no-pause" pause
exit /b %_setup_exit%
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
    "log-parser":        ("log-parser (Node.js)",        'node index.js --help',                    18, False),
    "proc-monitor":      ("proc-monitor (Node.js)",      'node index.js inspect 1001',               18, False),
    "task-manager-api":  ("task-manager-api (Node.js)",  'node index.js  # 服务启动后见 README 端点说明', 20, True),
    "todo-cli":          ("todo-cli (Node.js)",          'node index.js add "买牛奶"',                18, False),
    "url-shortener-api": ("url-shortener-api (Node.js)", 'node index.js  # 服务启动后见 README 端点说明', 20, True),
}

NODE_PS_TEMPLATE = r'''# Windows 环境初始化脚本 — {title}
# 用法（任选其一）:
#   双击同目录 setup.cmd，或
#   powershell -NoProfile -ExecutionPolicy Bypass -File setup.ps1

$ErrorActionPreference = "Stop"
$MinMajor = {min_node}
$MinVersion = [version] "$MinMajor.0.0"
if ($MinMajor -eq 20) {{ $MinVersion = [version] "20.6.0" }}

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
    if ($cmd.Source -notmatch "\\WindowsApps\\") {{
        try {{
            $ver = & $cmd.Source --version 2>&1
            if ($LASTEXITCODE -eq 0 -and $ver -match "v(\d+)\.") {{
                if ([version]($ver.Trim().TrimStart("v")) -ge $MinVersion) {{ $nodeExe = $cmd.Source }}
            }}
        }} catch {{ }}
    }}
}}

if (-not $nodeExe) {{
    Write-Host "[错误] 未找到可用的 Node.js $MinVersion+（跳过了 Windows 商店占位符）。" -ForegroundColor Red
    Write-Host "请任选其一安装后重试:" -ForegroundColor Yellow
    Write-Host "  1. https://nodejs.org/  下载 LTS 版本"
    Write-Host "  2. winget install OpenJS.NodeJS.LTS"
    Write-Host "  3. Microsoft Store 搜索 Node.js 安装（真实版本，非占位符）"
    exit 1
}}

Write-Host "Setting up {title}..." -ForegroundColor Cyan
$nodeVer = & $nodeExe --version
Write-Host "Node.js $nodeVer ($nodeExe)"

# ---- 2. Install runtime and development dependencies; repair partial installs ----
$pkg = Join-Path $PSScriptRoot "package.json"
$hasDeps = $false
if (Test-Path $pkg) {{
    $raw = Get-Content $pkg -Raw -Encoding UTF8 | ConvertFrom-Json
    foreach ($section in @("dependencies", "devDependencies")) {{
        if ($raw.$section -and @($raw.$section.PSObject.Properties).Count -gt 0) {{ $hasDeps = $true }}
    }}
}}
if (-not $hasDeps) {{
    Write-Host "No external dependencies; npm install is unnecessary."
}} else {{
    # npm.cmd avoids execution-policy failures caused by npm.ps1.
    $npm = Get-Command npm.cmd -ErrorAction SilentlyContinue
    if (-not $npm) {{ Fail "npm.cmd not found; reinstall Node.js with npm." }}
    Push-Location $PSScriptRoot
    try {{
        & $npm.Source install --include=dev
        if ($LASTEXITCODE -ne 0) {{ Fail "npm install failed; check network/proxy/registry and retry." }}
    }} finally {{ Pop-Location }}
}}

# ---- 3. 收尾提示 ----
Write-Host ""
Write-Host "Setup complete!" -ForegroundColor Green
Write-Host '运行: {usage}' -ForegroundColor Yellow
Write-Host "如需运行测试: npm test" -ForegroundColor Yellow
'''


def write_node_engines(target: Path, min_node: int) -> None:
    """package.json 注入 engines.node（已存在则更新）。"""
    import json
    pkg_path = target / "package.json"
    if not pkg_path.exists():
        return
    data = json.loads(pkg_path.read_text(encoding="utf-8"))
    data.setdefault("engines", {})["node"] = ">=20.6.0" if min_node == 20 else f">={min_node}"
    pkg_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lock_path = target / "package-lock.json"
    if lock_path.exists():
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        package_root = lock.get("packages", {}).get("")
        if package_root is not None:
            package_root.setdefault("engines", {})["node"] = data["engines"]["node"]
            lock_path.write_text(json.dumps(lock, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ---- Java 侧 ----
# 题名 | 用法提示 | 构建启动命令
JAVA_SPECS = {
    "log-parser":        ("log-parser (Java)",        '.\\build.cmd -Test'),
    "gpa-calculator":    ("gpa-calculator (Java)",    '.\\mvnw.cmd exec:java "-Dexec.args=calc"'),
    "habit-tracker":     ("habit-tracker (Java)",     '.\\mvnw.cmd exec:java "-Dexec.args=habit"  # 参数见 FEATURES.md'),
    "expense-tracker":   ("expense-tracker (Java)",   '.\\mvnw.cmd exec:java "-Dexec.args=analyze --input ../sample-data/expenses.csv"'),
    "key-value-store":   ("key-value-store (Java)",   '.\\mvnw.cmd spring-boot:run  # 默认端口 3000'),
    "task-manager-api":  ("task-manager-api (Java)",  '.\\mvnw.cmd spring-boot:run  # 默认端口 3000'),
    "url-shortener-api": ("url-shortener-api (Java)", '.\\mvnw.cmd spring-boot:run  # 默认端口 3000'),
}

JAVA_PS_TEMPLATE = r'''# Windows 环境初始化脚本 — {title}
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
if ($env:JAVA_HOME) {{ $javaCandidates += (Join-Path $env:JAVA_HOME "bin/java.exe") }}
foreach ($name in @("javac", "java")) {{
    $candidate = Get-Command $name -ErrorAction SilentlyContinue
    if ($candidate -and $candidate.Source -notmatch '\\WindowsApps\\') {{
        $javaCandidates += (Join-Path (Split-Path $candidate.Source -Parent) "java.exe")
    }}
}}
foreach ($javaExe in ($javaCandidates | Select-Object -Unique)) {{
    if (-not (Test-Path -LiteralPath $javaExe)) {{ continue }}
    $previousPreference = $ErrorActionPreference
    try {{
        # java and javac print versions to stderr under Windows PowerShell 5.1.
        $ErrorActionPreference = "Continue"
        $settings = (& $javaExe -XshowSettings:properties -version 2>&1 | Out-String)
        if ($LASTEXITCODE -ne 0 -or $settings -notmatch '(?m)^\s*java\.home\s*=\s*(.+)\r?$') {{ continue }}
        $candidateHome = $Matches[1].Trim()
        $compiler = Join-Path $candidateHome "bin/javac.exe"
        if (-not (Test-Path -LiteralPath $compiler)) {{ continue }}
        $versionText = (& $compiler -version 2>&1 | Out-String)
        if ($LASTEXITCODE -eq 0 -and $versionText -match 'javac\s+(\d+)' -and [int]$Matches[1] -ge $MinJava) {{
            $javaHome = $candidateHome
            break
        }}
    }} catch {{ continue }} finally {{ $ErrorActionPreference = $previousPreference }}
}}

if (-not $javaHome) {{
    Write-Host "[错误] 未找到 JDK $MinJava+（javac）。注意: 仅装 JRE 或 Windows 商店占位符不够。" -ForegroundColor Red
    Write-Host "请任选其一安装后重试:" -ForegroundColor Yellow
    Write-Host "  1. https://adoptium.net/  下载 Temurin JDK 17+ LTS"
    Write-Host "  2. winget install EclipseAdoptium.Temurin.17.JDK"
    Write-Host "  3. IntelliJ IDEA / VS Code 的 Java 扩展会引导安装 JDK"
    exit 1
}}

$env:JAVA_HOME = $javaHome
$env:PATH = (Join-Path $javaHome "bin") + ";" + $env:PATH

Write-Host "Setting up {title}..." -ForegroundColor Cyan
Write-Host "JAVA_HOME = $javaHome"
$javacVer = $versionText.Trim()
Write-Host $javacVer
Write-Host "PowerShell: `$env:JAVA_HOME = '$javaHome'" -ForegroundColor Yellow

# ---- 2. 确认 Maven Wrapper 就位 ----
$mvnw = Join-Path $PSScriptRoot "mvnw.cmd"
if (-not (Test-Path $mvnw) -or -not (Test-Path (Join-Path $PSScriptRoot ".mvn/wrapper/maven-wrapper.properties"))) {{
    Write-Host "[错误] 未找到 mvnw.cmd（Maven Wrapper），请联系面试官重新打包。" -ForegroundColor Red
    exit 1
}}

# ---- 3. 编译验证（首次运行 wrapper 会自动下载 Maven，需联网）----
Write-Host "Compiling (首次运行会自动下载 Maven 与依赖，需联网)..."
Push-Location $PSScriptRoot
try {{
    & $mvnw -B -q test-compile
    if ($LASTEXITCODE -ne 0) {{

        Write-Host ""
        Write-Host "[错误] 编译失败。常见原因:" -ForegroundColor Red
        Write-Host "  - 网络不通/需要代理: 配置代理后重跑（Maven 中央仓库 repo.maven.apache.org）"
        Write-Host "  - 公司内网: 在 %USERPROFILE%\\.m2\\settings.xml 配置内部镜像"
        Write-Host "  - 手动重试: 在本目录执行 mvnw.cmd compile"
        exit 1
    }}
}} finally {{
    Pop-Location
}}

# ---- 4. 收尾提示 ----
Write-Host ""
Write-Host "Setup complete!" -ForegroundColor Green
Write-Host '运行: {usage}' -ForegroundColor Yellow
'''


def render_java_setup(title: str, usage: str, direct_jdk: bool = False) -> str:
    """Log Parser uses a JDK-only build while retaining optional Maven support."""
    script = JAVA_PS_TEMPLATE.format(title=title, usage=usage)
    if direct_jdk:
        script = script.replace('# 本脚本校验 JDK 后，用 Maven Wrapper（mvnw.cmd）做一次编译验证。', '# 本脚本校验 JDK 后，用独立 build.ps1 编译并执行环境测试。')
        script = script.replace('# Maven 本身无需预装——wrapper 首次运行会自动下载。', '# 仅需 JDK 17+，不下载 Maven 或第三方依赖。')
        start = script.index('# ---- 2. 确认 Maven Wrapper 就位 ----')
        end = script.index('# ---- 3. 编译验证', start)
        script = script[:start] + '''# ---- 2. Check standalone build script ----
$buildScript = Join-Path $PSScriptRoot "build.ps1"
if (-not (Test-Path $buildScript)) { Write-Error "build.ps1 missing"; exit 1 }

''' + script[end:]
        script = script.replace('& $mvnw -B -q test-compile', '& (Join-Path $PSScriptRoot "build.ps1") -Test')
        script = script.replace('Compiling (首次运行会自动下载 Maven 与依赖，需联网)...', 'Compiling with JDK only (no external dependencies)...')
        script = script.replace('  - 网络不通/需要代理: 配置代理后重跑（Maven 中央仓库 repo.maven.apache.org）', '  - 请确认使用完整 JDK 17+，不是 JRE。')
        script = script.replace('  - 手动重试: 在本目录执行 mvnw.cmd compile', '  - 手动重试: 在本目录执行 build.cmd -Test')
        script = '\n'.join(line for line in script.splitlines() if 'settings.xml' not in line) + '\n'
    return script


def deploy_mvnw(target: Path) -> None:
    """把 maven-wrapper 三件套复制进题目 java/ 目录。"""
    import shutil
    if not MVNW_ASSETS.exists():
        print(f"WARN mvnw assets missing: {MVNW_ASSETS}")
        return
    shutil.copy2(MVNW_ASSETS / "mvnw.cmd", target / "mvnw.cmd")
    wrapper_dir = target / ".mvn" / "wrapper"
    wrapper_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(MVNW_ASSETS / ".mvn" / "wrapper" / "maven-wrapper.jar",
                 wrapper_dir / "maven-wrapper.jar")
    props = wrapper_dir / "maven-wrapper.properties"
    if not props.exists():
        props.write_text(
            "distributionUrl=https://repo.maven.apache.org/maven2/org/apache/maven/"
            "apache-maven/3.9.9/apache-maven-3.9.9-bin.zip\n"
            "wrapperUrl=https://repo.maven.apache.org/maven2/org/apache/maven/wrapper/"
            "maven-wrapper/3.3.2/maven-wrapper-3.3.2.jar\n",
            encoding="utf-8",
        )


# ---- Go 侧 ----
GO_SPECS = {
    "incremental-parser": ("incremental-parser (Go)", 'go run main.go parse events.log'),
    "schema-validator":   ("schema-validator (Go)",   'go run main.go  # 用法见 FEATURES.md'),
}

GO_PS_TEMPLATE = r'''# Windows 环境初始化脚本 — {title}
# 用法（任选其一）:
#   双击同目录 setup.cmd，或
#   powershell -NoProfile -ExecutionPolicy Bypass -File setup.ps1

$ErrorActionPreference = "Stop"
$MinGo = 21

# ---- 1. 解析可用的 Go ----
$goExe = $null
$cmd = Get-Command go -ErrorAction SilentlyContinue
if ($cmd) {{
    try {{
        $ver = & $cmd.Source version 2>&1
        if ($LASTEXITCODE -eq 0 -and $ver -match "go(\d+)\.(\d+)") {{
            if ([int]$Matches[1] -gt 1 -or ([int]$Matches[1] -eq 1 -and [int]$Matches[2] -ge $MinGo)) {{ $goExe = $cmd.Source }}
        }}
    }} catch {{ }}
}}

if (-not $goExe) {{
    Write-Host "[错误] 未找到可用的 Go 1.$MinGo+（go.mod 声明的最低版本）。" -ForegroundColor Red
    Write-Host "请任选其一安装后重试:" -ForegroundColor Yellow
    Write-Host "  1. https://go.dev/dl/  下载安装（安装器默认配置 PATH）"
    Write-Host "  2. winget install GoLang.Go"
    exit 1
}}

Write-Host "Setting up {title}..." -ForegroundColor Cyan
$goVer = & $goExe version
Write-Host "$goVer ($goExe)"

# ---- 2. 构建冒烟（go.mod 无外部依赖时离线可过）----
Write-Host "Building (go build)..."
Push-Location $PSScriptRoot
try {{
    & $goExe build ./...
    if ($LASTEXITCODE -ne 0) {{

        Write-Host ""
        Write-Host "[错误] 构建失败。常见原因:" -ForegroundColor Red
        Write-Host "  - 网络不通/需要代理: go env -w GOPROXY=https://goproxy.cn,direct（国内镜像）"
        Write-Host "  - 手动重试: 在本目录执行 go build ./..."
        exit 1
    }}
}} finally {{
    Pop-Location
}}

# ---- 3. 收尾提示 ----
Write-Host ""
Write-Host "Setup complete!" -ForegroundColor Green
Write-Host '运行: {usage}' -ForegroundColor Yellow
'''


# ---- C 侧（Comm/Diff 的 c-* 目录，Makefile 构建）----
C_SPECS = {
    "Comm-Interview/c": ("Comm-Interview (C)", 'make test && ./test_basic  # 详见 README.md'),
    "Diff-Interview/c": ("Diff-Interview (C)", 'make test && ./test_basic  # 详见 README.md'),
}

C_PS_TEMPLATE = r'''# Windows 环境初始化脚本 — {title}
# 用法（任选其一）:
#   双击同目录 setup.cmd，或
#   powershell -NoProfile -ExecutionPolicy Bypass -File setup.ps1
#
# 本题标准构建方式是 Makefile（gcc + make）。
# Windows 上推荐在 WSL 或 MSYS2 环境中完成；本脚本负责检测并给出指引。

$ErrorActionPreference = "Stop"

Write-Host "Setting up {title}..." -ForegroundColor Cyan

$gcc = Get-Command gcc -ErrorAction SilentlyContinue
$make = Get-Command make -ErrorAction SilentlyContinue
if (-not $make) {{ $make = Get-Command mingw32-make -ErrorAction SilentlyContinue }}

if ($gcc -and $make) {{
    Write-Host "检测到构建工具链:"
    Write-Host "  gcc  = $($gcc.Source)"
    Write-Host "  make = $($make.Source)"
    Write-Host "构建冒烟 (make all)..."
    Push-Location $PSScriptRoot
    try {{
        & $make.Source all
        if ($LASTEXITCODE -ne 0) {{

            Write-Host "[错误] make 失败，请检查上方编译错误。" -ForegroundColor Red
            exit 1
        }}
        Write-Host ""
        Write-Host "Setup complete!" -ForegroundColor Green
        Write-Host "运行: {usage}" -ForegroundColor Yellow
    }} finally {{
        Pop-Location
    }}
    exit 0
}}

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
'''


# ---- Comm/Diff Python 侧（纯标准库，轻量 setup）----
PY_LITE_SPECS = {
    "Comm-Interview/python": ("Comm-Interview (Python)", 'python -m unittest discover -s tests -v'),
    "Diff-Interview/python": ("Diff-Interview (Python)", 'python -m unittest discover -s tests -v'),
}

PY_LITE_PS_TEMPLATE = r'''# Windows 环境初始化脚本 — {title}
# 用法（任选其一）:
#   双击同目录 setup.cmd，或
#   powershell -NoProfile -ExecutionPolicy Bypass -File setup.ps1

$ErrorActionPreference = "Stop"
$MinMajor, $MinMinor = 3, 10

Write-Host "Setting up {title}..." -ForegroundColor Cyan

# ---- 校验 Python（本项目仅标准库，无需安装依赖）----
$pythonExe = $null
$pythonArgs = @()
foreach ($name in @("py", "python", "python3")) {{
    $cmd = Get-Command $name -ErrorAction SilentlyContinue
    if (-not $cmd) {{ continue }}
    if ($cmd.Source -match "\\WindowsApps\\") {{ continue }}
    try {{
        $probeArgs = @("--version")
        if ($name -eq "py") {{ $probeArgs = @("-3", "--version") }}
        $ver = & $cmd.Source @probeArgs 2>&1
        if ($LASTEXITCODE -eq 0 -and $ver -match "Python (\d+)\.(\d+)") {{
            $maj, $min = [int]$Matches[1], [int]$Matches[2]
            if ($maj -gt $MinMajor -or ($maj -eq $MinMajor -and $min -ge $MinMinor)) {{
                $pythonExe = @($cmd.Source)
                if ($name -eq "py") {{ $pythonArgs = @("-3") }}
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
    exit 1
}}

Write-Host "本项目仅使用 Python 标准库，无需安装依赖。"
Push-Location $PSScriptRoot
try {{
    & $pythonExe[0] @pythonArgs -c "import src; print('src 包导入正常')"
    if ($LASTEXITCODE -ne 0) {{
        Write-Host "[提示] src 包导入检查未通过（可能尚有未实现的 TODO），这不影响环境初始化。" -ForegroundColor Yellow
    }}
}} finally {{
    Pop-Location
}}

Write-Host ""
Write-Host "Setup complete!" -ForegroundColor Green
Write-Host '运行测试: {usage}' -ForegroundColor Yellow
'''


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

    for dirname, (title, usage) in JAVA_SPECS.items():
        target = ROOT / dirname / "java"
        if not target.is_dir():
            print(f"SKIP missing dir: {target}")
            continue
        ps = render_java_setup(title, usage, direct_jdk=dirname == 'log-parser')
        (target / "setup.ps1").write_bytes(b"\xef\xbb\xbf" + ps.encode("utf-8"))
        (target / "setup.cmd").write_bytes(CMD_TEMPLATE.format(title=title).encode("ascii"))
        deploy_mvnw(target)
        print(f"OK {dirname}/java (mvnw + setup)")

    for dirname, (title, usage) in GO_SPECS.items():
        target = ROOT / dirname / "go"
        if not target.is_dir():
            print(f"SKIP missing dir: {target}")
            continue
        ps = GO_PS_TEMPLATE.format(title=title, usage=usage)
        (target / "setup.ps1").write_bytes(b"\xef\xbb\xbf" + ps.encode("utf-8"))
        (target / "setup.cmd").write_bytes(CMD_TEMPLATE.format(title=title).encode("ascii"))
        print(f"OK {dirname}/go")

    for dirname, (title, usage) in C_SPECS.items():
        target = ROOT / dirname
        if not target.is_dir():
            print(f"SKIP missing dir: {target}")
            continue
        ps = C_PS_TEMPLATE.format(title=title, usage=usage)
        (target / "setup.ps1").write_bytes(b"\xef\xbb\xbf" + ps.encode("utf-8"))
        (target / "setup.cmd").write_bytes(CMD_TEMPLATE.format(title=title).encode("ascii"))
        print(f"OK {dirname}")

    for dirname, (title, usage) in PY_LITE_SPECS.items():
        target = ROOT / dirname
        if not target.is_dir():
            print(f"SKIP missing dir: {target}")
            continue
        ps = PY_LITE_PS_TEMPLATE.format(title=title, usage=usage)
        (target / "setup.ps1").write_bytes(b"\xef\xbb\xbf" + ps.encode("utf-8"))
        (target / "setup.cmd").write_bytes(CMD_TEMPLATE.format(title=title).encode("ascii"))
        print(f"OK {dirname}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
