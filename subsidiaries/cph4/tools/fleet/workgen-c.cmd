@echo off
cd /d "K:\Fluxgroup\FluxGroup" || exit /b 1
set PYTHONIOENCODING=utf-8
python subsidiaries\cph4\tools\fleet\workgen.py --root "K:\Fluxgroup\FluxGroup" --node bm-c >> subsidiaries\cph4\fleet\plans\workgen_task.log 2>&1
exit /b 0
