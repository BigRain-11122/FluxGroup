@echo off
rem cangku radar daily sweep - hidden chain via InvisibleRunner (caller supplies hiding)
set PYTHONIOENCODING=utf-8
"C:\Users\Dasheng\AppData\Local\Programs\Python\Python313\python.exe" "K:\Fluxgroup\FluxGroup\Tools\cangku_radar.py" >> "K:\Fluxgroup\FluxGroup\cangku\logs\radar-cron.out.txt" 2>&1
