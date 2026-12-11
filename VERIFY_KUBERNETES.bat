@echo off
setlocal
cd /d "%~dp0"
set "TRAFFIC_PYTHON=python"
if exist "runtime\python\python.exe" set "TRAFFIC_PYTHON=runtime\python\python.exe"
set "TRAFFIC_STAGE=all"
if /i "%~1"=="verify" set "TRAFFIC_STAGE=verify"
powershell.exe -NoProfile -Command "& $env:TRAFFIC_PYTHON -u -B scripts/local_kubernetes.py $env:TRAFFIC_STAGE 2>&1 | ForEach-Object { $_.ToString() } | Tee-Object -FilePath 'kubernetes-last-run.txt'; exit $LASTEXITCODE"
set "result=%errorlevel%"
echo Run output saved to "%CD%\kubernetes-last-run.txt".
if not "%result%"=="0" echo Check the first error in the saved output.
pause
exit /b %result%
