$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$waitressScript = Join-Path $PSScriptRoot "run_waitress.ps1"
$caddyScript = Join-Path $PSScriptRoot "run_caddy.ps1"

if (-not (Test-Path $waitressScript)) {
    throw "Missing $waitressScript"
}

if (-not (Test-Path $caddyScript)) {
    throw "Missing $caddyScript"
}

Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", $waitressScript -WorkingDirectory $projectRoot
Start-Sleep -Seconds 2
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", $caddyScript -WorkingDirectory $projectRoot
