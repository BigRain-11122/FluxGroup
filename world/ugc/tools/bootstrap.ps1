# 开工脚本：一屏定位（每次会话开工第一件事）
#   powershell -ExecutionPolicy Bypass -File E:\Flux\world\ugc\tools\bootstrap.ps1 [-Fetch]
# -Fetch 会 git fetch --prune（经代理可能要几分钟；默认跳过，只看本地已知的远端状态）
param([switch]$Fetch)
$ErrorActionPreference = 'Continue'
$REPO = 'E:\Flux'; $UGC = "$REPO\world\ugc"
function Head($t) { Write-Host "`n== $t" -ForegroundColor Cyan }   # 不能叫 H：那是 Get-History 的内置别名
Head "时间"; (Get-Date -Format 'yyyy-MM-dd HH:mm:ss dddd')
Head "仓库"
Push-Location $REPO
if ($Fetch) { git fetch origin --prune 2>&1 | Select-Object -Last 3 | ForEach-Object { "  $_" } }
git status --short --branch | Select-Object -First 6 | ForEach-Object { "  $_" }
git for-each-ref --sort=-committerdate --format="  %(committerdate:short) %(refname:short)  %(subject)" refs/remotes/origin | Select-Object -First 8 | ForEach-Object { if ($_.Length -gt 110) { $_.Substring(0,110) } else { $_ } }
Pop-Location
Head "续跑卡"
Push-Location $UGC
node tools/resume.mjs 2>&1 | Select-Object -Last 1 | ForEach-Object { "  $_" }
$q = Get-Content work\loop\QUEUE.md -Encoding UTF8
foreach ($s in 'doing','todo','partial','parked') { $n = ($q | Select-String -Pattern ("\| " + $s + " \|")).Count; "  {0,-7} {1}" -f $s, $n }
$q | Select-String -Pattern '^\| M\d+ \|[^|]*\|[^|]*\| doing \|' | Select-Object -First 6 | ForEach-Object { "  在做  " + $_.Line.Substring(0, [Math]::Min(90, $_.Line.Length)) }
Head "规划（work/plan/PLAN-v1.md）"
Select-String -Path work\plan\PLAN-v1.md -Pattern '^\| [ABCD] \| ' | Select-Object -First 4 | ForEach-Object { "  " + $_.Line.Substring(0, [Math]::Min(100, $_.Line.Length)) }
Head "实验清单与跑器"
node -e "const q=require('./work/sd-lab/queue.json');const t=q.experiments.filter(e=>e.status==='todo').length;console.log('  待跑 '+t+' 项 / 共 '+q.experiments.length+' 项')"
Get-Content work\sd-lab\runner.log -Tail 3 -Encoding UTF8 | ForEach-Object { "  $_" }
$i = Get-ScheduledTaskInfo -TaskName 'Flux-SDLabRunner' -ErrorAction SilentlyContinue
if ($i) { "  跑器任务：上次 {0} 结果码 {1}" -f $i.LastRunTime, $i.LastTaskResult }
Get-ScheduledTask -TaskName 'Flux-UGC*' -ErrorAction SilentlyContinue | ForEach-Object { "  {0}  {1}" -f $_.TaskName, $_.State }
Head "团结引擎"
$s = (tuanjie.exe status 2>&1 | Out-String)
if ($s -match 'No Codely Bridge instance') { "  没有桥接实例（编辑器未开）" } else { ($s -split "`n" | Select-Object -First 5) -join "`n" }
Head "显存 / 内存"
nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader | ForEach-Object { "  显存已用/总量 MB: $_" }
"  空闲内存 GB: {0:N1}" -f ((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB)
Pop-Location
Write-Host "`n下一步：按 PLAN-v1 关键路径 A1→A2→B1→B2→B5；收口用 tools/closeout.ps1" -ForegroundColor Yellow
