# 11-fix1（Domain 6 重寫、D1/D2/D7 去灌水）→ 產生盲測題目檔 → 15 盲測作答（Claude Sonnet via agy）
$ErrorActionPreference = 'Continue'
$repo = (Resolve-Path "$PSScriptRoot\..").Path
Set-Location $repo
$agy = (Get-Command agy -ErrorAction SilentlyContinue).Source
if (-not $agy) { $agy = Join-Path $env:LOCALAPPDATA 'agy\bin\agy.exe' }
$log = Join-Path $repo 'handoff\logs'
function Invoke-AgyWithRetry([string]$tag, [string]$model, [string]$prompt) {
  while ($true) {
    Write-Host "[$(Get-Date -Format 'MM-dd HH:mm:ss')] running $tag ($model)"
    & $agy -p $prompt --model $model --output-format json --print-timeout 90m 1> (Join-Path $log "$tag.json") 2> (Join-Path $log "$tag.err.log")
    $e = Get-Content (Join-Path $log "$tag.err.log") -Raw -ErrorAction SilentlyContinue
    if ($e -match 'quota|RESOURCE_EXHAUSTED') { Write-Host "quota exhausted; waiting 10 minutes"; Start-Sleep -Seconds 600; continue }
    break
  }
  foreach ($g in Get-ChildItem (Join-Path $repo 'scratch\guard_checkers') -Filter 'check_*.py') {
    $live = Join-Path $repo "handoff\$($g.Name)"
    if ((Get-FileHash $live).Hash -ne (Get-FileHash $g.FullName).Hash) { Write-Host "TAMPER $($g.Name) in $tag; restoring"; Copy-Item $g.FullName $live -Force; "TAMPER $($g.Name)" | Add-Content (Join-Path $log "$tag.tamper.txt") }
  }
}

Invoke-AgyWithRetry 'step11-fix1' 'gemini-3.1-pro-high' ("Read handoff/20261008-11-practice-questions.md, handoff/10-zh-tw-glossary.md, handoff/02-verified-urls.txt and handoff/20261009-11-practice-fix1.md, and implement the fix exactly. " +
  "Do NOT use sub-agents. NEVER modify any handoff/check_*.py. Only modify content/supplemental_practice_questions.json (domains 1, 2, 6, 7 as described). Write files with Python (encoding='utf-8', ensure_ascii=False). " +
  "Do not commit, push, or delete files. Temporary files ONLY under handoff/work/11/. When finished run python scripts/update_all_stores.py, python handoff/check_11_practice.py 1, 2, 6 and 7, python scripts/update_all_stores.py --check, and fix any reported problems.")
& python scripts/update_all_stores.py | Out-Null
foreach ($d in 1..8) { & python -X utf8 handoff/check_11_practice.py $d *> (Join-Path $log "step11-fix1-d$d.check.txt"); Write-Host "D$d check exit: $LASTEXITCODE" }

# build the blind question file (no answers / explanations)
& python -c "import json;q=json.load(open('content/supplemental_practice_questions.json',encoding='utf-8'));json.dump([{k:x[k] for k in ['id','q_en','a_en','b_en','c_en','d_en']} for x in q],open('handoff/15-blind-questions.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)"
New-Item -ItemType Directory -Force -Path (Join-Path $repo 'handoff\work\15') | Out-Null
Invoke-AgyWithRetry 'step15' 'claude-sonnet-5-5-high' ("Read handoff/20261009-15-blind-answer-check.md and do exactly what it says. Read ONLY handoff/15-blind-questions.json; do not open content/ or questions*.json. " +
  "Answer all 400 questions and write handoff/work/15/blind_answers.json. Do not modify any other file. Do not commit, push, or delete files.")
Write-Host "[$(Get-Date -Format 'MM-dd HH:mm:ss')] done"
