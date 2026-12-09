@echo off
chcp 65001 >nul
cd /d "%~dp0"
python tools\loop_watchdog.py >> .state\loop-guard.log 2>&1
