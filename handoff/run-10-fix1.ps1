# 等 11 Domain 1 跑完後，執行 10-fix1（額度不足時自動等待重試），最後跑驗收。
$ErrorActionPreference = 'Continue'
$repo = (Resolve-Path "$PSScriptRoot\..").Path
Set-Location $repo
$agy = (Get-Command agy -ErrorAction SilentlyContinue).Source
if (-not $agy) { $agy = Join-Path $env:LOCALAPPDATA 'agy\bin\agy.exe' }
$log = Join-Path $repo 'handoff\logs'
$start = Get-Date
$marker = Join-Path $log 'step11-d1.check.txt'
while (-not ((Test-Path $marker) -and ((Get-Item $marker).LastWriteTime -gt $start))) {
  Write-Host "[$(Get-Date -Format HH:mm:ss)] waiting for 11 domain 1"; Start-Sleep -Seconds 300
}
while ($true) {
  $prompt = "Read handoff/20261008-10-zh-tw-localization.md, handoff/10-zh-tw-glossary.md and handoff/20261008-10-zh-tw-localization-fix1.md, and implement fix1 exactly. " +
            "Decide every occurrence in context; never bulk-replace a whole file. Write JSON with Python (encoding='utf-8', ensure_ascii=False, same indent). " +
            "Do not touch content/supplemental_practice_questions.json, scripts/update_all_stores.py or script.js. Do not commit, push, or delete files. Temporary files ONLY under handoff/work/10/. " +
            "When finished run python scripts/update_all_stores.py, python handoff/check_10_localization.py, python scripts/update_all_stores.py --check and node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs."
  & $agy -p $prompt --model gemini-3.1-pro-high --output-format json --print-timeout 90m 1> (Join-Path $log 'step10-fix1.json') 2> (Join-Path $log 'step10-fix1.err.log')
  $e = Get-Content (Join-Path $log 'step10-fix1.err.log') -Raw -ErrorAction SilentlyContinue
  if ($e -match 'quota|RESOURCE_EXHAUSTED') { Write-Host "[$(Get-Date -Format HH:mm:ss)] quota exhausted; waiting"; Start-Sleep -Seconds 600; continue }
  break
}
& python scripts/update_all_stores.py | Out-Null
& python -X utf8 handoff/check_10_localization.py *> (Join-Path $log 'step10-fix1.check.txt')
"check_10 exit: $LASTEXITCODE"
