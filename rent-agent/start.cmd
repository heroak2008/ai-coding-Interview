@echo off
rem Start the rental agent service (default 0.0.0.0:8191, override with AGENT_PORT).
rem Requirement: Python 3.9+ standard library only, no pip install needed.
cd /d "%~dp0"
set "PYTHONIOENCODING=utf-8"
where uv >nul 2>nul
if %errorlevel%==0 (
  uv run python agent\main.py
  goto :end
)
where python >nul 2>nul
if %errorlevel%==0 (
  python agent\main.py
  goto :end
)
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 agent\main.py
  goto :end
)
echo Python 3.9+ not found. Please install Python or uv first.
pause
exit /b 1
:end
echo.
echo Service exited (check the error above if any). Press any key to close.
pause >nul