# 收口脚本：闸门 → 提交 → 推送，一条命令（消灭「切错目录 / 变量名写错」这类手敲事故）
#   powershell -ExecutionPolicy Bypass -File E:\Flux\world\ugc\tools\closeout.ps1 -Message "feat(x): ..." [-NoCheckpoint] [-NoPush]
param(
  [Parameter(Mandatory = $true)][string]$Message,
  [switch]$NoCheckpoint,
  [switch]$NoPush
)
$ErrorActionPreference = 'Continue'
$REPO = 'E:\Flux'; $UGC = "$REPO\world\ugc"
if (-not $NoCheckpoint) {
  Push-Location $UGC
  node tools/checkpoint.mjs
  $ok = ($LASTEXITCODE -eq 0)
  Pop-Location
  if (-not $ok) { Write-Host "[closeout] 闸门未过，不提交" -ForegroundColor Red; exit 1 }
}
Set-Location $REPO
git add -A world/ugc README.md .gitignore 2>&1 | Select-Object -Last 2
git diff --cached --quiet
if ($LASTEXITCODE -eq 0) { "没有可提交的改动" }
else {
  git commit -q -m $Message
  if ($LASTEXITCODE -ne 0) { Write-Host "[closeout] 提交失败" -ForegroundColor Red; exit 1 }
  "已提交：" + (git log -1 --format="%h %s")
  if (-not $NoPush) {
    git push origin main:codex/ugc-import 2>&1 | Select-Object -Last 1
    "推送退出码 $LASTEXITCODE"
  }
}
git status --short --branch | Select-Object -First 3
