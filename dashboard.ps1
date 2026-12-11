param([ValidateSet('start','stop')][string]$Action, [switch]$NoBrowser)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$runtime = Join-Path $root 'runtime'
$nginxDir = Join-Path $root 'nginx'
$nginx = Join-Path $nginxDir 'nginx.exe'
$python = Join-Path $runtime 'python\python.exe'
$stateFile = Join-Path $runtime 'services.json'
$services = @{}
$executables = @{backend=$python; simulator=$python; nginx=$nginx}
function Save-State {
    $tempFile = "$stateFile.tmp"
    [IO.File]::WriteAllText($tempFile, ($services | ConvertTo-Json))
    if ([IO.File]::Exists($stateFile)) { [IO.File]::Replace($tempFile, $stateFile, "$stateFile.bak") }
    else { [IO.File]::Move($tempFile, $stateFile) }
}
function Get-Owned($name) {
    $record = $services[$name]
    if (!$record) { return }
    $proc = Get-Process -Id $record.id -ErrorAction SilentlyContinue
    if ($proc) {
        # Opening the handle keeps this process identity stable through shutdown.
        $null = $proc.Handle
        if ($proc.Path -eq $executables[$name] -and
            $proc.StartTime.ToUniversalTime().Ticks.ToString() -eq $record.ticks) { return $proc }
    }
}
function Stop-Services {
    foreach ($name in 'nginx','simulator','backend') {
        $proc = Get-Owned $name
        if ($proc) {
            if ($name -eq 'nginx') {
                $pidFile = Join-Path $nginxDir 'logs\nginx.pid'
                if ((Get-Content -LiteralPath $pidFile -Raw).Trim() -ne "$($proc.Id)") { throw 'Nginx master PID mismatch.' }
                & $nginx -p $nginxDir -c nginx.conf -s stop
                if ($LASTEXITCODE -ne 0) { throw 'Nginx shutdown failed.' }
            } else { $proc.Kill() }
            if (!$proc.WaitForExit(10000)) { throw "$name shutdown timed out." }
        }
        $services.Remove($name)
        Save-State
    }
}
function Free-Port($first) {
    foreach ($number in $first..($first+9)) {
        $listener = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,$number)
        try { $listener.ExclusiveAddressUse = $true; $listener.Start(); return $number }
        catch [Net.Sockets.SocketException] { continue }
        finally { $listener.Stop() }
    }
    throw "No free port near $first."
}
function Launch($name, $arguments, $port) {
    $proc = Start-Process -FilePath $executables[$name] -ArgumentList $arguments -WorkingDirectory $root -WindowStyle Hidden -PassThru
    $services[$name] = @{id=$proc.Id; ticks=$proc.StartTime.ToUniversalTime().Ticks.ToString(); port=$port}
    Save-State
}
function Confirm-Ready($port) {
    $url = "http://127.0.0.1:$port"
    foreach ($attempt in 1..35) {
        foreach ($name in $executables.Keys) { if (!(Get-Owned $name)) { throw "$name exited during startup." } }
        try {
            $summary = Invoke-RestMethod "$url/api/traffic/summary" -TimeoutSec 2
            if ($summary.timestamp -and (Invoke-WebRequest -UseBasicParsing "$url/" -TimeoutSec 2).StatusCode -eq 200) { return }
        } catch {}
        Start-Sleep -Milliseconds 400
    }
    throw 'Dashboard readiness check timed out.'
}
if (!(Test-Path $runtime)) { throw 'Use the complete Windows bundle or use Docker Compose from the source checkout.' }
$lock = [IO.File]::Open((Join-Path $runtime 'launcher.lock'), 'OpenOrCreate', 'ReadWrite', 'None')
try {
    if (Test-Path $stateFile) {
        $saved = Get-Content -LiteralPath $stateFile -Raw | ConvertFrom-Json
        foreach ($entry in $saved.PSObject.Properties) { $services[$entry.Name] = $entry.Value }
    }
    if ($Action -eq 'stop') { Stop-Services; Write-Host 'Dashboard stopped.'; return }
    $active = @($executables.Keys | Where-Object { Get-Owned $_ })
    if ($active.Count -ne 3) {
        Stop-Services
        # Covers older bundles and lost state without starting a second writer.
        $unmanaged = Get-Process -Name python,nginx -ErrorAction SilentlyContinue | Where-Object { $_.Path -in @($python,$nginx) }
        if ($unmanaged) { throw 'An untracked process from this bundle is running. Close it before starting.' }
        $apiPort = Free-Port 5000
        $webPort = Free-Port 8081
        $env:CSV_FILE = Join-Path $root 'traffic_data.csv'
        if (!(Test-Path $env:CSV_FILE)) { [IO.File]::Copy((Join-Path $root 'sample_traffic_data.csv'),$env:CSV_FILE) }
        $env:PORT = "$apiPort"
        foreach ($dir in 'logs','temp') { [IO.Directory]::CreateDirectory((Join-Path $nginxDir $dir)) | Out-Null }
        $config = (Get-Content (Join-Path $nginxDir 'nginx.conf.template') -Raw).Replace('__DASHBOARD_PORT__',"$webPort").Replace('__API_PORT__',"$apiPort")
        [IO.File]::WriteAllText((Join-Path $nginxDir 'nginx.conf'),$config)
        & $nginx -t -p $nginxDir -c nginx.conf
        if ($LASTEXITCODE -ne 0) { throw 'Nginx configuration check failed.' }
        try {
            Launch backend 'app.py' $apiPort
            Launch simulator 'simulator.py' 0
            Launch nginx ('-p "{0}" -c nginx.conf' -f $nginxDir) $webPort
            Confirm-Ready $webPort
        } catch { Stop-Services; throw }
    } else {
        $webPort = $services.nginx.port
        Confirm-Ready $webPort
    }
    $url = "http://127.0.0.1:$webPort/"
    Write-Host "Dashboard ready at $url"
    if (!$NoBrowser) { Start-Process $url }
} finally { $lock.Dispose() }
