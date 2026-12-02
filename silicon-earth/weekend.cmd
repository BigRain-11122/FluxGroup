@echo off
chcp 65001 >nul
cd /d D:\FluxGroup\silicon-earth
:loop
if exist .state\STOP goto end
python tools\supervisor.py >> .state\weekend.log 2>&1
python tools\autoloop.py --once >> .state\weekend.log 2>&1
timeout /t 600 /nobreak >nul
goto loop
:end
