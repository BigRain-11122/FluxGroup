# 本地产线无人值守实验跑器
#   计划任务 Flux-SDLabRunner 每 10 分钟调一次；每轮只跑实验清单（work/sd-lab/queue.json）里的第一条待跑项。
#   每项 = 一组固定参数 → 出图 → 分割抠底 + 质检 → 对照板 → 结果追加到 RUNS.jsonl。
#   看板、打分、复盘、排下一批由会话来做（台账 work/sd-lab/LEDGER.md）。
# 让路规则：STOP 文件存在 / 空闲内存 < 4GB / 显存已占 > 2.5GB（有人在用显卡）/ 已有一轮在跑 → 本轮直接退出。
$ErrorActionPreference = 'Continue'  # 不能用 Stop：原生命令写到 stderr 的告警（如 transformers 提示）会被当成异常中断整轮
$ROOT = 'E:\Flux\world\ugc'
$LAB = Join-Path $ROOT 'work\sd-lab'
$PY = 'E:\Flux\tools\sd\.venv\Scripts\python.exe'
$QueueFile = Join-Path $LAB 'queue.json'   # 注意：PowerShell 变量不区分大小写，路径与队列对象必须用完全不同的名字
$LOG = Join-Path $LAB 'runner.log'
$RUNS = Join-Path $LAB 'RUNS.jsonl'
$LOCK = Join-Path $LAB 'runner.lock'

function Log($m) { ("[{0}] {1}" -f (Get-Date -Format 'MM-dd HH:mm:ss'), $m) | Out-File -FilePath $LOG -Append -Encoding utf8 }
function SaveQueue($queue) { [IO.File]::WriteAllText($QueueFile, [string]($queue | ConvertTo-Json -Depth 6), [Text.UTF8Encoding]::new($false)) }

if (Test-Path (Join-Path $LAB 'STOP')) { Log 'STOP 文件存在，本轮不跑'; exit 0 }
if (Test-Path $LOCK) {
  $owner = Get-Content $LOCK -ErrorAction SilentlyContinue
  if ($owner -and (Get-Process -Id $owner -ErrorAction SilentlyContinue)) { exit 0 }   # 已有一轮在跑
}
$PID | Out-File $LOCK -Encoding ascii
$done = $null
try {
  Push-Location $ROOT
  $env:HF_HUB_OFFLINE = '1'
  $free = (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB
  $gpu = [int](((nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits) -join '') -replace '\D', '')
  if ($free -lt 4 -or $gpu -gt 2500) { Log ("让路：空闲内存 {0:N1}GB / 显存已占 {1}MB" -f $free, $gpu); exit 0 }
  $queue = Get-Content $QueueFile -Raw -Encoding UTF8 | ConvertFrom-Json
  # 防断粮：待跑不足 5 项就自动续「抽种子」实验（自由生成 + 随机种子，永远有用的挑选素材；12-04 夜间断粮 8 小时的根治）
  $todoCount = @($queue.experiments | Where-Object { $_.status -eq 'todo' }).Count
  if ($todoCount -lt 5) {
    $r = Get-Random -Minimum 1000 -Maximum 99999
    $pick = @('bld-repair-01,bld-shop-02,bld-house-01', 'prop-lamp-01,prop-sign-01,prop-fence-01,prop-bench-01',
              'gnd-road-01,gnd-sidewalk-01,gnd-lot-01,gnd-grass-01', 'nature-tree-01,npc-resident-01,npc-mechanic-01,bld-power-01') | Get-Random
    $queue.experiments += [pscustomobject]@{ id = "auto-$r"; note = "自动续：自由生成抽种子 $r"; status = 'todo'
      args = @('--batch', 'asset.prompts.json', '--model', 'E:\Flux\tools\sd\models\yntec-voxel', '--size', '768', '--steps', '28', '--seeds', "$r", '--only', $pick) }
    SaveQueue $queue
    Log "FEED 待跑 $todoCount 项 → 已续 auto-$r"
  }
  $next = @($queue.experiments | Where-Object { $_.status -eq 'todo' })[0]
  if (-not $next) { Log '没有待跑实验（STARVED，等会话排下一批）'; exit 0 }

  $out = "tmp\sd\lab\$($next.id)"
  $t0 = Get-Date
  Log ("START {0}  {1}" -f $next.id, $next.note)
  $a = @($next.args)
  & $PY tools\sd\gen.py @a --outdir $out *>> "$out.log"
  $ok = ($LASTEXITCODE -eq 0)
  $clean = 0; $single = 0; $n = 0
  if ($ok) {
    & $PY tools\sd\matt.py --dir $out --manifest "$out\manifest.json" *>> "$out.log"
    $qcPath = "$out-cut\qc.json"
    if (Test-Path $qcPath) {
      $qc = (Get-Content $qcPath -Raw -Encoding UTF8 | ConvertFrom-Json).images
      foreach ($p in $qc.PSObject.Properties) {
        $n++
        if ($p.Value.border_clean -ge 0.995) { $clean++ }
        if ($p.Value.components -eq 1) { $single++ }
      }
      & $PY tools\sd\sheet.py --dir "$out-cut" --out "tmp\sd\lab\$($next.id)-BOARD.png" --cols 4 --cell 360 *>> "$out.log"
    }
  }
  $sec = [math]::Round(((Get-Date) - $t0).TotalSeconds)
  $next.status = if ($ok) { 'done' } else { 'failed' }
  $next | Add-Member -NotePropertyName at -NotePropertyValue (Get-Date -Format 'yyyy-MM-dd HH:mm') -Force
  $next | Add-Member -NotePropertyName result -NotePropertyValue ("{0} 张 · 背景洁净 {1}/{2} · 单物体 {3}/{2} · {4}s" -f $n, $clean, $n, $single, $sec) -Force
  SaveQueue $queue
  $done = $next.id
  Log ("{0} {1}  {2}" -f $next.status.ToUpper(), $next.id, $next.result)
  $rec = [ordered]@{ id = $next.id; status = $next.status; images = $n; clean = $clean; single = $single; seconds = $sec; at = (Get-Date -Format 's') }
  ($rec | ConvertTo-Json -Compress) | Out-File $RUNS -Append -Encoding utf8
} catch {
  Log ("ERROR {0}" -f $_.Exception.Message)
} finally {
  Remove-Item $LOCK -ErrorAction SilentlyContinue
  Pop-Location
}
if ($done) { "done $done" }
