# -*- coding: utf-8 -*-
"""daily · 把今天的日报落盘到 REPORTS/DAILY/（循环用）

运行：python tools/daily.py
"""
import io
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PY = sys.executable
OUT = os.path.join(ROOT, "REPORTS", "DAILY")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = subprocess.run([PY, "modules/m-b1-output/make.py"], cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    line = (p.stdout or "").strip()
    if p.returncode != 0 or not line:
        print("✗ 日报生成失败")
        return 1
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, time.strftime("%Y%m%d") + ".md")
    with io.open(path, "w", encoding="utf-8") as f:
        f.write(f"# {time.strftime('%Y-%m-%d')}\n\n{line}\n")
    print(f"✓ 已落盘 {path}\n  {line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
