# 等 10-fix1 完成後執行 12（可複製題目），額度不足時自動等待。
$ErrorActionPreference = 'Continue'
$repo = (Resolve-Path "$PSScriptRoot\..").Path
Set-Location $repo
$agy = (Get-Command agy -ErrorAction SilentlyContinue).Source
if (-not $agy) { $agy = Join-Path $env:LOCALAPPDATA 'agy\bin\agy.exe' }
$log = Join-Path $repo 'handoff\logs'
$start = Get-Date
$m = Join-Path $log 'step10-fix1.check.txt'
while (-not ((Test-Path $m) -and ((Get-Item $m).LastWriteTime -gt $start))) { Write-Host "[$(Get-Date -Format HH:mm:ss)] waiting for 10-fix1"; Start-Sleep -Seconds 120 }
while ($true) {
  $prompt = "Read handoff/20261008-12-copyable-questions.md and implement it exactly. Only modify script.js, styles.css (and index.html if needed), then run python scripts/update_all_stores.py. " +
            "Write files with Python (encoding='utf-8'). Do not commit, push, or delete files. Temporary files ONLY under handoff/work/12/. " +
            "When finished run node --check script.js, node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs, python handoff/check_08_assets.py, python scripts/update_all_stores.py --check, and write the result file."
  & $agy -p $prompt --model gemini-3.1-pro-high --output-format json --print-timeout 45m 1> (Join-Path $log 'step12.json') 2> (Join-Path $log 'step12.err.log')
  $e = Get-Content (Join-Path $log 'step12.err.log') -Raw -ErrorAction SilentlyContinue
  if ($e -match 'quota|RESOURCE_EXHAUSTED') { Start-Sleep -Seconds 600; continue }
  break
}
"step 12 done"
