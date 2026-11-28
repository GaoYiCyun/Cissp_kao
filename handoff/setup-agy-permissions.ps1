# 讓 agy（Antigravity CLI）在無人值守模式下，只能改 CisspWeb 專案裡需要的檔案。
# 用法：powershell -ExecutionPolicy Bypass -File handoff\setup-agy-permissions.ps1
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path "$PSScriptRoot\..").Path
$r = $repo -replace '\\', '/'
$dir = Join-Path $env:USERPROFILE '.gemini\antigravity-cli'
$file = Join-Path $dir 'settings.json'
New-Item -ItemType Directory -Force -Path $dir | Out-Null

$settings = [pscustomobject]@{}
if (Test-Path $file) {
    Copy-Item $file "$file.bak-$(Get-Date -Format yyyyMMddHHmmss)"
    $raw = Get-Content $file -Raw -Encoding UTF8
    if ($raw.Trim()) { $settings = $raw | ConvertFrom-Json }
}

$writable = @('content', 'scripts', 'figures', 'dist_static', 'handoff', 'data', 'index.html', 'quiz-core.js', 'tests', 'script.js', 'styles.css', 'questions.json', 'bank-manifest.json', 'questions-classic.json', 'bank-manifest-classic.json', 'README.md', '.github')
$allow = @("read_file($r)")
foreach ($p in $writable) { $allow += "write_file($r/$p)"; $allow += "write_file($p)" }
# 讀檔、列目錄、執行 python/node 等指令一律允許；危險指令由 deny 擋下（deny 優先於 allow）
$allow += @('command(*)')
$deny = @("write_file($r/.git)", 'write_file(.git/)',
          'command(git commit)', 'command(git push)', 'command(git reset)', 'command(git checkout)', 'command(git clean)',
          'command(git rebase)', 'command(git restore)', 'command(git rm)',
          'command(rm)', 'command(del)', 'command(erase)', 'command(rd)', 'command(rmdir)', 'command(Remove-Item)', 'command(ri)',
          'command(Clear-Content)', 'command(format)', 'command(shutdown)', 'command(Stop-Computer)', 'command(Restart-Computer)',
          'command(sudo)', 'command(runas)', 'command(Set-ExecutionPolicy)', 'command(reg)', 'command(schtasks)')
$perm = [pscustomobject]@{ allow = $allow; deny = $deny; ask = @() }
if ($settings.PSObject.Properties['permissions']) { $settings.permissions = $perm }
else { $settings | Add-Member -NotePropertyName permissions -NotePropertyValue $perm }

$json = $settings | ConvertTo-Json -Depth 10
[System.IO.File]::WriteAllText($file, $json, (New-Object System.Text.UTF8Encoding $false))
Write-Host "已更新 $file" -ForegroundColor Green
Write-Host "允許修改：$($writable -join ', ')；允許執行一般指令；禁止：git commit/push/reset/checkout、刪除檔案、寫入 .git"
