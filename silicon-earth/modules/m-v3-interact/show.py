# -*- coding: utf-8 -*-
"""m-v3-interact · 点开一个人（薄壳）

实现在 m-p1-resident/src/agent.py——同一个入口，不在两处各写一份。
用法：
  python modules/m-v3-interact/show.py P0101
  python modules/m-v3-interact/show.py --list [N]
  python modules/m-v3-interact/show.py --stats
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "modules", "m-p1-resident", "src"))

import agent  # noqa: E402


def main():
    return agent.main()


if __name__ == "__main__":
    sys.exit(main())
