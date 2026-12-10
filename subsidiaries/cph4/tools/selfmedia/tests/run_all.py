# -*- coding: utf-8 -*-
"""run_all.py - 跑全套 MV 引擎回归测试；任一失败则退出码 1。用法：python subsidiaries/cph4/tools/selfsubsidiaries/media/tests/run_all.py"""
import glob, os, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
tests = sorted(glob.glob(os.path.join(here, "test_*.py")))
bad = []
for t in tests:
    r = subprocess.run([sys.executable, t])
    print("%-22s %s" % (os.path.basename(t), "PASS" if r.returncode == 0 else "FAIL(%d)" % r.returncode), flush=True)
    if r.returncode != 0:
        bad.append(os.path.basename(t))
print("ALL PASS (%d)" % len(tests) if not bad else "FAILED: " + ", ".join(bad))
sys.exit(1 if bad else 0)
