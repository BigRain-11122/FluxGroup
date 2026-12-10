# STONE v12 batch watchdog - config driven, silent, self-healing (ASCII only).
# Reads subsidiaries/cph4/tools/stone_v12_batches.json; relaunches dead runners; disables itself when all batches complete.
$ErrorActionPreference = 'Stop'
$repo = 'K:\Fluxgroup\FluxGroup'
$cfgPath = Join-Path $repo 'subsidiaries\cph4\tools\stone_v12_batches.json'
$log = Join-Path $repo 'subsidiaries\media\mv-album-001-jay\v12\batch-watchdog.log'
$runner = Join-Path $repo 'subsidiaries\cph4\fleet\mv-album-001-original\local-i2v\h3_i2v_album.py'

function Log([string]$s) {
    Add-Content -LiteralPath $log -Value ((Get-Date -Format 'yyyy-MM-dd HH:mm:ss') + ' ' + $s) -Encoding utf8
}

if (-not (Test-Path -LiteralPath $cfgPath)) { Log 'CONFIG MISSING'; exit 1 }
$cfg = Get-Content -LiteralPath $cfgPath -Raw | ConvertFrom-Json
$allDone = $true

foreach ($b in $cfg.batches) {
    if ($b.status -eq 'done') { continue }
    $outDir = Join-Path $repo $b.out
    $missing = @($b.ids | Where-Object { -not (Test-Path -LiteralPath (Join-Path $outDir ($_ + '.mp4'))) })
    if ($missing.Count -eq 0) { Log ('BATCH ' + $b.name + ' COMPLETE'); continue }
    $allDone = $false

    $comfyUp = $false
    try {
        $r = Invoke-WebRequest 'http://127.0.0.1:8188/system_stats' -TimeoutSec 20 -UseBasicParsing
        $comfyUp = ($r.StatusCode -eq 200)
    } catch { $comfyUp = $false }
    if (-not $comfyUp) {
        Log 'COMFYUI DOWN - relaunching hidden'
        $env:PYTHONUNBUFFERED = '1'
        Start-Process -FilePath 'D:\ComfyUI\python_embeded\python.exe' `
            -ArgumentList @('-s','D:\ComfyUI\ComfyUI\main.py','--listen','127.0.0.1','--port','8188','--disable-smart-memory') `
            -WorkingDirectory 'D:\ComfyUI\ComfyUI' -WindowStyle Hidden `
            -RedirectStandardOutput (Join-Path $repo 'subsidiaries\media\mv-album-001-jay\v12\watchdog-comfy.out.log') `
            -RedirectStandardError (Join-Path $repo 'subsidiaries\media\mv-album-001-jay\v12\watchdog-comfy.err.log') | Out-Null
        Start-Sleep -Seconds 45
    }

    $procs = @(Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' OR Name='python.exe'" | Where-Object {
        $_.CommandLine -match 'h3_i2v_album.py' -and
        $_.CommandLine -match ([regex]::Escape([string]$b.manifest)) -and
        $_.CommandLine -notmatch 'pwsh|powershell'
    })
    if ($procs.Count -gt 0) {
        Log ('BATCH ' + $b.name + ' runner alive pid=' + $procs[0].ProcessId + ' missing=' + $missing.Count)
        continue
    }

    Log ('BATCH ' + $b.name + ' runner dead - relaunching, missing=' + $missing.Count)
    $env:PYTHONIOENCODING = 'utf-8'
    $env:PYTHONUNBUFFERED = '1'
    $argList = @($runner,'--repo',$repo,'--lane','bmc','--manifest',[string]$b.manifest,
        '--out',[string]$b.out,'--wf','wf_h3_i2v_768p_int8.json','--width','1344','--height','768',
        '--unet','minimax_h3_fl2va_pruned_int8_convrot.safetensors')
    Start-Process -FilePath 'D:\ComfyUI\python_embeded\pythonw.exe' -ArgumentList $argList `
        -WorkingDirectory $repo -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $repo 'subsidiaries\media\mv-album-001-jay\v12\watchdog-runner.out.log') `
        -RedirectStandardError (Join-Path $repo 'subsidiaries\media\mv-album-001-jay\v12\watchdog-runner.err.log') | Out-Null
    Start-Sleep -Seconds 12
    Log ('BATCH ' + $b.name + ' relaunched')
}

if ($allDone) {
    Log 'ALL ACTIVE BATCHES COMPLETE - disabling watchdog'
    Disable-ScheduledTask -TaskName 'STONE-V12-Batch-Watchdog' -ErrorAction SilentlyContinue | Out-Null
}
