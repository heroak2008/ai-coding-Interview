# Windows 环境初始化脚本
# 在项目根目录执行: .\setup.ps1

$ErrorActionPreference = "Stop"

Write-Host "Creating virtual environment..." -ForegroundColor Cyan
python -m venv .venv

Write-Host "Activating venv and installing dependencies..." -ForegroundColor Cyan
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

Write-Host ""
Write-Host "Setup complete!" -ForegroundColor Green
Write-Host "Run: .venv\Scripts\activate"
Write-Host "Run: uvicorn main:app --reload --port 3000"
