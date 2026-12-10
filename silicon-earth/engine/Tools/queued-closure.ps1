param(
  [string]$Project = 'D:\FluxGroup\silicon-earth\engine',
  [string]$Editor = 'D:\Tuanjie\Editors\2022.3.62t19\Editor\Tuanjie.exe',
  [int]$MaxWaitMinutes = 120
)

$ErrorActionPreference = 'Continue'
$deadline = (Get-Date).AddMinutes($MaxWaitMinutes)
$report = Join-Path $Project 'subsidiaries\cph4\tools\closure-reports\queued-closure.log'
$receipt = Join-Path $Project 'subsidiaries\cph4\tools\closure-reports\batchmode-final.json'
function Log([string]$m) { $line = "[$((Get-Date).ToString('HH:mm:ss'))] $m"; Write-Output $line; Add-Content -LiteralPath $report -Value $line }

Log "QUEUED CLOSURE START (maxWait=$MaxWaitMinutes min)"

while ((Get-Date) -lt $deadline) {
  # 1. Check whether ANY other Tuanjie instance holds this project. Never kill it.
  $holder = Get-CimInstance Win32_Process -Filter "Name = 'Tuanjie.exe'" |
            Where-Object { $_.CommandLine -like "*$Project*" } |
            Select-Object -First 1
  if ($holder) {
    Log "WAIT project busy by PID=$($holder.ProcessId); sleeping 10s"
    Start-Sleep -Seconds 10
    continue
  }

  # 2. Run the real batchmode closure (builds scene, ShaderUtil check, 3 E2E rounds).
  $runStart = Get-Date
  $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
  $log = Join-Path $Project "Logs\queued-$stamp.log"
  Log "RUN batchmode -> $log"
  $args = @('-batchmode','-nographics','-quit','-projectPath',$Project,
            '-executeMethod','SiliconEarth.EditorTools.SiliconBatchTest.Run','-logFile',$log)
  $p = Start-Process -FilePath $Editor -ArgumentList $args -PassThru
  $done = $p.WaitForExit(300000)
  if (-not $done) { Log 'RUN timeout; retry'; continue }
  if ($p.ExitCode -eq 1073741845) { Log 'RUN lock conflict (race); requeue'; Start-Sleep -Seconds 5; continue }
  if ($p.ExitCode -ne 0) {
    Log "RUN FAILED exit=$($p.ExitCode) (compiler/editor error) -> NOT a pass; needs repair"
    Copy-Item -LiteralPath $log -Destination (Join-Path $Project 'subsidiaries\cph4\tools\closure-reports\queued-failed.log') -Force
    exit 2
  }

  # 3. Verify the receipt is genuinely PASS with 3 rounds.
  if (-not (Test-Path -LiteralPath $receipt)) { Log 'RUN no receipt; retry'; continue }
  # Reject stale receipts: a PASS file left over from an earlier run must never be accepted.
  $rTime = (Get-Item -LiteralPath $receipt).LastWriteTime
  if ($rTime -lt $runStart) { Log "STALE-RECEIPT mtime=$rTime < runStart=$runStart -> reject"; exit 2 }
  $txt = Get-Content -LiteralPath $receipt -Raw
  $verdictPass = $txt -match '"verdict"\s*:\s*"PASS"'
  $errors0 = $txt -match '"shaderErrors"\s*:\s*0'
  $runs3 = $txt -match '"passRuns"\s*:\s*3'
  if ($verdictPass -and $errors0 -and $runs3) {
    Log 'QUEUED CLOSURE PASS shaderErrors=0 passRuns=3 -> CLOSED'
    exit 0
  }

  # 4. Real code failure: write reason and stop for AI repair (do not blind retry).
  Log "RUN FAILED receipt=$txt (real failure; needs repair)"
  Copy-Item -LiteralPath $log -Destination (Join-Path $Project 'subsidiaries\cph4\tools\closure-reports\queued-failed.log') -Force
  exit 2
}

Log 'QUEUED CLOSURE TIMEOUT (lock never released)'
exit 3
