# -*- coding: utf-8 -*-
"""agent_eval_report · 居民智能评测日报（写 REPORTS/AGENT-EVAL.json，供自动循环每天跑、复盘器看趋势）。
用法：python tools/agent_eval_report.py            rc=0
      python tools/agent_eval_report.py --check    只读现有报告并打印一行摘要（validate 用）"""
import importlib.util
import json
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
CORE = os.path.join(ROOT, "modules", "m-p1-resident", "src", "cognition", "agent_core.py")
OUT = os.path.join(ROOT, "REPORTS", "AGENT-EVAL.json")

if "--check" in sys.argv:
    if not os.path.exists(OUT):
        print("✗ 无评测报告 " + OUT)
        sys.exit(1)
    d = json.load(open(OUT, encoding="utf-8"))
    print("居民智能评测 第%s天 抽样%d 熵%.2f 目标率%.0f%% 适应率%.0f%%" % (d["day"], d["sample"], d["entropy_bits"], 100 * d["goal_rate"], 100 * (d["adaptation_rate_vs_energy_rich"] or 0)))
    sys.exit(0)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
r = subprocess.run([sys.executable, CORE, "evaluate", "--sample", "1000", "--json", OUT], capture_output=True, text=True, encoding="utf-8", errors="replace")
if r.returncode != 0:
    print("✗ 评测失败 " + (r.stderr or r.stdout)[-300:])
    sys.exit(1)
d = json.load(open(OUT, encoding="utf-8"))
print("✓ 居民智能评测已落 %s：第%s天 抽样%d 熵%.2fbit 目标率%.0f%% 适应率%.0f%%" % (
    os.path.relpath(OUT, ROOT), d["day"], d["sample"], d["entropy_bits"], 100 * d["goal_rate"], 100 * (d["adaptation_rate_vs_energy_rich"] or 0)))
sys.exit(0)
