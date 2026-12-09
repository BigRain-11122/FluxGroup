# -*- coding: utf-8 -*-
"""daily_cycle · 一天一轮：推进 → 派生/结算/总览 → 日报落盘 → 人物页刷新

运行：python tools/daily_cycle.py
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PY = sys.executable

STEPS = (["tools/advance.py", "1"],
         ["tools/daily.py"],
         ["modules/m-v3-interact/build_people.py"])


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    for cmd in STEPS:
        p = subprocess.run([PY] + cmd, cwd=ROOT, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        if p.returncode != 0:
            print(f"✗ {cmd[0]} 失败")
            print(((p.stdout or "") + (p.stderr or ""))[-400:])
            return 1
        last = (p.stdout or "").strip().splitlines()
        if last:
            print("  " + last[-1])
    print("✓ 今天过完了")
    return 0


if __name__ == "__main__":
    sys.exit(main())
