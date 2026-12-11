@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0dashboard.ps1" start %*
exit /b %errorlevel%
