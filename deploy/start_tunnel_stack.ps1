$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$waitressScript = Join-Path $PSScriptRoot "run_waitress.ps1"
$tunnelScript = Join-Path $PSScriptRoot "run_cloudflared_tunnel.ps1"

if (-not (Test-Path $waitressScript)) {
    throw "Missing $waitressScript"
}

if (-not (Test-Path $tunnelScript)) {
    throw "Missing $tunnelScript"
}

Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", $waitressScript -WorkingDirectory $projectRoot
Start-Sleep -Seconds 2
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", $tunnelScript -WorkingDirectory $projectRoot
