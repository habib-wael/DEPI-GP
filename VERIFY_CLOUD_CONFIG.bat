@echo off
setlocal
pushd "%~dp0" || exit /b 1
python scripts\verify_cloud_config.py
set "result=%errorlevel%"
popd
if /I not "%~1"=="--batch" pause
exit /b %result%
