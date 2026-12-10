# SILICONVERSE 一键自检（2026-12-08）。各机开工/合并前先跑。
# 闸：IP 版权 + 模块健康（硬，失败即 rc=1）；居民智能体全量闸（软，失败报警告但不改 rc）。
$ErrorActionPreference='Continue'
$e=$PSScriptRoot
$bad=$false

Write-Host '== IP ORIGINALITY =='
python (Join-Path $e 'subsidiaries\cph4\tools\check_ip_originality.py')
$ip=$LASTEXITCODE
if($ip -ne 0){ $bad=$true }

Write-Host '== CLEAN BUILD (POLYGON/commercial isolation) =='
python (Join-Path $e 'subsidiaries\cph4\tools\verify_clean_build.py')
$cb=$LASTEXITCODE
if($cb -ne 0){ $bad=$true }

Write-Host '== MODULE HEALTH =='
python (Join-Path $e 'subsidiaries\cph4\tools\engine_module_health.py')
$mh=$LASTEXITCODE
if($mh -ne 0){ $bad=$true }

Write-Host '== RESIDENT AGENT (m-p1-resident run_all, advisory) =='
$ra = Join-Path $e '..\modules\m-p1-resident\tests\run_all.py'
if(Test-Path -LiteralPath $ra){
  Push-Location (Join-Path $e '..')
  python $ra 2>&1 | Select-Object -Last 16
  $rrc=$LASTEXITCODE
  Pop-Location
  Write-Host ('RESIDENT_RC='+$rrc)
  if($rrc -ne 0){ Write-Host 'WARN: resident run_all failed (advisory; check data dir)' }
} else { Write-Host 'WARN: resident run_all.py missing' }

Write-Host ('IP_RC='+$ip+' CLEAN_RC='+$cb+' MODULE_RC='+$mh)
if($bad){ Write-Host 'CHECKS=FAIL'; exit 1 } else { Write-Host 'CHECKS=PASS'; exit 0 }
