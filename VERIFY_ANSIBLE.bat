@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "report=%CD%\ansible-last-run.txt"
> "%report%" echo Ansible syntax check started %DATE% %TIME%
echo Installing Ansible in a temporary Ubuntu container and checking the playbook...
docker run --rm -v "%CD%\ansible:/work:ro" -w /work ubuntu:24.04 sh -ec "apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends ansible-core && ansible-playbook -i inventory.ini.example playbook.yml --syntax-check"
set "result=%errorlevel%"
if "%result%"=="0" (
  echo PASS: Ansible playbook syntax.
  >> "%report%" echo PASS: Ansible playbook syntax. %DATE% %TIME%
) else (
  echo FAILED: Review the first Docker, apt or Ansible error above.
  >> "%report%" echo FAILED: Docker or Ansible exited with code %result%. %DATE% %TIME%
)
popd
if /I not "%~1"=="--batch" pause
exit /b %result%
