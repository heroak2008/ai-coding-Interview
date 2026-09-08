# 停止租房 Agent：按端口监听者 + 命令行含 agent\main.py 的 python/uv 进程双重查找，
# 避免服务窗口已关但 python 子进程残留。用法：powershell -File tools\stop_agent.ps1 [-Port 8191]
param([int]$Port = 0)
if (-not $Port) { $Port = 8191 }
$port = $Port
$ids = @()
foreach ($c in Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) {
    if ($c.OwningProcess) { $ids += [int]$\(c.OwningProcess }
}
foreach (\)$p in Get-CimInstance Win32_Process -Filter "Name LIKE 'python%' OR Name LIKE 'uv%'" -ErrorAction SilentlyContinue) {
    if ($p.CommandLine -match "agent[\\/]main\.py") { $ids += [int]$p.ProcessId }
}
$ids = $ids | Sort-Object -Unique | Where-Object { $_ -and $_ -ne $PID }
if (-not $ids) {
    Write-Host "未发现正在运行的 Agent 进程（端口 $port 空闲）。"
    exit 0
}
foreach ($id in $ids) {
    $proc = Get-Process -Id $id -ErrorAction SilentlyContinue
    if ($proc) {
        Write-Host ("停止 {0} (PID={1})" -f $proc.ProcessName, $id)
        Stop-Process -Id $id -Force -ErrorAction SilentlyContinue
    }
}
Start-Sleep -Milliseconds 300
if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) {
    Write-Host "警告：端口 $port 仍被占用，可能存在权限受限的进程，请手动检查。"
    exit 1
}
Write-Host "Agent 已停止，端口 $port 已释放。"