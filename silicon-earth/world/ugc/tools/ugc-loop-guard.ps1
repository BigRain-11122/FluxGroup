# UGC 循环守护：检查心跳、自愈任务、写状态与告警
# 由 Flux-UGCLoopGuard 每 15 分钟调用（wscript 隐藏启动）
$ErrorActionPreference = 'SilentlyContinue'

$root     = 'E:\Flux\world\ugc'
$hb       = Join-Path $root 'work\loop\HEARTBEAT.json'
$status   = Join-Path $root 'work\loop\STATUS.md'
$alert    = Join-Path $root 'work\loop\ALERT.md'
$taskName = 'Flux-UGCDevLoop'
$vbs      = Join-Path $root 'tools\run-ugc-loop.vbs'
$now      = Get-Date

# 1) 心跳年龄
$ageMin = 9999
if (Test-Path $hb) {
    try {
        $h = Get-Content $hb -Raw | ConvertFrom-Json
        $t = [datetimeoffset]::Parse($h.ts).LocalDateTime
        $ageMin = ($now - $t).TotalMinutes
    } catch { $ageMin = 9999 }
}

# 2) 任务状态
$task   = Get-ScheduledTask -TaskName $taskName
$exists = ($null -ne $task)
$state  = if ($exists) { [string]$task.State } else { 'Missing' }

# 3) 自愈：不存在或未就绪则重建
$rebuilt = $false
if ((-not $exists) -or ($state -ne 'Ready' -and $state -ne 'Running')) {
    if (Test-Path $vbs) {
        $action    = New-ScheduledTaskAction -Execute 'wscript.exe' -Argument ('//B //nologo "{0}"' -f $vbs)
        $trigger   = New-ScheduledTaskTrigger -Once -At ($now.AddMinutes(1)) -RepetitionInterval (New-TimeSpan -Minutes 1)
        $principal = New-ScheduledTaskPrincipal -UserId ("{0}\{1}" -f $env:USERDOMAIN, $env:USERNAME) -LogonType S4U -RunLevel Highest
        Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Principal $principal `
            -Description 'UGC dev loop 1min silent' -Force | Out-Null
        $rebuilt = $true
    }
    $state = 'Rebuilt'
}

# 4) 停滞处理
$stalled = $ageMin -gt 10
if ($stalled) {
    Start-ScheduledTask -TaskName $taskName
    $line = "## 停滞告警 {0}`n- 心跳年龄：{1:N1} 分钟`n- 动作：已重启 {2}`n" -f $now.ToString('yyyy-MM-dd HH:mm:ss'), $ageMin, $taskName
    Add-Content -Path $alert -Value $line -Encoding UTF8
}

# 5) 状态
$verdict = if ($stalled) { 'STALLED（已尝试重启）' } else { 'OK' }
$body = @"
# UGC 循环状态

更新：$($now.ToString('yyyy-MM-dd HH:mm:ss'))

- 任务：$taskName / $state / 重建=$rebuilt
- 心跳：$([math]::Round($ageMin,1)) 分钟前
- 判定：$verdict
- 守护：Flux-UGCLoopGuard（每 15 分钟）
"@
Set-Content -Path $status -Value $body -Encoding UTF8
