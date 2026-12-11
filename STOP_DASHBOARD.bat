@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0dashboard.ps1" stop %*
exit /b %errorlevel%
