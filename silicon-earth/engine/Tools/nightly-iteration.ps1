param(
  [string]$Project = 'D:\FluxGroup\silicon-earth\engine',
  [string]$Editor = 'D:\Tuanjie\Editors\2022.3.62t19\Editor\Tuanjie.exe',
  [int]$MaxRounds = 3
)

$ErrorActionPreference = 'Continue'
$date = Get-Date -Format 'yyyyMMdd'
$reportDir = Join-Path $Project "subsidiaries\cph4\tools\closure-reports\nightly-$date"
if (-not (Test-Path -LiteralPath $reportDir)) { New-Item -ItemType Directory -Path $reportDir -Force | Out-Null }

Write-Output "[NIGHTLY] START $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"

# 1. Snapshot git status (informational only; never revert)
$git = Join-Path $reportDir 'git-status.txt'
pushd $Project
git status --short 2>&1 | Out-File -FilePath $git -Encoding UTF8
popd
Write-Output "[NIGHTLY] git snapshot -> $git"

# 2. Batchmode E2E rounds
$pass = 0
$fail = 0
for ($i = 1; $i -le $MaxRounds; $i++) {
  $log = Join-Path $reportDir "batch-round$i.log"
  $args = @('-batchmode','-nographics','-quit','-projectPath',$Project,
            '-executeMethod','SiliconEarth.EditorTools.SiliconBatchTest.Run','-logFile',$log)
  $p = Start-Process -FilePath $Editor -ArgumentList $args -PassThru
  $done = $p.WaitForExit(300000)
  if (-not $done) {
    Write-Output "[NIGHTLY] ROUND $i TIMEOUT"
    $fail++
    continue
  }
  if ($p.ExitCode -ne 0) {
    Write-Output "[NIGHTLY] ROUND $i EXIT=$($p.ExitCode)"
    $fail++
    continue
  }
  $final = Join-Path $Project 'subsidiaries\cph4\tools\closure-reports\batchmode-final.json'
  if ((Test-Path -LiteralPath $final) -and ((Get-Content -LiteralPath $final -Raw) -match '"verdict":"PASS"')) {
    Write-Output "[NIGHTLY] ROUND $i PASS"
    $pass++
  } else {
    Write-Output "[NIGHTLY] ROUND $i FAIL (receipt)"
    $fail++
  }
}

# 3. Copyright gate
$gate = Join-Path $reportDir 'copyright.txt'
pushd $Project
python subsidiaries\cph4\tools\check_ip_originality.py 2>&1 | Out-File -FilePath $gate -Encoding UTF8
popd
$copyright = if ((Get-Content -LiteralPath $gate -Raw) -match 'VERDICT=PASS') { 'PASS' } else { 'FAIL' }
Write-Output "[NIGHTLY] COPYRIGHT $copyright"

# 4. Summary
$verdict = if ($fail -eq 0 -and $copyright -eq 'PASS') { 'PASS' } else { 'FAIL' }
$summary = Join-Path $reportDir 'summary.md'
@(
  "# Nightly $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')",
  "",
  "- batchmode rounds: PASS=$pass FAIL=$fail",
  "- copyright gate: $copyright",
  "- verdict: $verdict",
  "",
  "## Next",
  "- If FAIL: inspect batch-round*.log and batchmode-final.json; fix in next AI session; streak resets to 0.",
  "- If PASS: pick one module from NIGHTLY-ITERATION-PLAN.md §3 and deepen it."
) | Out-File -FilePath $summary -Encoding UTF8

Write-Output "[NIGHTLY] FINAL verdict=$verdict report=$summary"
