# STONE v12 i2v watchdog - self-healing hidden task body (ASCII only by fleet law).
# Checks ComfyUI 8188 and the cloudkf i2v runner every 10 minutes.
# Relaunches either if dead; disables itself when all 8 clips exist.
$ErrorActionPreference = 'Stop'
$repo = 'K:\Fluxgroup\FluxGroup'
$outDir = Join-Path $repo 'subsidiaries\media\mv-album-001-jay\v12\clips-cloudkf'
$log = Join-Path $repo 'subsidiaries\media\mv-album-001-jay\v12\i2v-watchdog.log'
$ids = @('V12_S1_SING','V12_S2_SING','V12_S3_SING','V12_S4_SING','V12_GAZE_HIM','V12_GAZE_STELE','V12_TOUCH','V12_WIDE')

function Log([string]$s) {
    $line = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss') + ' ' + $s
    Add-Content -LiteralPath $log -Value $line -Encoding utf8
}

$missing = @($ids | Where-Object { -not (Test-Path -LiteralPath (Join-Path $outDir ($_ + '.mp4'))) })
if ($missing.Count -eq 0) {
    Log 'ALL 8 CLIPS PRESENT - disabling watchdog'
    Disable-ScheduledTask -Name 'STONE-V12-I2V-Watchdog' -ErrorAction SilentlyContinue | Out-Null
    exit 0
}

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
    $_.CommandLine -match 'manifest-cloudkf-v1' -and
    $_.CommandLine -notmatch 'pwsh|powershell'
})
if ($procs.Count -gt 0) {
    Log ('RUNNER ALIVE pid=' + ($procs[0].ProcessId) + ' missing=' + $missing.Count)
    exit 0
}

Log ('RUNNER DEAD - relaunching, missing=' + $missing.Count)
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONUNBUFFERED = '1'
$runner = Join-Path $repo 'subsidiaries\cph4\fleet\mv-album-001-original\local-i2v\h3_i2v_album.py'
$argList = @($runner,'--repo',$repo,'--lane','bmc',
    '--manifest','subsidiaries/media/mv-album-001-jay/v12/manifest-cloudkf-v1.json',
    '--out','subsidiaries/media/mv-album-001-jay/v12/clips-cloudkf',
    '--wf','wf_h3_i2v_768p_int8.json','--width','1344','--height','768',
    '--unet','minimax_h3_fl2va_pruned_int8_convrot.safetensors')
Start-Process -FilePath 'D:\ComfyUI\python_embeded\pythonw.exe' -ArgumentList $argList `
    -WorkingDirectory $repo -WindowStyle Hidden `
    -RedirectStandardOutput (Join-Path $repo 'subsidiaries\media\mv-album-001-jay\v12\watchdog-runner.out.log') `
    -RedirectStandardError (Join-Path $repo 'subsidiaries\media\mv-album-001-jay\v12\watchdog-runner.err.log') | Out-Null
Start-Sleep -Seconds 12
Log 'RUNNER RELAUNCHED'
