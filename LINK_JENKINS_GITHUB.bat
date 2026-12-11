@echo off
setlocal
cd /d "%~dp0"
if exist "runtime\python\python.exe" (
    "runtime\python\python.exe" -B jenkins\link_github.py
) else (
    python -B jenkins\link_github.py
)
set "result=%errorlevel%"
pause
exit /b %result%
