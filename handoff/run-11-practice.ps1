# 11 原創模擬題：逐領域交給 Antigravity；額度用完自動等待；偵測並還原驗收腳本被竄改。
# 用法（請用 -Command 呼叫，讓陣列參數正確傳入）：
#   powershell -ExecutionPolicy Bypass -Command "& .\handoff\run-11-practice.ps1 -Domains 1,2,3"
param([int[]]$Domains = @(1))
$ErrorActionPreference = 'Continue'
$repo = (Resolve-Path "$PSScriptRoot\..").Path
Set-Location $repo
$agy = (Get-Command agy -ErrorAction SilentlyContinue).Source
if (-not $agy) { $agy = Join-Path $env:LOCALAPPDATA 'agy\bin\agy.exe' }
$log = Join-Path $repo 'handoff\logs'
$guard = Join-Path $repo 'scratch\guard_checkers'
New-Item -ItemType Directory -Force -Path (Join-Path $repo 'handoff\work\11') | Out-Null

foreach ($d in $Domains) {
  if ($d -lt 1 -or $d -gt 8) { Write-Host "invalid domain $d; skipping"; continue }
  $lo = 3001 + ($d - 1) * 50; $hi = $lo + 49
  $existing = [int](& python -c "import json,os;p='content/supplemental_practice_questions.json';print(sum(1 for q in (json.load(open(p,encoding='utf-8')) if os.path.exists(p) else []) if $lo<=q['id']<=$hi))")
  if ($existing -ge 50) {
    & python -X utf8 handoff/check_11_practice.py $d *> (Join-Path $log "step11-d$d.pre.txt")
    if ($LASTEXITCODE -eq 0) { Write-Host "domain $d already passes; skipping"; continue }
  }
  $task = if ($existing -ge 50) { "Domain $d (ids $lo-$hi) already exists but fails python handoff/check_11_practice.py $d. Run that check, then FIX ONLY the reported problems in those 50 questions (rewrite Chinese stems without English keywords, fix grammar, lengthen explanations, localize terms). Do not regenerate the domain from scratch and do not touch other domains. " } else { "Write 50 ORIGINAL questions for Domain $d only (ids $lo-$hi), appending them to content/supplemental_practice_questions.json without touching other domains' questions. " }
  $prompt = "Read handoff/20261008-11-practice-questions.md (note the Chinese/grammar/explanation rules in section 5), handoff/10-zh-tw-glossary.md and handoff/02-verified-urls.txt. " +
            $task + "Never copy or paraphrase questions from any book or from questions.json/questions-classic.json. The build script and script.js are already done; do not modify them. " +
            "NEVER modify any handoff/check_*.py acceptance script; if a check seems wrong, write that into the result file instead. " +
            "Write files with Python (encoding='utf-8', ensure_ascii=False). Do not commit, push, or delete files. Temporary files ONLY under handoff/work/11/. " +
            "When finished run python scripts/update_all_stores.py, python handoff/check_11_practice.py $d, python scripts/update_all_stores.py --check, node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs, fix any problems in the questions, and append the result section."
  while ($true) {
    Write-Host "[$(Get-Date -Format 'MM-dd HH:mm:ss')] running domain $d ($existing existing)"
    & $agy -p $prompt --model gemini-3.1-pro-high --output-format json --print-timeout 90m 1> (Join-Path $log "step11-d$d.json") 2> (Join-Path $log "step11-d$d.err.log")
    $e = Get-Content (Join-Path $log "step11-d$d.err.log") -Raw -ErrorAction SilentlyContinue
    if ($e -match 'quota|RESOURCE_EXHAUSTED') { Write-Host "[$(Get-Date -Format 'MM-dd HH:mm:ss')] quota exhausted; waiting 10 minutes"; Start-Sleep -Seconds 600; continue }
    break
  }
  # tamper guard: restore any modified acceptance script
  foreach ($g in Get-ChildItem $guard -Filter 'check_*.py') {
    $live = Join-Path $repo "handoff\$($g.Name)"
    if ((Get-FileHash $live).Hash -ne (Get-FileHash $g.FullName).Hash) {
      Write-Host "TAMPER: $($g.Name) was modified during domain $d; restoring"
      Copy-Item $g.FullName $live -Force
      "TAMPER $($g.Name)" | Add-Content (Join-Path $log "step11-d$d.tamper.txt")
    }
  }
  & python scripts/update_all_stores.py | Out-Null
  & python -X utf8 handoff/check_11_practice.py $d *> (Join-Path $log "step11-d$d.check.txt")
  Write-Host "domain $d check exit: $LASTEXITCODE"
}
Write-Host "[$(Get-Date -Format 'MM-dd HH:mm:ss')] 11 runner finished"
