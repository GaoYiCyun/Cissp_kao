# 18 翻譯審核：把每個批次交給 agy（Gemini）審，並行執行，失敗自動重試。
# 用法：powershell -ExecutionPolicy Bypass -File handoff\run-18-review.ps1 [-Parallel 3] [-Batches 1,2,3] [-Model gemini-3.8-flash-high]
param([int]$Parallel = 3, [int[]]$Batches = @(), [string]$Model = 'gemini-3.8-flash-high')
$ErrorActionPreference = 'Continue'
$repo = (Resolve-Path "$PSScriptRoot\..").Path
Set-Location $repo
$agy = (Get-Command agy -ErrorAction SilentlyContinue).Source
if (-not $agy) { $agy = Join-Path $env:LOCALAPPDATA 'agy\bin\agy.exe' }
$log = Join-Path $repo 'handoff\logs\18'
New-Item -ItemType Directory -Force -Path $log, (Join-Path $repo 'handoff\18-review\findings') | Out-Null

$all = Get-ChildItem handoff\18-review\batches\batch-*.json | ForEach-Object { $_.BaseName.Substring(6) }
if ($Batches.Count) { $all = $all | Where-Object { $Batches -contains [int]$_ } }

$worker = {
  param($repo, $agy, $log, $nnn, $model)
  Set-Location $repo
  $check = { & python -I -X utf8 handoff/check_18_findings.py $nnn 2>&1 | Out-String }
  if (Test-Path "handoff\18-review\findings\batch-$nnn.findings.json") {
    $out = & $check; if ($LASTEXITCODE -eq 0) { return "batch-$nnn 已通過，略過" }
  }
  $base = "Read handoff/20261014-18-translation-review.md and handoff/10-zh-tw-glossary.md, then review handoff/18-review/batches/batch-$nnn.json exactly as the spec says. " +
          "Read every question's English and Chinese yourself; do not generate verdicts with keyword scripts. " +
          "Write ONLY handoff/18-review/findings/batch-$nnn.findings.json (UTF-8, ensure_ascii=False). Do not modify any other file, do not delete files, do not commit or push. " +
          "Then run: python -I -X utf8 handoff/check_18_findings.py $nnn and fix the findings file until it exits 0."
  $prompt = $base
  for ($attempt = 1; $attempt -le 3; $attempt++) {
    $tag = "batch-$nnn.try$attempt"
    & $agy -p $prompt --model $model --effort high --output-format json --print-timeout 40m 1> (Join-Path $log "$tag.json") 2> (Join-Path $log "$tag.err.log")
    $e = Get-Content (Join-Path $log "$tag.err.log") -Raw -ErrorAction SilentlyContinue
    if ($e -match 'quota|RESOURCE_EXHAUSTED|rate limit|429') { Start-Sleep -Seconds 600; $attempt--; continue }
    $out = & $check
    if ($LASTEXITCODE -eq 0) { return "batch-$nnn 通過（第 $attempt 次）" }
    $prompt = $base + " The previous attempt failed validation with these errors; fix them:`n" + ($out.Substring(0, [Math]::Min(3000, $out.Length)))
  }
  return "batch-$nnn 三次仍未通過，請 Claude 檢查"
}

$jobs = @()
foreach ($nnn in $all) {
  while (@($jobs | Where-Object State -eq 'Running').Count -ge $Parallel) {
    Start-Sleep -Seconds 15
  }
  Write-Host "[$(Get-Date -Format 'MM-dd HH:mm:ss')] start batch-$nnn"
  $jobs += Start-Job -ScriptBlock $worker -ArgumentList $repo, $agy, $log, $nnn, $Model
}
$jobs | Wait-Job | Out-Null
$jobs | Receive-Job | Tee-Object -FilePath (Join-Path $log 'summary.txt')
& python -I -X utf8 handoff/check_18_findings.py --all *> (Join-Path $log 'check-all.txt')
Write-Host "[$(Get-Date -Format 'MM-dd HH:mm:ss')] 全部結束，check exit=$LASTEXITCODE；彙總見 handoff\logs\18\check-all.txt"
