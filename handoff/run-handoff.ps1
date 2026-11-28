# 自動依序把 handoff 規格交給 Antigravity（Gemini）實作，跑驗收腳本，失敗時自動補修一次。
# 用法（在 CisspWeb 資料夾）：
#   powershell -ExecutionPolicy Bypass -File handoff\run-handoff.ps1
#   powershell -ExecutionPolicy Bypass -File handoff\run-handoff.ps1 -Steps 01
#   參數：-Steps 01,02,03   -Model <agy models 裡的代號>   -SkipPermissions（跳過 agy 權限檢查，需自行承擔風險）
param(
    [string[]]$Steps = @('01', '02', '03'),
    [string]$Model = '',
    [string]$Timeout = '60m',
    [switch]$SkipPermissions
)
$ErrorActionPreference = 'Continue'
$repo = (Resolve-Path "$PSScriptRoot\..").Path
Set-Location $repo
$logDir = Join-Path $repo 'handoff\logs'
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$summary = Join-Path $logDir 'summary.md'

$agy = (Get-Command agy -ErrorAction SilentlyContinue).Source
if (-not $agy) { $agy = Join-Path $env:LOCALAPPDATA 'agy\bin\agy.exe' }
if (-not (Test-Path $agy)) { Write-Host '找不到 agy，請先安裝：irm https://antigravity.google/cli/install.ps1 | iex' -ForegroundColor Red; exit 1 }

$specs = @{
    '01' = @{ spec = 'handoff/20261008-01-rewrite-excluded.md'; check = 'handoff/check_01_rewrites.py' }
    '02' = @{ spec = 'handoff/20261008-02-new-2024-topics.md'; check = 'handoff/check_02_new_topics.py' }
    '03' = @{ spec = 'handoff/20261008-03-figures.md'; check = 'handoff/check_03_figures.py' }
}

function Invoke-Agy([string]$prompt, [string]$tag, [switch]$Continue) {
    $agyArgs = @('-p', $prompt, '--output-format', 'json', '--print-timeout', $Timeout)
    if ($Model) { $agyArgs += @('--model', $Model) }
    if ($Continue) { $agyArgs += '--continue' }
    if ($SkipPermissions) { $agyArgs += '--dangerously-skip-permissions' }
    $out = Join-Path $logDir "$tag.json"; $err = Join-Path $logDir "$tag.err.log"
    Write-Host "[$(Get-Date -Format HH:mm:ss)] agy $tag 執行中（可能需要數十分鐘）..." -ForegroundColor Cyan
    & $agy @agyArgs 1> $out 2> $err
    $code = $LASTEXITCODE
    $errText = if (Test-Path $err) { Get-Content $err -Raw } else { '' }
    if ($errText -match '(?i)(denied|not allowed|permission|approval)') {
        Write-Host "  注意：agy 回報有動作被權限擋下，詳見 $err" -ForegroundColor Yellow
    }
    return $code
}

function Invoke-Check([string]$check, [string]$tag) {
    $log = Join-Path $logDir "$tag.check.txt"
    & python $check *> $log
    $ok = ($LASTEXITCODE -eq 0)
    & node --test tests/quiz-core.test.cjs *>> $log
    $ok = $ok -and ($LASTEXITCODE -eq 0)
    return @{ ok = $ok; log = $log }
}

"# handoff 自動執行紀錄 $(Get-Date -Format 'yyyy-MM-dd HH:mm')`n" | Set-Content $summary -Encoding UTF8
foreach ($s in $Steps) {
    $t = $specs[$s]
    if (-not $t) { Write-Host "未知步驟 $s" -ForegroundColor Red; continue }
    $backup = Join-Path $repo "scratch\backup_handoff_$s`_$(Get-Date -Format yyyyMMddHHmmss)"
    New-Item -ItemType Directory -Force -Path $backup | Out-Null
    foreach ($f in @('questions.json', 'bank-manifest.json', 'script.js', 'styles.css', 'scripts\update_all_stores.py', 'data\cissp.db')) {
        if (Test-Path $f) { Copy-Item $f (Join-Path $backup ($f -replace '[\\/]', '_')) }
    }

    $prompt = "Read $($t.spec) and implement it exactly. Only modify the files it lists. Do not commit, push, or delete files. " +
              "If you need temporary or helper files, put them ONLY under handoff/work/ (writing anywhere else outside the listed files is blocked). " +
              "When finished, run the acceptance commands in the spec and write the result file the spec describes."
    $code = Invoke-Agy $prompt "step$s"
    $r = Invoke-Check $t.check "step$s"
    if (-not $r.ok) {
        Write-Host "  驗收未通過，自動補修一次..." -ForegroundColor Yellow
        $fail = (Get-Content $r.log -Raw)
        if ($fail.Length -gt 6000) { $fail = $fail.Substring(0, 6000) }
        $fix = "The acceptance check for $($t.spec) failed. Fix only these problems, following the same spec and its restrictions, then rerun the acceptance commands and update the result file. Check output:`n$fail"
        Invoke-Agy $fix "step$s-fix" -Continue | Out-Null
        $r = Invoke-Check $t.check "step$s-fix"
    }
    $status = if ($r.ok) { 'PASS' } else { 'FAIL' }
    "- 步驟 $s：$status（agy 結束碼 $code；驗收紀錄 $($r.log)；備份 $backup）" | Add-Content $summary -Encoding UTF8
    Write-Host "步驟 $s：$status" -ForegroundColor $(if ($r.ok) { 'Green' } else { 'Red' })
    if (-not $r.ok) { Write-Host '停止後續步驟，請回到 Claude 對話說「跑完了」讓 Claude 檢查。' -ForegroundColor Red; break }
}
"`n完成時間：$(Get-Date -Format 'yyyy-MM-dd HH:mm')" | Add-Content $summary -Encoding UTF8
Write-Host "全部結束。紀錄：$summary。回到 Claude 對話說「跑完了」，Claude 會驗收。" -ForegroundColor Green
