# -*- coding: utf-8 -*-
"""m-b4-billing 的命令行壳：把参数交给 src/ledger.py（实现只留一份）。

python modules/m-b4-billing/billing.py init | order --file X | report | verify
"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "src"))

import ledger  # noqa: E402

if __name__ == "__main__":
    sys.exit(ledger.main(sys.argv[1:]))
