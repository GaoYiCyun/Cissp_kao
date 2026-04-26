$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$cloudflaredExe = Join-Path $projectRoot "tools\cloudflared\cloudflared.exe"
$envPath = Join-Path $projectRoot ".env"

if (-not (Test-Path $cloudflaredExe)) {
    throw "cloudflared executable not found at $cloudflaredExe"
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

if (-not $env:CLOUDFLARED_TUNNEL_TOKEN) {
    throw "CLOUDFLARED_TUNNEL_TOKEN is empty in .env"
}

Set-Location $projectRoot
$tokenFile = Join-Path $env:TEMP "cloudflared-token.txt"
$tunnelHelp = & $cloudflaredExe tunnel --help 2>&1 | Out-String
$tunnelRunHelp = & $cloudflaredExe tunnel run --help 2>&1 | Out-String
$tunnelArgs = @("tunnel")
$runArgs = @("run")

if ($env:CLOUDFLARED_PROTOCOL) {
    if ($tunnelHelp -match '(?m)^\s+--protocol(?:\s|$)' -or $tunnelRunHelp -match '(?m)^\s+--protocol(?:\s|$)') {
        $tunnelArgs += @("--protocol", $env:CLOUDFLARED_PROTOCOL.Trim())
    }
    else {
        Write-Warning "CLOUDFLARED_PROTOCOL is set, but this cloudflared build does not expose a --protocol flag. Ignoring the override."
    }
}

if ($env:CLOUDFLARED_EDGE_IP_VERSION) {
    $tunnelArgs += @("--edge-ip-version", $env:CLOUDFLARED_EDGE_IP_VERSION.Trim())
}

if ($env:CLOUDFLARED_DNS_RESOLVER_ADDRS) {
    $resolverAddrs = $env:CLOUDFLARED_DNS_RESOLVER_ADDRS -split '[,;\s]+' | Where-Object { $_ }
    foreach ($resolverAddr in $resolverAddrs) {
        $runArgs += @("--dns-resolver-addrs", $resolverAddr.Trim())
    }
}

$runArgs += @("--token-file", $tokenFile)

try {
    Set-Content -LiteralPath $tokenFile -Value $env:CLOUDFLARED_TUNNEL_TOKEN -NoNewline
    & $cloudflaredExe @tunnelArgs @runArgs
}
finally {
    Remove-Item -LiteralPath $tokenFile -Force -ErrorAction SilentlyContinue
}
