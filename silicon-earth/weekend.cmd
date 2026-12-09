@echo off
chcp 65001 >nul
rem 2026-12-03：路径从脚本自身位置推导，地基搬家不坏（CEO 令：路径自己搞定）
cd /d "%~dp0"
:loop
if exist .state\STOP goto end
python tools\supervisor.py >> .state\weekend.log 2>&1
rem 2026-12-05 CEO 令「每 10 分钟一轮，按计划队列执行」：plan_loop 每轮最多跑 2 条到期的确定性任务
python tools\plan_loop.py --once >> .state\plan-loop-stdout.log 2>&1
python tools\autoloop.py --once >> .state\weekend.log 2>&1
python tools\review.py >> .state\review-stdout.log 2>&1
python tools\intake_watch.py --quiet >> .state\intake-stdout.log 2>&1
python tools\cognition_sync.py --quiet >> .state\cognition-stdout.log 2>&1
timeout /t 600 /nobreak >nul
goto loop
:end
