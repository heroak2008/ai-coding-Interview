@echo off
setlocal
rem url-shortener-api (Node.js) environment setup launcher
pushd "%~dp0"
if errorlevel 1 exit /b 1
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1"
set "_setup_exit=%errorlevel%"
popd
if /i not "%~1"=="--no-pause" pause
exit /b %_setup_exit%
