# UGC 自动开发工 v3.1（干净重写）
# 护栏：单飞锁 / 限次 / 超时 / 备份轮转 / Diff / 熔断 / 失败即停
param([switch]$Dry, [int]$MaxModules = 3)

$ErrorActionPreference = 'Stop'
$root      = 'E:\Flux\world\ugc'
$loop      = Join-Path $root 'work\loop'
$runs      = Join-Path $loop 'auto-runs'
$stateFile = Join-Path $loop 'STATE.json'
$queueFile = Join-Path $loop 'QUEUE.md'
$logFile   = Join-Path $loop 'AUTO-LOG.jsonl'
$lockFile  = Join-Path $loop 'auto-worker.lock'
$stopFile  = Join-Path $loop 'STOP'

New-Item -ItemType Directory -Force -Path $runs | Out-Null

function Log($obj) {
    $o = @{}
    foreach ($k in $obj.Keys) { $o[$k] = $obj[$k] }
    $o['ts'] = (Get-Date).ToString('o')
    Add-Content -Path $logFile -Value (ConvertTo-Json $o -Compress) -Encoding UTF8
}

function LoadLog {
    $list = @()
    if (-not (Test-Path $logFile)) { return $list }
    foreach ($line in (Get-Content $logFile -ErrorAction SilentlyContinue)) {
        if (-not $line.Trim()) { continue }
        try { $o = $line | ConvertFrom-Json } catch { continue }
        $t = $null
        try { $t = [datetimeoffset]::Parse([string]$o.ts).LocalDateTime } catch { $t = $null }
        if ($t) { $o | Add-Member -NotePropertyName _ts -NotePropertyValue $t -Force }
        $list += $o
    }
    return $list
}

function DirHash($dir) {
    if (-not (Test-Path $dir)) { return '' }
    $files = Get-ChildItem $dir -Recurse -File -ErrorAction SilentlyContinue | Sort-Object FullName
    $all = ($files | ForEach-Object { (Get-FileHash $_.FullName -Algorithm MD5).Hash }) -join ''
    $md5 = [Security.Cryptography.MD5]::Create()
    return [BitConverter]::ToString($md5.ComputeHash([Text.Encoding]::UTF8.GetBytes($all))).Replace('-','')
}
function StateHash { return (@('demo','rules','test') | ForEach-Object { DirHash (Join-Path $root $_) }) -join '|' }

if (Test-Path $stopFile) { Log @{event='skip';reason='stopped'}; exit 0 }

# 单飞锁
if (Test-Path $lockFile) {
    $lk = $null
    try { $lk = Get-Content $lockFile -Raw | ConvertFrom-Json } catch {}
    if ($lk) {
        $lkT = $null
        try { $lkT = [datetimeoffset]::Parse([string]$lk.ts).LocalDateTime } catch {}
        if ($lkT) {
            $age = ((Get-Date) - $lkT).TotalMinutes
            if ($age -lt 120) { Log @{event='skip';reason='locked';age=[math]::Round($age,1)}; exit 0 }
        }
    }
    Remove-Item $lockFile -Force -ErrorAction SilentlyContinue
}

@{ pid = $PID; ts = (Get-Date).ToString('o'); mode = 'v3.1' } | ConvertTo-Json | Set-Content $lockFile -Encoding UTF8

try {
    $doneCount = 0
    while ($doneCount -lt $MaxModules) {
        $all = LoadLog
        $today = (Get-Date).ToString('yyyy-MM-dd')

        $todayStarts = @($all | Where-Object { $_.event -eq 'start' -and $_.PSObject.Properties['_ts'] -and $_.\_ts.ToString('yyyy-MM-dd') -eq $today })
        if ($todayStarts.Count -ge 60) { Log @{event='skip';reason='daily-cap'}; break }

        $hourStarts = @($all | Where-Object { $_.event -eq 'start' -and $_.PSObject.Properties['_ts'] -and $_.\_ts -gt (Get-Date).AddHours(-1) })
        if ($hourStarts.Count -ge 6) { Log @{event='skip';reason='hourly-cap'}; break }

        $last3 = @($all | Where-Object { $_.event -in @('pass','reject') } | Select-Object -Last 3)
        if ($last3.Count -eq 3 -and (@($last3 | Where-Object { $_.event -eq 'reject' }).Count -eq 3)) {
            "熔断：连续 3 次 reject，$((Get-Date).ToString('yyyy-MM-dd HH:mm:ss'))" | Set-Content $stopFile -Encoding UTF8
            Log @{event='circuit-break'}; break
        }

        if (-not (Test-Path $stateFile)) { Log @{event='skip';reason='no-state'}; break }
        $state = Get-Content $stateFile -Raw | ConvertFrom-Json
        $cur = $state.current
        if (-not $cur) { Log @{event='skip';reason='no-current'}; break }

        $brief = Get-ChildItem (Join-Path $loop 'briefs') -Filter "*-$cur.md" -ErrorAction SilentlyContinue |
                 Sort-Object LastWriteTime -Descending | Select-Object -First 1
        if (-not $brief) { Log @{event='skip';reason='no-brief';module=$cur}; break }

        $ts = Get-Date -Format 'yyyyMMdd-HHmmss'
        $prompt = "读取 $($brief.FullName) 并严格按任务单执行。只编辑文件，不运行任何 shell 命令；绝对不要启动 codely 或任何子进程；必须实际修改代码文件；不得删除或收紧 plot.schema.json / assets.registry.json 的既有字段；完成后 3 行内说明改了哪些文件。"

        if ($Dry) {
            Write-Output "DRY module=$cur brief=$($brief.Name) promptLen=$($prompt.Length) today=$($todayStarts.Count) hour=$($hourStarts.Count)"
            break
        }

        # 备份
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
        Log @{event='start';module=$cur;brief=$brief.Name;backup=[string]$backup}

        $execOk = $false
        $outFile = Join-Path $runs "run-$ts.out.log"
        $errFile = Join-Path $runs "run-$ts.err.log"
        try {
            $codelyExe = (Get-Command codely).Source
            $proc = Start-Process -FilePath $codelyExe `
                -ArgumentList @('-p', $prompt, '--approval-mode', 'auto_edit', '--disable-next-speaker-check') `
                -RedirectStandardOutput $outFile -RedirectStandardError $errFile `
                -NoNewWindow -PassThru
            if (-not $proc.WaitForExit(1500000)) {
                try { $proc.Kill() } catch {}
                throw 'timeout(25min)'
            }
            $execOk = $true
        } catch {
            Log @{event='reject';module=$cur;reason='exec-error';msg=$_.Exception.Message}
        }

        $changed = (StateHash) -ne $hashBefore
        $judgeOut = ''
        $pass = $false
        if ($execOk) {
            $judgeOut = & node (Join-Path $root 'tools\judge.mjs') --json 2>&1 | Select-Object -Last 1
            $pass = ($judgeOut -match '"verdict":"PASS"') -and $changed
        }

        if ($pass) {
            $q = [System.IO.File]::ReadAllText($queueFile)
            $pattern = "(\|\s*" + [regex]::Escape($cur) + "\s*\|[^|]*\|[^|]*\|)\s*todo\s*\|"
            [System.IO.File]::WriteAllText($queueFile, [regex]::Replace($q, $pattern, '$1 done |'))
            Log @{event='pass';module=$cur;changed=$changed;judge=$judgeOut}
            $doneCount++
            @{ round = $state.round; current = $null; updatedAt = (Get-Date).ToString('o') } |
                ConvertTo-Json | Set-Content $stateFile -Encoding UTF8
            continue
        } else {
            foreach ($item in @('demo','rules','tools','test')) {
                $b = Join-Path $backup $item
                if (Test-Path $b) { Copy-Item $b (Join-Path $root $item) -Recurse -Force }
            }
            foreach ($f in @('plot.schema.json','assets.registry.json','validate-plot.mjs')) {
                $b = Join-Path $backup $f
                if (Test-Path $b) { Copy-Item $b (Join-Path $root $f) -Force }
            }
            $reason = if (-not $execOk) { 'exec-error' } elseif (-not $changed) { 'no-change' } else { 'judge-fail' }
            Add-Content -Path (Join-Path $loop 'ALERT.md') -Value ("## 自动执行未通过 $ts`n- 模块 $cur`n- 原因 $reason`n- 已回滚`n") -Encoding UTF8
            Log @{event='reject';module=$cur;reason=$reason;judge=$judgeOut}
            break
        }
    }
    Log @{event='run-end'; done=$doneCount}
} finally {
    Remove-Item $lockFile -Force -ErrorAction SilentlyContinue
}
