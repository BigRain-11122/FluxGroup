# -*- coding: utf-8 -*-
"""advance · 推进 N 天，并刷新派生与总览（循环用的一条命令）

运行：python tools/advance.py 1
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PY = sys.executable


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    n = sys.argv[1] if len(sys.argv) > 1 else "1"
    # 闭环 S1（2026-12-03）：先用认知核心出"今天"的意图清单（知识日=当前公开日），引擎推进时按自己的抽样消费 ≤1 条。
    # 失败只告警不阻断：居民的意图层不可用时，世界照常推进（behavior-contract §四 降级纪律）。
    try:
        with open(os.path.join(ROOT, "modules", "m-w2-clock", "data", "time.json"), encoding="utf-8-sig") as f:
            today = str(json.load(f).get("day", 0))
        out = os.path.join(ROOT, "modules", "m-p1-resident", "data", "behavior", "agent-%s.json" % today)
        p = subprocess.run([PY, "modules/m-p1-resident/src/cognition/agent_core.py", "intents", "--day", today, "--out", out],
                           cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if p.returncode != 0:
            print("· 意图层不可用，世界照常推进：" + ((p.stdout or "") + (p.stderr or ""))[-200:])
    except Exception as e:
        print("· 意图层不可用，世界照常推进：" + type(e).__name__)
    for cmd in (["modules/m-w2-clock/engine.py", n],
                ["modules/m-p1-resident/cli.py", "derive"],
                ["modules/m-w3-settle/settle.py"],
                ["modules/m-w3-settle/supply.py"],  # S3：算力/能量配额与价格随结算刷新（派生，gitignore）
                ["tools/status.py"]):
        p = subprocess.run([PY] + cmd, cwd=ROOT, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        if p.returncode != 0:
            print(f"✗ {cmd[0]} 失败")
            print((p.stdout or "")[-400:] + (p.stderr or "")[-400:])
            return 1
    print(f"✓ 推进 {n} 天，派生与总览已刷新")
    return 0


if __name__ == "__main__":
    sys.exit(main())
