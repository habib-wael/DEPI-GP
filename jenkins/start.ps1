$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
$compose = @('--context','desktop-linux','compose','-f','jenkins/compose.yml')
& docker --context desktop-linux version --format '{{.Server.Version}}'
if ($LASTEXITCODE -ne 0) { throw 'Open Docker Desktop and wait for the Linux engine to start.' }
& docker @compose up --build -d
if ($LASTEXITCODE -ne 0) { throw 'Jenkins startup failed. See the Docker output above.' }

$deadline = (Get-Date).AddMinutes(4)
$url = 'http://127.0.0.1:8090'
do {
    try {
        $page = Invoke-WebRequest -UseBasicParsing -Uri "$url/login" -TimeoutSec 3
        if ($page.Headers['X-Jenkins'] -and $page.StatusCode -eq 200) { break }
    } catch {}
    Start-Sleep -Seconds 2
} while ((Get-Date) -lt $deadline)
if (!$page -or !$page.Headers['X-Jenkins']) { throw 'Jenkins did not reach its login page. Inspect traffic-ci in Docker Desktop.' }

$expected = git rev-parse refs/heads/main
if ($LASTEXITCODE -ne 0) { throw 'The local main branch is missing.' }
$advertised = git ls-remote --exit-code git://127.0.0.1:9418/traffic.git refs/heads/main
if ($LASTEXITCODE -ne 0 -or ($advertised -split '\s+')[0] -ne $expected) { throw 'The Git endpoint did not advertise the local main revision.' }
Write-Host "Jenkins ready at $url. Verified main revision $expected."
Start-Process $url
& docker @compose exec -T controller test -s /var/jenkins_home/secrets/initialAdminPassword
if ($LASTEXITCODE -eq 0) {
    Write-Host 'For the Unlock Jenkins page, paste the setup password locally with Ctrl+V.'
    if ((Read-Host 'Copy the one-time setup password to your clipboard? [y/N]') -match '^(y|yes)$') {
        $password = & docker @compose exec -T controller cat /var/jenkins_home/secrets/initialAdminPassword
        if ($LASTEXITCODE -ne 0) { throw 'Could not read the initial unlock password.' }
        Set-Clipboard -Value ($password.Trim())
        Remove-Variable password
        Write-Host 'Copied. Paste it on the local Jenkins page.'
    }
}
