# UGC 自动开发工 v2：用 Codely 无头执行任务单
# 七道护栏：单飞锁 / 限次(时+日) / 超时 / 备份轮转 / Diff 检查 / 断电恢复 / 熔断
param([switch]$Dry)

$ErrorActionPreference = 'Stop'
$root  = 'E:\Flux\world\ugc'
$loop  = Join-Path $root 'work\loop'
$runs  = Join-Path $loop 'auto-runs'
$stateFile = Join-Path $loop 'STATE.json'
$queueFile = Join-Path $loop 'QUEUE.md'
$logFile   = Join-Path $loop 'AUTO-LOG.jsonl'
$lockFile  = Join-Path $loop 'auto-worker.lock'
$stopFile  = Join-Path $loop 'STOP'

New-Item -ItemType Directory -Force -Path $runs | Out-Null
$now = Get-Date

function Log($obj) {
    $obj | Add-Member -NotePropertyName ts -NotePropertyValue ($now.ToString('o')) -Force
    Add-Content -Path $logFile -Value (ConvertTo-Json $obj -Compress) -Encoding UTF8
}
function ReadLog {
    if (-not (Test-Path $logFile)) { return @() }
    Get-Content $logFile | Where-Object { $_.Trim() } | ForEach-Object { try { $_ | ConvertFrom-Json } catch {} }
}
function DirHash($dir) {
    if (-not (Test-Path $dir)) { return '' }
    $files = Get-ChildItem $dir -Recurse -File -ErrorAction SilentlyContinue | Sort-Object FullName
    $all = ($files | ForEach-Object { (Get-FileHash $_.FullName -Algorithm MD5).Hash }) -join ''
    $md5 = [Security.Cryptography.MD5]::Create()
    return [BitConverter]::ToString($md5.ComputeHash([Text.Encoding]::UTF8.GetBytes($all))).Replace('-','')
}
function StateHash {
    return (@('demo','rules','test') | ForEach-Object { DirHash (Join-Path $root $_) }) -join '|'
}

# 0) 熔断
if (Test-Path $stopFile) { Log @{event='skip';reason='stopped'}; exit 0 }

# 1) 单飞锁
if (Test-Path $lockFile) {
    try {
        $lk = Get-Content $lockFile -Raw | ConvertFrom-Json
        $age = ($now - [datetimeoffset]::Parse($lk.ts).LocalDateTime).TotalMinutes
        if ($age -lt 30) { Log @{event='skip';reason='locked';age=[math]::Round($age,1)}; exit 0 }
    } catch {}
    Remove-Item $lockFile -Force -ErrorAction SilentlyContinue
}

# 2) 限次：每小时 1 次 + 每日 ≤12
$all = ReadLog
$today = $now.ToString('yyyy-MM-dd')
$todayStarts = @($all | Where-Object { $_.event -eq 'start' -and ([datetimeoffset]::Parse($_.ts).LocalDateTime.ToString('yyyy-MM-dd') -eq $today) })
if ($todayStarts.Count -ge 12) { Log @{event='skip';reason='daily-cap'}; exit 0 }
$hourStarts = @($all | Where-Object { $_.event -eq 'start' -and ([datetimeoffset]::Parse($_.ts).LocalDateTime -gt $now.AddHours(-1)) })
if ($hourStarts.Count -ge 1) { Log @{event='skip';reason='hourly-cap'}; exit 0 }

# 3) 熔断检查：最近 3 次是否都 reject
$results = @($all | Where-Object { $_.event -in @('pass','reject') } | Select-Object -Last 3)
if ($results.Count -eq 3 -and (@($results | Where-Object { $_.event -eq 'reject' }).Count -eq 3)) {
    "熔断：连续 3 次 reject，$( $now.ToString('yyyy-MM-dd HH:mm:ss') )" | Set-Content $stopFile -Encoding UTF8
    Log @{event='circuit-break'}
    exit 0
}

# 4) 当前模块
if (-not (Test-Path $stateFile)) { Log @{event='skip';reason='no-state'}; exit 0 }
$state = Get-Content $stateFile -Raw | ConvertFrom-Json
$cur = $state.current
if (-not $cur) { Log @{event='skip';reason='no-current'}; exit 0 }

$brief = Get-ChildItem (Join-Path $loop 'briefs') -Filter "*-$cur.md" -ErrorAction SilentlyContinue |
         Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $brief) { Log @{event='skip';reason='no-brief';module=$cur}; exit 0 }

$ts = Get-Date -Format 'yyyyMMdd-HHmmss'
$prompt = @"
你在 E:\Flux\world\ugc 工作。严格按下面任务单执行，只做任务单要求的事。

$([System.IO.File]::ReadAllText($brief.FullName))

硬约束（违反即失败）：
1) 只编辑文件，不运行任何 shell 命令；
2) 绝对不要启动 codely 或任何子进程/子代理（防递归）；
3) 不得删除或收紧 plot.schema.json / assets.registry.json 的既有字段；
4) 不得修改规则码的既有含义；
5) 必须实际修改代码文件（只写文档视为空转）；
6) 完成后用 3 行以内说明改了哪些文件。
"@

if ($Dry) {
    Write-Output "== DRY RUN =="
    Write-Output "module=$cur brief=$($brief.Name) promptLen=$($prompt.Length)"
    Write-Output "todayStarts=$($todayStarts.Count) hourStarts=$($hourStarts.Count)"
    Write-Output "stateHash=$((StateHash))"
    exit 0
}

# 5) 写锁
@{ pid = $PID; ts = $now.ToString('o'); module = $cur } | ConvertTo-Json | Set-Content $lockFile -Encoding UTF8

# 6) 备份（保留最近 5 份）
$backup = Join-Path $loop "backup-$ts"
New-Item -ItemType Directory -Force -Path $backup | Out-Null
foreach ($item in @('demo','rules','tools','test')) {
    $src = Join-Path $root $item
    if (Test-Path $src) { Copy-Item $src (Join-Path $backup $item) -Recurse -Force }
}
foreach ($f in @('plot.schema.json','assets.registry.json','validate-plot.mjs')) {
    $src = Join-Path $root $f
    if (Test-Path $src) { Copy-Item $src (Join-Path $backup $f) -Force }
}
Get-ChildItem $loop -Directory -Filter 'backup-*' | Sort-Object Name -Descending |
    Select-Object -Skip 5 | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

$hashBefore = StateHash
$log = Join-Path $runs "run-$ts.log"
Log @{event='start';module=$cur;brief=$brief.Name;backup=[string]$backup}

# 7) 执行（超时 25 分钟 + 递归防护环境变量）
try {
    $job = Start-Job -ScriptBlock {
        param($p, $logPath)
        $env:CODELY_AUTO = '1'
        & codely -p $p --approval-mode auto_edit --disable-next-speaker-check 2>&1 |
            Out-File $logPath -Encoding UTF8
    } -ArgumentList $prompt, $log
    $done = Wait-Job $job -Timeout 1500
    if (-not $done) { Stop-Job $job; throw 'timeout(25min)' }
    Remove-Job $job -Force -ErrorAction SilentlyContinue
} catch {
    Remove-Item $lockFile -Force -ErrorAction SilentlyContinue
    foreach ($item in @('demo','rules','tools','test')) {
        $b = Join-Path $backup $item
        if (Test-Path $b) { Copy-Item $b (Join-Path $root $item) -Recurse -Force }
    }
    Log @{event='reject';module=$cur;reason='exec-error';msg=$_.Exception.Message}
    Write-Output "FAILED: $($_.Exception.Message)（已回滚）"
    exit 1
}

# 8) Diff 检查（防空转）
$hashAfter = StateHash
$changed = ($hashBefore -ne $hashAfter)

# 9) judge
$judgeOut = & node (Join-Path $root 'tools\judge.mjs') --json 2>&1 | Select-Object -Last 1
$pass = ($judgeOut -match '"verdict":"PASS"') -and $changed

if ($pass) {
    $q = [System.IO.File]::ReadAllText($queueFile)
    $pattern = "(\|\s*" + [regex]::Escape($cur) + "\s*\|[^|]*\|[^|]*\|)\s*todo\s*\|"
    [System.IO.File]::WriteAllText($queueFile, [regex]::Replace($q, $pattern, '$1 done |'))
    Log @{event='pass';module=$cur;changed=$changed;judge=$judgeOut}
    Write-Output "PASS: $cur 已完成并归档"
} else {
    foreach ($item in @('demo','rules','tools','test')) {
        $b = Join-Path $backup $item
        if (Test-Path $b) { Copy-Item $b (Join-Path $root $item) -Recurse -Force }
    }
    foreach ($f in @('plot.schema.json','assets.registry.json','validate-plot.mjs')) {
        $b = Join-Path $backup $f
        if (Test-Path $b) { Copy-Item $b (Join-Path $root $f) -Force }
    }
    $reason = if (-not $changed) { 'no-change(空转)' } else { 'judge-fail' }
    Add-Content -Path (Join-Path $loop 'ALERT.md') -Value ("## 自动执行未通过 $ts`n- 模块 $cur`n- 原因 $reason`n- 已回滚`n") -Encoding UTF8
    Log @{event='reject';module=$cur;reason=$reason;judge=$judgeOut}
    Write-Output "REJECT: $cur（$reason，已回滚）"
}

Remove-Item $lockFile -Force -ErrorAction SilentlyContinue
