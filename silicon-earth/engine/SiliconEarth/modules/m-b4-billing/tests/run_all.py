# -*- coding: utf-8 -*-
"""m-b4-billing 验收总入口（module.json 的 verify 指向这里，一条命令跑完三道闸）。

  python modules/m-b4-billing/tests/run_all.py      # 全绿 rc=0
"""
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SUITES = ("test_ledger.py", "test_order_entry.py", "test_pricing.py")

rc_all = 0
for name in SUITES:
    print("\n== %s ==" % name)
    p = subprocess.run([sys.executable, os.path.join(HERE, name)])
    rc_all = rc_all or p.returncode

print("\n== 结论：%s ==" % ("全部通过" if rc_all == 0 else "有失败"))
sys.exit(rc_all)
