$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$caddyExe = Join-Path $projectRoot "tools\caddy\caddy.exe"
$configPath = Join-Path $PSScriptRoot "Caddyfile.example"
$envPath = Join-Path $projectRoot ".env"

if (-not (Test-Path $caddyExe)) {
    throw "Caddy executable not found at $caddyExe"
}

if (Test-Path $envPath) {
    Get-Content $envPath | ForEach-Object {
        if ($_ -match '^\s*#' -or $_ -notmatch '=') {
            return
        }
        $name, $value = $_ -split '=', 2
        [Environment]::SetEnvironmentVariable($name.Trim(), $value.Trim())
    }
}

if (-not $env:SITE_ADDRESS) {
    $env:SITE_ADDRESS = "localhost"
}

if (-not $env:ACME_EMAIL) {
    $env:ACME_EMAIL = "local@example.invalid"
}

Set-Location $projectRoot
& $caddyExe run --config $configPath --adapter caddyfile
