@echo off
rem Stop the rental agent service (port default 8191, override with AGENT_PORT).
set "P=%AGENT_PORT%"
if "%P%"=="" set "P=8191"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\stop_agent.ps1" -Port %P%
echo.
pause