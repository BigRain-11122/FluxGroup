# -*- coding: utf-8 -*-
"""m-p1-resident.census · 推进世界直到记忆覆盖率达到门槛

覆盖率低的原因是「很多人还没被事件点名」，不是数据坏了；
所以这里只推进时间，不伪造记忆。用法：python cli.py grow [--target 30] [--max-days 400]
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import paths  # noqa: E402
from census import coverage  # noqa: E402


def run(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    target = 30.0
    if "--target" in argv:
        target = float(argv[argv.index("--target") + 1])
    max_days = 400
    if "--max-days" in argv:
        max_days = int(argv[argv.index("--max-days") + 1])

    ok = coverage.run(["--min", str(target)]) == 0
    if ok:
        print("已经达标")
        return 0

    spent = 0
    advance = os.path.join(paths.ROOT, "tools", "advance.py")
    while spent < max_days:
        step = min(100, max_days - spent)
        p = subprocess.run([sys.executable, advance, str(step)], cwd=paths.ROOT,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if p.returncode != 0:
            print("✗ 推进失败\n" + (p.stdout or "")[-300:])
            return 1
        spent += step
        ok = coverage.run(["--min", str(target)]) == 0
        print(f"推进 {spent} 天")
        if ok:
            return 0
    print(f"✗ 推进 {max_days} 天后仍未达标（目标 {target:.0f}%）")
    return 1
