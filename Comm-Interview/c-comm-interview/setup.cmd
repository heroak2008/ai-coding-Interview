@echo off
rem c-comm-interview (C) environment setup launcher (bypasses PowerShell execution policy)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1"
pause
