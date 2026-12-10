# -*- coding: utf-8 -*-
# 硅基世界·玩法线自动推进器 v3
#
# v3 修：Start-Process 的 -ArgumentList 会把多行提示词按空格拆散（实测 codely 报 Unknown arguments），
#        改用 Start-Job 传参（序列化传值，不做命令行拼接），超时用 Wait-Job 控制。
#
# 用法：powershell -NoProfile -ExecutionPolicy Bypass -File autopilot.ps1
# 暂停：同目录建空文件 .autopilot.paused（人工改文件前必做，改完删）

param(
  [int]$EveryMinutes = 20,
  [int]$TimeoutMin = 20,
  [int]$MaxRounds = 0
)

$ErrorActionPreference = "Continue"

$root = "D:\FluxGroup"
$dir  = Join-Path $root "silicon-earth\docs\design\proto"
$log  = Join-Path $dir "autopilot.log"
$lock = Join-Path $dir ".autopilot.lock"
$pidf = Join-Path $dir ".autopilot.pid"
$paus = Join-Path $dir ".autopilot.paused"
$cli  = "D:\TUANJIEAI\Tuanjie Cowork\cli\bin\win32-x64\codely.exe"

function Write-Log([string]$msg) {
  $line = "{0} {1}" -f (Get-Date -Format "MM-dd HH:mm:ss"), $msg
  Add-Content -Path $log -Value $line -Encoding UTF8
}

# 轮次判据：Done 不等于真干活（旧实例每轮秒退也记 done）。以 HEAD 是否前移为准。
function Head-Mark([string]$h0) {
  $h1 = (& git -C $root rev-parse HEAD 2>$null | Select-Object -First 1)
  if ($h0 -and $h1 -and $h0 -ne $h1) { return "HEAD moved" }
  return "NO-COMMIT"
}

function Rotate-Log {
  if ((Test-Path $log) -and ((Get-Item $log).Length -gt 300KB)) {
    Move-Item $log "$log.1" -Force -ErrorAction SilentlyContinue
  }
}

function Clear-Artifacts {
  # 只清 6 小时前的旧截图：交互线可能正在验证自己的 png，删别人的活件等于踩车
  Get-ChildItem $dir -Filter *.png -File -ErrorAction SilentlyContinue |
    Where-Object { $_.LastWriteTime -lt (Get-Date).AddHours(-6) } |
    Remove-Item -Force -ErrorAction SilentlyContinue
  Remove-Item (Join-Path $dir ".round.out"), (Join-Path $dir ".round.err") -Force -ErrorAction SilentlyContinue
}

# 单实例守卫：pid 文件记的进程还活着且跑的就是本脚本，就不要再起第二个
# （11-28 实锤：旧实例 57936 与新实例 47268 并存，轮次编号分裂成 250 / 93，日志不可读）
if (Test-Path $pidf) {
  $oldPid = (Get-Content $pidf -Raw -ErrorAction SilentlyContinue)
  if ($oldPid) { $oldPid = $oldPid.Trim() }
  if ($oldPid -match '^\d+$' -and $oldPid -ne "$PID") {
    $oldProc = Get-CimInstance Win32_Process -Filter "ProcessId=$oldPid" -ErrorAction SilentlyContinue
    if ($oldProc -and $oldProc.CommandLine -like "*autopilot.ps1*") {
      Write-Host "autopilot already running (pid=$oldPid), exit"
      exit 0
    }
  }
}

Rotate-Log
Clear-Artifacts
$PID | Out-File -FilePath $pidf -Encoding ascii -Force

$prompt = @'
你是硅基世界玩法线的自动推进员。只做玩法，不碰其他线，不向用户请示。

第一步：读 D:\FluxGroup\silicon-earth\docs\design\proto\PROGRESS.md（边界、固定命令、待办、已否决路径、上一轮做到哪），并跑 git log -3 -- silicon-earth/docs/design 与 git status 核对盘上现状。

【硬边界】只许写 D:\FluxGroup\silicon-earth\docs\design\ 之下（含 proto\）；禁改 modules\ 任何文件、TASKS.json、其他业务线目录；不引入依赖、不联网取数据；一轮只做一件事，改动不超过 3 个文件。

【每轮做什么】从 PROGRESS.md 的「三 待办」取第一件没做完的；待办空了就按第四节找 3 个真实缺陷、修 1 个。做完打勾。

【必做验证】①python D:\FluxGroup\silicon-earth\docs\design\proto\build_entry.py 重新生成 entry.html；②按 PROGRESS.md 的无头 Chrome 命令截图，read_image 亲眼看（不许白屏、文字重叠、横向裁切）；③把「做了什么 / 怎么验的 / 下一轮第一件」追加到「六 轮次记录」，只追加不整篇重写。

【收口】只 git add 与 commit D:\FluxGroup\silicon-earth\docs\design\ 下的文件；截图在提交前删掉。最后只回三行：做了什么、怎么验的、下一轮做什么。

【纪律】没有工具结果支撑一律写「未验证」。发现 .autopilot.paused 或文件正被他人修改时，先说明并只做只读工作。
'@

$round = 0
while ($true) {
  $round++
  Rotate-Log

  if (Test-Path $paus) { Write-Log "round $round skipped (paused)"; Start-Sleep 300; continue }

  if (Test-Path $lock) {
    $age = (Get-Date) - (Get-Item $lock).LastWriteTime
    if ($age.TotalMinutes -gt ($TimeoutMin + 10)) {
      Remove-Item $lock -Force -ErrorAction SilentlyContinue
      Write-Log "round $round stale lock removed ($([int]$age.TotalMinutes)m)"
    } else {
      Write-Log "round $round skipped (previous still running)"
      Start-Sleep 120
      continue
    }
  }

  New-Item -ItemType File -Path $lock -Force | Out-Null
  Write-Log "round $round start"
  $head0 = (& git -C $root rev-parse HEAD 2>$null | Select-Object -First 1)
  $sw = [Diagnostics.Stopwatch]::StartNew()

  $job = $null
  try {
    $job = Start-Job -ScriptBlock {
      param($cli, $root, $text)
      Set-Location $root
      & $cli -p $text --approval-mode=yolo --disable-next-speaker-check 2>&1
    } -ArgumentList $cli, $root, $prompt

    if (Wait-Job $job -Timeout ($TimeoutMin * 60)) {
      $out = Receive-Job $job -ErrorAction SilentlyContinue | Out-String
      Add-Content -Path $log -Value $out -Encoding UTF8
      Write-Log ("round {0} done in {1}m [{2}]" -f $round, [int]$sw.Elapsed.TotalMinutes, (Head-Mark $head0))
    } else {
      Stop-Job $job -ErrorAction SilentlyContinue
      Write-Log ("round {0} timeout after {1}m -> stopped [{2}]" -f $round, $TimeoutMin, (Head-Mark $head0))
    }
  } catch {
    Write-Log ("round {0} error: {1}" -f $round, $_.Exception.Message)
  } finally {
    if ($job) { Remove-Job $job -Force -ErrorAction SilentlyContinue }
    Remove-Item $lock -Force -ErrorAction SilentlyContinue
    Clear-Artifacts
  }

  if ($MaxRounds -gt 0 -and $round -ge $MaxRounds) { break }
  Start-Sleep -Seconds ($EveryMinutes * 60)
}
