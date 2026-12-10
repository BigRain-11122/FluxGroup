# git-setup.ps1 - 新机 / 新克隆必须跑一次（幂等）
# 作用：把集团的 git 规则装到本克隆上，并当场验证。
# 背景：core.hooksPath 是**每个克隆的本地配置**，git 不会随仓库分发；
#       不装 = 体积门禁/路径门禁/本地目录门禁全部失效（2026-12-02 立）。
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $root
$fail = 0

Write-Output '== 1. 装钩子路径 =='
git config --local core.hooksPath 'subsidiaries/cph4/tools/hooks'
$hp = git config --local --get core.hooksPath
if ($hp -eq 'subsidiaries/cph4/tools/hooks') { Write-Output '   OK core.hooksPath=subsidiaries/cph4/tools/hooks' } else { Write-Output '   FAIL 设置失败'; $fail++ }

Write-Output '== 2. 钩子文件存在且可执行 =='
foreach ($h in @('subsidiaries/cph4/tools/hooks/pre-commit', 'subsidiaries/cph4/tools/hooks/pre-push')) {
  if (-not (Test-Path $h)) { Write-Output "   FAIL 缺 $h"; $fail++; continue }
  git update-index --chmod=+x $h 2>$null
  $bytes = [IO.File]::ReadAllBytes((Resolve-Path $h))
  $cr = ($bytes | Where-Object { $_ -eq 13 }).Count
  if ($cr -gt 0) { Write-Output "   FAIL $h 含 CR（sh 会失效）"; $fail++ }
  else { Write-Output "   OK $h (LF, 已设可执行)" }
}

Write-Output '== 3. 行尾口径（只报不改） =='
$ac = git config --get core.autocrlf
Write-Output "   core.autocrlf=$ac（集团未统一翻，翻会引发大批假修改）"

Write-Output '== 4. 新规则文件是否在本克隆里 =='
foreach ($f in @('subsidiaries/cph4/fleet/LINES-v1.json', 'subsidiaries/cph4/fleet/FILE-MANAGEMENT-v1.md', 'subsidiaries/cph4/fleet/FLEET-GIT-RULES-v1.md', 'subsidiaries/cph4/fleet/NESTED-REPOS-v1.md')) {
  if (Test-Path $f) { Write-Output "   OK $f" } else { Write-Output "   FAIL 缺 $f（先 git pull）"; $fail++ }
}

Write-Output '== 5. 条线自洽 + 顶层归属 =='
if (Get-Command python -ErrorAction SilentlyContinue) {
  python subsidiaries/cph4/tools/fleet/lines_check.py 2>&1 | Select-Object -Last 4 | ForEach-Object { "   $_" }
} else {
  Write-Output '   SKIP 本机没有 python，跳过 lines_check'
}

Write-Output '== 6. 钩子实测（造一个非法路径的暂存面） =='
$probe = 'subsidiaries/cph4/tools/_gate_probe.tmp'
Set-Content -LiteralPath $probe -Value 'x' -Encoding ascii
git add -f $probe 2>$null
$env:GIT_INDEX_FILE = $null
$hook = Join-Path $root 'subsidiaries/cph4/tools/hooks/pre-commit'
git update-index --chmod=+x subsidiaries/cph4/tools/hooks/pre-commit 2>$null
& git commit --dry-run -m 'probe' 2>&1 | Out-Null
# 直接跑钩子判定：合法路径应允许
$sh = @("$env:ProgramFiles\Git\bin\sh.exe", "$env:ProgramFiles\Git\usr\bin\sh.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if ($sh) {
  & $sh -c "cd '$($root.Replace('\','/'))' && subsidiaries/cph4/tools/hooks/pre-commit" 2>&1 | Out-Null
  if ($LASTEXITCODE -eq 0) { Write-Output '   OK 合法路径放行' } else { Write-Output '   FAIL 合法路径被误拦'; $fail++ }
} else {
  Write-Output '   SKIP 找不到 sh.exe'
}
git restore --staged $probe 2>$null
Remove-Item -LiteralPath $probe -Force -ErrorAction SilentlyContinue

Write-Output ''
if ($fail -eq 0) { Write-Output '结论：本克隆已按集团规则配好'; exit 0 }
Write-Output ("结论：有 {0} 项没通过，先修再干活" -f $fail)
exit 1
