$ErrorActionPreference = 'Stop'
$work = 'D:\traffic-jenkins-agent'
$url = 'http://127.0.0.1:8090'
function Find-Java {
    $ErrorActionPreference = 'Continue'
    $candidates = @((Get-Command java.exe -ErrorAction SilentlyContinue).Source)
    if ($env:JAVA_HOME) { $candidates += (Join-Path $env:JAVA_HOME 'bin\java.exe') }
    $candidates += @(Get-ChildItem "$env:ProgramFiles\Eclipse Adoptium\*\bin\java.exe" -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName)
    foreach ($exe in ($candidates | Where-Object { $_ } | Select-Object -Unique)) {
        if (!(Test-Path -LiteralPath $exe -PathType Leaf)) { continue }
        $release = Join-Path (Split-Path (Split-Path $exe)) 'release'
        if ((Test-Path -LiteralPath $release) -and (Select-String -LiteralPath $release -Pattern '^JAVA_VERSION="(21|25)(\.|")' -Quiet)) { return $exe }
        $version = & $exe --version 2>$null
        if ($LASTEXITCODE -eq 0 -and ($version -join ' ') -match '^(openjdk|java) (21|25)(\.|\s|$)') { return $exe }
    }
}
$java = Find-Java
if (!$java) {
    if ((Read-Host 'Install Java 21 for the Windows agent using winget? [y/N]') -notmatch '^(y|yes)$') { throw 'Java 21 or 25 is required.' }
    & winget.exe install --id EclipseAdoptium.Temurin.21.JDK --exact --source winget
    if ($LASTEXITCODE -ne 0) { throw "Java installation did not complete (winget exit $LASTEXITCODE)." }
    $env:Path += ';' + [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')
    $java = Find-Java
    if (!$java) { throw 'Reopen the launcher after the Java installer finishes.' }
}
[IO.Directory]::CreateDirectory($work) | Out-Null
Set-Location -LiteralPath $work
$jar = Join-Path $work 'agent.jar'
$ProgressPreference = 'SilentlyContinue'
Write-Host 'Downloading the Windows agent from local Jenkins...'
Invoke-WebRequest -UseBasicParsing "$url/jnlpJars/agent.jar" -OutFile $jar -TimeoutSec 60
function Read-AgentSecret {
    Write-Host 'Open the traffic-windows page in Jenkins and copy the launch command.'
    while ($true) {
        $entry = Read-Host 'Press ENTER to read the copied command, or paste just the secret (hidden)' -AsSecureString
        if ($entry.Length -gt 0) { return $entry }
        $entry.Dispose()
        try {
            $copied = ([string](Get-Clipboard -Raw -ErrorAction Stop)).Trim()
            if ($copied -match '^[0-9a-fA-F]{64}$') {
                return (ConvertTo-SecureString $copied -AsPlainText -Force)
            }
            if ($copied -match '(?:^|\s)-secret\s+"?([0-9a-fA-F]{64})"?(?=\s|$)') {
                return (ConvertTo-SecureString $Matches[1] -AsPlainText -Force)
            }
        } catch {
            Write-Host 'Could not read the clipboard.'
        }
        Write-Host 'Copy the launch command from Jenkins and press ENTER again.'
    }
}
$secret = Read-AgentSecret
$private = Join-Path ([IO.Path]::GetTempPath()) ('traffic-agent-' + [Guid]::NewGuid().ToString('N'))
$key = Join-Path $private 'key'
try {
    [IO.Directory]::CreateDirectory($private) | Out-Null
    $acl = Get-Acl -LiteralPath $private
    $acl.SetAccessRuleProtection($true,$false)
    $rule = [Security.AccessControl.FileSystemAccessRule]::new([Security.Principal.WindowsIdentity]::GetCurrent().User,'FullControl','ContainerInherit,ObjectInherit','None','Allow')
    $acl.SetAccessRule($rule)
    Set-Acl -LiteralPath $private -AclObject $acl
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
    try {
        $value = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr).Trim()
        if ($value -notmatch '^[0-9a-fA-F]{64}$') { throw 'Copy just the 64-character secret from the node page and rerun.' }
        [IO.File]::WriteAllText($key,$value)
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
        Remove-Variable value -ErrorAction SilentlyContinue
    }
    Write-Host 'Connecting traffic-windows. Keep this window open during builds.'
    & $java -jar $jar -url "$url/" -secret "@$key" -name traffic-windows -webSocket -workDir $work
    if ($LASTEXITCODE -ne 0) { throw "Agent exited with code $LASTEXITCODE." }
} finally {
    $secret.Dispose()
    if ([IO.File]::Exists($key)) { [IO.File]::Delete($key) }
    if ([IO.Directory]::Exists($private)) { [IO.Directory]::Delete($private) }
}
