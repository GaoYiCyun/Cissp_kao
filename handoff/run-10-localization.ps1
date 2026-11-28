# 等 Antigravity（Gemini）額度重置後，分批執行 10 中文在地化，最後跑驗收。
$ErrorActionPreference = 'Continue'
$repo = (Resolve-Path "$PSScriptRoot\..").Path
Set-Location $repo
$agy = (Get-Command agy -ErrorAction SilentlyContinue).Source
if (-not $agy) { $agy = Join-Path $env:LOCALAPPDATA 'agy\bin\agy.exe' }
$log = Join-Path $repo 'handoff\logs'
New-Item -ItemType Directory -Force -Path (Join-Path $repo 'handoff\work\10') | Out-Null

$batches = @(
  @{ tag = '10a'; scope = 'official question ids 1-325 in content/official_practice_tests_3rd_translated.json (and their zh_fixes in content/official_bank_overrides.json)' },
  @{ tag = '10b'; scope = 'official question ids 326-650 in content/official_practice_tests_3rd_translated.json (and their zh_fixes)' },
  @{ tag = '10c'; scope = 'official question ids 651-975 in content/official_practice_tests_3rd_translated.json (and their zh_fixes)' },
  @{ tag = '10d'; scope = 'official question ids 976-1300 in content/official_practice_tests_3rd_translated.json (and their zh_fixes)' },
  @{ tag = '10e'; scope = 'everything else: scenarios[].zh in content/official_bank_overrides.json, all *_zh fields in content/official_bank_rewrites.json, the Chinese fields of content/supplemental_2024_questions.json, note_zh/issue_zh in content/currency_audit.json, and q in content/official_bank_figure_text_fixes.json; then run python scripts/update_all_stores.py' }
)

foreach ($b in $batches) {
  while ($true) {
    $prompt = "Read handoff/20261008-10-zh-tw-localization.md and handoff/10-zh-tw-glossary.md completely, then localize the Chinese text for THIS BATCH ONLY: $($b.scope). " +
              "Read every item and decide each change in context; do not do blind find-and-replace. Never change English fields, answers, ids or option order. " +
              "Write JSON with Python (encoding='utf-8', ensure_ascii=False, same indent). Append each change to handoff/work/10/changes.jsonl. " +
              "Do not commit, push, or delete files. Temporary files ONLY under handoff/work/10/."
    $out = Join-Path $log "step$($b.tag).json"; $err = Join-Path $log "step$($b.tag).err.log"
    Write-Host "[$(Get-Date -Format HH:mm:ss)] running batch $($b.tag)"
    & $agy -p $prompt --model gemini-3.1-pro-high --output-format json --print-timeout 90m 1> $out 2> $err
    $errText = if (Test-Path $err) { Get-Content $err -Raw } else { '' }
    if ($errText -match 'quota|RESOURCE_EXHAUSTED') {
      Write-Host "[$(Get-Date -Format HH:mm:ss)] quota not reset yet; waiting 10 minutes"
      Start-Sleep -Seconds 600
      continue
    }
    break
  }
}

Write-Host "[$(Get-Date -Format HH:mm:ss)] all batches done; rebuilding and checking"
& python scripts/update_all_stores.py
& python handoff/check_10_localization.py *> (Join-Path $log 'step10.check.txt')
"check_10 exit: $LASTEXITCODE"
& python scripts/update_all_stores.py --check
& node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs 2>&1 | Select-String '^ℹ (pass|fail)'
