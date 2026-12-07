# 19 雙模型逐題審核：同一批分別交給 Codex（GPT）和 agy（Gemini），各自並行，驗證失敗自動重試。
# 用法：powershell -ExecutionPolicy Bypass -File handoff\run-19-review.ps1 -Reviewer gpt|gemini [-Parallel 3] [-Batches 1,2]
param([Parameter(Mandatory)][ValidateSet('gpt','gemini')][string]$Reviewer, [int]$Parallel = 3, [int[]]$Batches = @(),
      [string]$GptModel = 'gpt-6.2-astra', [string]$GeminiModel = 'gemini-4-neon-high')
$ErrorActionPreference = 'Continue'
$repo = (Resolve-Path "$PSScriptRoot\..").Path
Set-Location $repo
$log = Join-Path $repo "handoff\logs\19-$Reviewer"
New-Item -ItemType Directory -Force -Path $log, (Join-Path $repo "handoff\19-review\findings\$Reviewer") | Out-Null
$codex = Join-Path (Get-AppxPackage OpenAI.Codex).InstallLocation 'app\resources\codex.exe'
$agy = (Get-Command agy -ErrorAction SilentlyContinue).Source
if (-not $agy) { $agy = Join-Path $env:LOCALAPPDATA 'agy\bin\agy.exe' }

$all = Get-ChildItem handoff\19-review\batches\batch-*.json | ForEach-Object { $_.BaseName.Substring(6) }
if ($Batches.Count) { $all = $all | Where-Object { $Batches -contains [int]$_ } }

$worker = {
  param($repo, $codex, $agy, $log, $nnn, $reviewer, $gptModel, $geminiModel)
  Set-Location $repo
  $check = { & python -I -X utf8 handoff/check_19_findings.py $reviewer $nnn 2>&1 | Out-String }
  if (Test-Path "handoff\19-review\findings\$reviewer\batch-$nnn.findings.json") {
    $out = & $check; if ($LASTEXITCODE -eq 0) { return "batch-$nnn 已通過，略過" }
  }
  $base = "Read handoff/20261206-19-dual-review.md and handoff/10-zh-tw-glossary.md completely, then review handoff/19-review/batches/batch-$nnn.json exactly as the spec says. REVIEWER=$reviewer NNN=$nnn. " +
          "Read every question's English and Chinese yourself, word by word, and open every image file listed in an item's image field. Do not generate verdicts with keyword scripts. " +
          "Write ONLY handoff/19-review/findings/$reviewer/batch-$nnn.findings.json (UTF-8, ensure_ascii=False, reviewer=`"$reviewer`"). Do not modify any other file, do not delete files, do not commit or push. " +
          "Then run: python -I -X utf8 handoff/check_19_findings.py $reviewer $nnn and fix the findings file until it exits 0."
  $prompt = $base
  for ($attempt = 1; $attempt -le 3; $attempt++) {
    $tag = "batch-$nnn.try$attempt"
    if ($reviewer -eq 'gpt') {
      & $codex exec -m $gptModel -c model_reasoning_effort=high -s workspace-write -C $repo $prompt 1> (Join-Path $log "$tag.log") 2> (Join-Path $log "$tag.err.log")
    } else {
      & $agy -p $prompt --model $geminiModel --effort high --output-format json --print-timeout 40m 1> (Join-Path $log "$tag.json") 2> (Join-Path $log "$tag.err.log")
    }
    $out = & $check
    if ($LASTEXITCODE -eq 0) { return "batch-$nnn 通過（第 $attempt 次）" }
    $e = (Get-Content (Join-Path $log "$tag.err.log") -Tail 15 -ErrorAction SilentlyContinue) -join "`n"
    if ($e -match 'RESOURCE_EXHAUSTED|rate limit|usage limit|quota exceeded|status 429') { Start-Sleep -Seconds 600; $attempt--; continue }
    $prompt = $base + " The previous attempt failed validation with these errors; fix them:`n" + ($out.Substring(0, [Math]::Min(3000, $out.Length)))
  }
  return "batch-$nnn 三次仍未通過，請 Claude 檢查"
}

$jobs = @()
foreach ($nnn in $all) {
  while (@($jobs | Where-Object State -eq 'Running').Count -ge $Parallel) { Start-Sleep -Seconds 15 }
  Write-Host "[$(Get-Date -Format 'MM-dd HH:mm:ss')] start $Reviewer batch-$nnn"
  $jobs += Start-Job -ScriptBlock $worker -ArgumentList $repo, $codex, $agy, $log, $nnn, $Reviewer, $GptModel, $GeminiModel
}
$jobs | Wait-Job | Out-Null
$jobs | Receive-Job | Tee-Object -FilePath (Join-Path $log 'summary.txt')
& python -I -X utf8 handoff/check_19_findings.py $Reviewer --all *> (Join-Path $log 'check-all.txt')
Write-Host "[$(Get-Date -Format 'MM-dd HH:mm:ss')] $Reviewer 全部結束，check exit=$LASTEXITCODE；彙總見 $log\check-all.txt"
