@echo off
rem json-diff (Node.js) environment setup launcher (bypasses PowerShell execution policy)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1"
pause
