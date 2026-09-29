# Windows 环境初始化脚本
# 在项目根目录执行: .\setup.ps1

$ErrorActionPreference = "Stop"

Write-Host "Setting up git-analyzer (Python)..." -ForegroundColor Cyan
if (Test-Path .venv) {
    Write-Host "Virtual environment already exists."
} else {
    python -m venv .venv
    Write-Host "Created virtual environment."
}
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt -q
Write-Host "Setup complete. Run: .\.venv\Scripts\Activate.ps1" -ForegroundColor Green
Write-Host "Usage: cd <any-git-repo> && python <path-to>/main.py summary" -ForegroundColor Yellow
