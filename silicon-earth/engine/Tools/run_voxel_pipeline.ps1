# VoxelForge 一键生产流水线
# 用法: powershell -ExecutionPolicy Bypass -File run_voxel_pipeline.ps1 [-Log <日志路径>]
# 单一入口：建模 -> Mesh/Material/Prefab -> URP 预览 -> 质量闸 -> 负控自测 -> manifest。
# 退出码：0=全绿（PASS），非 0=任一闸门红（看 manifest 与日志）。
param(
    [string]$Log = 'D:\FluxGroup-store\voxelforge-pipeline.log',
    [int]$WaitSeconds = 180,
    [switch]$WithTests
)

$ErrorActionPreference = 'Stop'
$env:VOXELFORGE_PIPELINE = '1'
$exe  = 'D:\Tuanjie\Editors\2022.3.61t15\Editor\Tuanjie.exe'
$root = 'D:\FluxGroup\silicon-earth\engine'
$manifest = Join-Path $root 'Assets\VoxelForge\Baked\workshop_manifest.json'

# 记录旧 manifest 时间，用它判断本轮是否真的写完（包装层退出码不可信）。
$oldStamp = if (Test-Path $manifest) { (Get-Item $manifest).LastWriteTimeUtc } else { [DateTime]::MinValue }
if (Test-Path $Log) { Remove-Item $Log -Force }

Write-Host "[VoxelForge] pipeline start; log=$Log"

# 无头团结必须用 -force-d3d11，不能 -nographics（NullGfxDevice 不编译 compute kernel）。
& $exe -batchmode -force-d3d11 -quit -projectPath $root `
    -executeMethod VoxelForgeCompileProbe.Run -logFile $Log

# 包装层可能在编辑器进程未脱离时就返回；以 manifest 的 mtime 变化为唯一「本轮完成」信号。
$deadline = (Get-Date).AddSeconds($WaitSeconds)
$fresh = $false
while ((Get-Date) -lt $deadline) {
    if (Test-Path $manifest) {
        $stamp = (Get-Item $manifest).LastWriteTimeUtc
        if ($stamp -gt $oldStamp) {
            $logDone = (Select-String -Path $Log -Pattern 'Exiting batchmode successfully' -ErrorAction SilentlyContinue)
            if ($logDone) { $fresh = $true; break }
        }
    }
    Start-Sleep -Seconds 2
}

if (-not $fresh) {
    Write-Error "[VoxelForge] 本轮 manifest 未更新，流水线未完成：看日志 $Log"
    exit 2
}
$text = Get-Content $manifest -Raw -Encoding UTF8
if ($text -notmatch '"verdict"\s*:\s*"PASS"') {
    Write-Error "[VoxelForge] FAIL — 见 $manifest 与 $Log"
    exit 1
}
Write-Host "[VoxelForge] PASS — manifest=$manifest"

if ($WithTests) {
    $testLog = $Log -replace '\.log$', '-tests.log'
    Write-Host "[VoxelForge] running EditMode tests; log=$testLog"
    $env:VOXELFORGE_PIPELINE = '0'
    & $exe -batchmode -force-d3d11 -projectPath $root `
        -executeMethod 'VoxelForge.Tests.VoxelForgeTestRunner.Run' -logFile $testLog
    $testDeadline = (Get-Date).AddSeconds($WaitSeconds)
    while ((Get-Date) -lt $testDeadline) {
        if (Test-Path $testLog) {
            if (Select-String -Path $testLog -Pattern 'RunFinished passed=' -ErrorAction SilentlyContinue) { break }
        }
        Start-Sleep -Seconds 2
    }
    $line = Select-String -Path $testLog -Pattern 'RunFinished passed=' -ErrorAction SilentlyContinue | Select-Object -Last 1
    if ($line -and $line.Line -match 'passed=(\d+) failed=(\d+)') {
        $failed = [int]$Matches[2]
        if ($failed -gt 0) {
            Write-Error "[VoxelForge] tests FAILED ($failed); 见 $testLog"
            exit 1
        }
        Write-Host "[VoxelForge] tests OK — $($line.Line.Trim())"
    } else {
        Write-Error "[VoxelForge] tests 未完成; 见 $testLog"
        exit 1
    }
}
exit 0
