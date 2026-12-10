@echo off
rem bm-c 渲染自愈：ComfyUI 假死重启 + 批中断续烧（见 subsidiaries\cph4\tools\fleet\comfy_guard.py 头注）
cd /d K:\Fluxgroup\FluxGroup
set PYTHONUNBUFFERED=1
set PYTHONIOENCODING=utf-8
if not exist subsidiaries\media\logs mkdir subsidiaries\media\logs
python subsidiaries\cph4\tools\fleet\comfy_guard.py >> subsidiaries\media\logs\comfy-guard.out.txt 2>&1