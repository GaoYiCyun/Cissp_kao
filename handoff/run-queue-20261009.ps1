# 依序執行：10-fix1 → 13 鴻鵠題庫清理 → 11 Domain 1 補修 → 11 Domain 2–8。額度不足時自動等待重試。
$ErrorActionPreference = 'Continue'
$repo = (Resolve-Path "$PSScriptRoot\..").Path
Set-Location $repo
$agy = (Get-Command agy -ErrorAction SilentlyContinue).Source
if (-not $agy) { $agy = Join-Path $env:LOCALAPPDATA 'agy\bin\agy.exe' }
$log = Join-Path $repo 'handoff\logs'

function Invoke-AgyWithRetry([string]$tag, [string]$prompt, [string]$timeout = '90m') {
  while ($true) {
    Write-Host "[$(Get-Date -Format 'MM-dd HH:mm:ss')] running $tag"
    & $agy -p $prompt --model gemini-3.1-pro-high --output-format json --print-timeout $timeout 1> (Join-Path $log "$tag.json") 2> (Join-Path $log "$tag.err.log")
    $e = Get-Content (Join-Path $log "$tag.err.log") -Raw -ErrorAction SilentlyContinue
    if ($e -match 'quota|RESOURCE_EXHAUSTED') { Write-Host "[$(Get-Date -Format 'MM-dd HH:mm:ss')] quota exhausted; waiting 10 minutes"; Start-Sleep -Seconds 600; continue }
    break
  }
}

# 1. 10-fix1
Invoke-AgyWithRetry 'step10-fix1' ("Read handoff/20261008-10-zh-tw-localization.md, handoff/10-zh-tw-glossary.md and handoff/20261008-10-zh-tw-localization-fix1.md, and implement fix1 exactly. " +
  "Decide every occurrence in context; never bulk-replace a whole file. Write JSON with Python (encoding='utf-8', ensure_ascii=False, same indent). " +
  "Do not touch content/classic_honghu_questions.json, content/supplemental_practice_questions.json, scripts/update_all_stores.py or script.js. Do not commit, push, or delete files. Temporary files ONLY under handoff/work/10/. " +
  "When finished run python scripts/update_all_stores.py, python handoff/check_10_localization.py, python scripts/update_all_stores.py --check and node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs.")
& python scripts/update_all_stores.py | Out-Null
& python -X utf8 handoff/check_10_localization.py *> (Join-Path $log 'step10-fix1.check.txt')
Write-Host "check_10 exit: $LASTEXITCODE"

# 2. 13 classic bank cleanup
New-Item -ItemType Directory -Force -Path (Join-Path $repo 'handoff\work\13') | Out-Null
Invoke-AgyWithRetry 'step13' ("Read handoff/20261009-13-classic-bank-cleanup.md and handoff/10-zh-tw-glossary.md, and implement it exactly. Only modify the Chinese fields of content/classic_honghu_questions.json. " +
  "Decide every occurrence in context; never bulk-replace a whole file. Write JSON with Python (encoding='utf-8', ensure_ascii=False, same indent). Do not commit, push, or delete files. Temporary files ONLY under handoff/work/13/. " +
  "When finished run python scripts/update_all_stores.py, python handoff/check_13_classic.py and python scripts/update_all_stores.py --check.") '45m'
& python scripts/update_all_stores.py | Out-Null
& python -X utf8 handoff/check_13_classic.py *> (Join-Path $log 'step13.check.txt')
Write-Host "check_13 exit: $LASTEXITCODE"

# 3. 11 practice questions: domain 1 fix, then domains 2-8
& powershell -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'run-11-practice.ps1') -Domains 1,2,3,4,5,6,7,8
Write-Host "[$(Get-Date -Format 'MM-dd HH:mm:ss')] queue finished"
