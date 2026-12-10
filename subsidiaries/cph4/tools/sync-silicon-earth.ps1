# -*- coding: utf-8 -*-
# subsidiaries/cph4/tools/sync-silicon-earth.ps1 —— 硅基宇宙工程一键同步（2026-12-09 立）
#
# 用途：把本机 D:\FluxGroup（硅基宇宙 = 主仓 FluxGroup 的 silicon-earth/ 部分）与远端对齐，
#       并对齐后立刻跑世界闸，给你一行结论。
# 用法（唯一需要记的一条）：
#   powershell -ExecutionPolicy Bypass -File D:\FluxGroup\subsidiaries\cph4\tools\sync-silicon-earth.ps1
# 可选：
#   ... -Push      同步后把本地提交推上去（默认不推，只提示）
#   ... -Root X    换仓根（默认 D:\FluxGroup）
#
# 纪律：只做 fast-forward。本地有独有提交时拒绝自动合并，先把选择权交回人手里。

param(
    [string]$Root = "D:\FluxGroup",
    [switch]$Push
)

$ErrorActionPreference = "Stop"
function Step($m) { Write-Host ("== " + $m) }
function Git { param([Parameter(ValueFromRemainingArguments=$true)]$a) & git -C $Root @a }

if (-not (Test-Path (Join-Path $Root ".git"))) { Write-Host "不是 git 仓：$Root"; exit 2 }

Step "取远端"
& git -C $Root fetch --all --prune --quiet
if ($LASTEXITCODE -ne 0) { Write-Host "fetch 失败（网络或凭据）"; exit 2 }

$branch = (Git rev-parse --abbrev-ref HEAD).Trim()
$counts = (Git rev-list --left-right --count ("origin/{0}...HEAD" -f $branch)) -split "\s+"
$behind = [int]$counts[0]; $ahead = [int]$counts[1]
Write-Host ("   分支 {0}｜远端独有 {1}｜本地独有 {2}" -f $branch, $behind, $ahead)

if ($ahead -gt 0 -and $behind -gt 0) {
    Write-Host "!! 本地与远端已分叉：请先决定合并方式（rebase / merge），脚本不替你选"
    exit 2
}
if ($behind -gt 0) {
    Step "快进合并 $behind 个提交"
    & git -C $Root merge --ff-only ("origin/{0}" -f $branch)
    if ($LASTEXITCODE -ne 0) { Write-Host "快进失败"; exit 2 }
} else {
    Write-Host "   已是最新，无需合并"
}

if ($ahead -gt 0) {
    if ($Push) {
        Step "推本地 $ahead 个提交"
        & git -C $Root push origin ("HEAD:{0}" -f $branch)
        if ($LASTEXITCODE -ne 0) { Write-Host "推送失败"; exit 2 }
    } else {
        Write-Host ("   注意：本地有 {0} 个提交未推（加 -Push 可推）" -f $ahead)
    }
}

$dirty = (git -C $Root status --porcelain | Measure-Object).Count
Write-Host ("   工作区脏件 {0}" -f $dirty)

Step "跑世界闸"
$gates = @(
    "silicon-earth\tools\module_map.py --check",
    "silicon-earth\tools\slices.py --check",
    "silicon-earth\tools\plan_check.py",
    "silicon-earth\tools\world_health.py --check"
)
$bad = 0
foreach ($g in $gates) {
    $p = $g.Split(" ")
    $out = & python (Join-Path $Root $p[0]) $p[1..($p.Length-1)] 2>&1
    if ($LASTEXITCODE -ne 0) { $bad++; Write-Host ("   ✗ " + ($g -replace "\\","/")) ; Write-Host ("     " + ($out -join " | ")) }
    else { Write-Host ("   ✓ " + ($g -replace "\\","/")) }
}

Write-Host ""
if ($bad -eq 0) {
    Write-Host ("SYNC OK｜{0}｜{1}｜脏件 {2}" -f $branch, (Git rev-parse --short HEAD).Trim(), $dirty)
    exit 0
} else {
    Write-Host ("SYNC FAIL｜{0} 道闸未过" -f $bad)
    exit 2
}
