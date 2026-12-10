# 每日结构体检（静默，无窗口）
# 内容：条线自洽 + 子仓未推送/伪远程 + .git 体积
$ErrorActionPreference = 'Continue'
Set-Location 'D:\FluxGroup'
$log = 'subsidiaries\cph4\fleet\STRUCTURE-CHECK.md'
$stamp = Get-Date -Format 'yyyy-MM-dd HH:mm'
$lines = @("# 结构体检 $stamp", "")

function Add-Block($title, $cmd) {
  $script:lines += "## $title"
  $script:lines += '```'
  $out = & powershell -NoProfile -Command $cmd 2>&1
  $script:lines += ($out | ForEach-Object { "$_" })
  $script:lines += '```'
  $script:lines += ""
}

Add-Block '条线自洽（lines_check）' 'python subsidiaries/cph4/tools/fleet/lines_check.py'
Add-Block '正典时效与教训落点（canon_check）' 'python subsidiaries/cph4/tools/fleet/canon_check.py'
Add-Block '增量体检（未登记仓/周增体积/文档失效）' 'python subsidiaries/cph4/tools/fleet/increment_probe.py --days 7 --write'
Add-Block '子仓（subrepo_probe）' 'python subsidiaries/cph4/tools/fleet/subrepo_probe.py'
Add-Block '.git 体积' 'git count-objects -vH | Select-String "count:|size:|in-pack:|garbage:"'

Set-Content -LiteralPath $log -Value $lines -Encoding UTF8
