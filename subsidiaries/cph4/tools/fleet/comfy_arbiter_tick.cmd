@echo off
REM ComfyUI single-card submit arbiter tick (silent, U060 pattern).
REM Called every 1 minute by FluxGroup-ComfyArbiter scheduled task.
set PYTHONIOENCODING=utf-8
set PY=C:\Users\Dasheng\AppData\Local\Programs\Python\Python313\python.exe
set SCRIPT=K:\Fluxgroup\FluxGroup\subsidiaries\cph4\tools\fleet\comfy_arbiter.py
"%PY%" "%SCRIPT%" --tick >> "K:\Fluxgroup\FluxGroup\subsidiaries\media\logs\comfy-arbiter.log" 2>&1
exit /b %ERRORLEVEL%
