# -*- coding: utf-8 -*-
<#
clone_compile_check · 「新机 clone 能不能编」的唯一真判据（2026-12-10）

为什么必须用它：主树有 Library 缓存 + gitignore 里的归档/外部素材，编辑器在主树上
永远是绿的；只有「只含 tracked 文件的干净检出 + 无 Library 冷启动」才能暴露
  · tracked 代码引用了被 gitignore 的模块（本仓实锚：VoxelForgeCompileProbe）
  · tracked 预制体是 Variant 但父预制体没入库（本仓实锚：Hero_Toon）
这类问题。

用法：
  powershell -ExecutionPolicy Bypass -File silicon-earth/tools/clone_compile_check.ps1
  ... -Ref <commit> -Keep            # 保留工作树便于人工看
判据：errorCS=0 且 missingPrefab=0 且 exitcode=0 → rc=0；否则 rc=1 并给日志绝对路径。
#>
param(
  [string]$Ref = 'HEAD',
  [string]$Editor = 'D:\Tuanjie\Editors\2022.3.62t19\Editor\Tuanjie.exe',
  [string]$WorkRoot = 'D:\FluxGroup-store\tmp',
  [int]$TimeoutSeconds = 1800,
  [switch]$Keep
)

$ErrorActionPreference = 'Stop'
$repo = (git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if (-not $repo) { Write-Error '不在 git 仓库内'; exit 2 }
if (-not (Test-Path $Editor)) { Write-Error "编辑器不存在：$Editor"; exit 2 }

$sha = (git -C $repo rev-parse --short $Ref).Trim()
$wt = Join-Path $WorkRoot ("clone-check-" + $sha)
if (Test-Path $wt) { git -C $repo worktree remove --force $wt 2>$null; if (Test-Path $wt) { Remove-Item -Recurse -Force $wt } }
New-Item -ItemType Directory -Force -Path $WorkRoot | Out-Null
git -C $repo worktree add --detach $wt $sha | Out-Null

$proj = Join-Path $wt 'silicon-earth\engine'
if (-not (Test-Path $proj)) { Write-Error "工作树里没有 engine：$proj"; exit 2 }
$log = Join-Path $wt 'clone-import.log'
if (Test-Path (Join-Path $proj 'Library')) { Remove-Item -Recurse -Force (Join-Path $proj 'Library') }

$p = Start-Process -FilePath $Editor -ArgumentList @('-batchmode','-quit','-projectPath',$proj,'-logFile',$log) -PassThru -WindowStyle Hidden
[void]$p.WaitForExit($TimeoutSeconds * 1000)
$exited = $p.HasExited
if ($exited) { $p.Refresh(); $code = $p.ExitCode } else { $code = -1; Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }

$errCS = 0; $miss = 0; $tundra = 0
if (Test-Path $log) {
  $errCS  = (Select-String -Path $log -Pattern 'error CS' -ErrorAction SilentlyContinue | Measure-Object).Count
  $miss   = (Select-String -Path $log -Pattern 'Missing Prefab|Variant problem' -ErrorAction SilentlyContinue | Measure-Object).Count
  $tundra = (Select-String -Path $log -Pattern 'Tundra build success|Build succeeded' -ErrorAction SilentlyContinue | Measure-Object).Count
}

$rc = if ($exited -and $code -eq 0 -and $errCS -eq 0 -and $miss -eq 0) { 0 } else { 1 }
$receipt = [ordered]@{
  ref = $sha; worktree = $wt; log = $log; editor = $Editor
  exitcode = $code; exited = $exited; error_cs = $errCS; missing_prefab = $miss
  tundra_success = $tundra; rc = $rc; checked_at_utc = (Get-Date).ToUniversalTime().ToString('o')
}
$receiptPath = Join-Path $WorkRoot ("clone-check-" + $sha + ".receipt.json")
$receipt | ConvertTo-Json -Depth 5 | Out-File -FilePath $receiptPath -Encoding UTF8

"[clone-check] ref=$sha rc=$rc errorCS=$errCS missingPrefab=$miss exitcode=$code"
"[clone-check] log=$log"
"[clone-check] receipt=$receiptPath"

if (-not $Keep) { git -C $repo worktree remove --force $wt 2>$null }
exit $rc
