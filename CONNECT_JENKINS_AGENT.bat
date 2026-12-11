@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0jenkins\connect-agent.ps1"
set "result=%errorlevel%"
if not "%result%"=="0" pause
exit /b %result%
