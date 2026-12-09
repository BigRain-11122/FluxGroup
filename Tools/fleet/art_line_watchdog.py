#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""art_line_watchdog.py — 美术产线看门狗（计划任务 every:5m 调用）。
唯一职责：确保 art_line.py --loop 常驻进程活着；死了就隐藏拉起。不改卡、不出图、不抢卡。
让路：machine-state.flag paused 时零动作（尊重 CEO 用机）。
"""
import os, sys, json, subprocess, time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
ART = os.path.join(HERE, 'art_line.py')
LOG = os.path.join(REPO, 'media', 'logs', 'art-line.log')
ERR = os.path.join(REPO, 'media', 'logs', 'art-line.err.log')
PAUSE = os.path.join(os.path.dirname(REPO), '.codely-cli', 'machine-state.flag')
PYW = r'C:\Users\Dasheng\AppData\Local\Programs\Python\Python313\pythonw.exe'
NO_WINDOW = 0x08000000


def alive():
    out = subprocess.run(
        ['powershell', '-NoProfile', '-Command',
         "Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe'\" | "
         "Where-Object { $_.CommandLine -like '*art_line.py*--loop*' } | "
         "Select-Object -ExpandProperty ProcessId"],
        capture_output=True, text=True, timeout=45).stdout
    pids = [x.strip() for x in out.split() if x.strip().isdigit()]
    return pids


def main():
    # 让路
    if os.path.isfile(PAUSE):
        t = open(PAUSE, encoding='utf-8', errors='replace').read().strip().lower()
        if 'paused' in t and not t.startswith('resumed'):
            print('STAND-DOWN (pause flag)')
            return 0
    pids = alive()
    if pids:
        print('ALIVE', pids)
        return 0
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    fh_out = open(LOG, 'a', encoding='utf-8')
    fh_err = open(ERR, 'a', encoding='utf-8')
    fh_out.write('[%s] watchdog relaunch\n' % time.strftime('%Y-%m-%dT%H:%M:%S'))
    fh_out.flush()
    p = subprocess.Popen([PYW, ART, '--loop'], cwd=HERE,
                         stdout=fh_out, stderr=fh_err, creationflags=NO_WINDOW)
    print('RELAUNCHED', p.pid)
    return 0


if __name__ == '__main__':
    sys.exit(main())
