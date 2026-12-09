# -*- coding: utf-8 -*-
"""列出 memory.md / CODELY.md 中待处置条目（只读）。
用法：python list-entries-20261209.py [--full]
输出：行号 + 命中原因 + 条目开头；--full 时把完整行写到 entries-dump-20261209.txt
"""
import re
import sys
from pathlib import Path

ROOT = Path(r"D:\FluxGroup")
HOME = Path(r"C:\Users\sjs20")
TARGETS = {
    "proj-memory": ROOT / ".codely-cli" / "memory.md",
    "proj-CODELY": ROOT / "CODELY.md",
    "glob-CODELY": HOME / ".codely-cli" / "CODELY.md",
    "glob-memory": HOME / ".codely-cli" / "memory.md",
}

RULES = [
    ("RETIRED", r"已作废|仅存档|已停止|已覆盖|已清退|勘正|取代"),
    ("WRONG_DRIVE", r"G:\\\\?Tools"),
    ("MODULES_MOVED", r"silicon-earth/modules|modules/m-p1-resident|modules/m-a4-engine|modules/m-a1-tile|modules/m-w2-clock|modules/m-f5-onboard|modules/m-b4-billing"),
    ("QUOTA_OLD", r"每日 100|100 任务|TaskLimitExceeded|零点重置|不在本地零点"),
    ("INJECT_CLAIM", r"11–16KB|11-16KB|自动注入"),
    ("NIGHT_TASK", r"DuduPV-Produce|ENABLE-UNATTENDED|night_produce"),
    ("PLAN_V2", r"PV-MASTER-PLAN-v2|PV-MASTER-PLAN-v3"),
    ("GLASS_EVIDENCE", r"build.qa.glass"),
    ("FLEET_PTR", r"AUTOMATION-MAX-v1|CEO-DEMAND-BOARD|station_drive|blocker_loop|work_matrix|ART-IMPL-OWNER"),
    ("ASSET_OLD", r"Assets.MK|Cozy Weather Sphere|StylizedWater2|COZY"),
    ("MAC_LEAK", r"~/Library|/Volumes/|launchctl|darwin"),
    ("AUTOMATION_DEAD", r"计划任务|ScheduledTask|LaunchAgent|自驱|心跳|巡逻"),
]


def main():
    full = "--full" in sys.argv
    dump = []
    for label, p in TARGETS.items():
        if not p.exists():
            continue
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        print(f"\n########## {label} ({p}) lines={len(lines)} ##########")
        for i, ln in enumerate(lines, 1):
            if not ln.startswith("- ["):
                continue
            hits = [name for name, pat in RULES if re.search(pat, ln)]
            if not hits:
                continue
            print(f"L{i}\t{','.join(hits)}\t{ln[:110]}")
            if full:
                dump.append(f"### {label} L{i} [{','.join(hits)}]\n{ln}\n")
    if full:
        out = Path(__file__).with_name("entries-dump-20261209.txt")
        out.write_text("\n".join(dump), encoding="utf-8")
        print(f"\nfull dump -> {out}")


if __name__ == "__main__":
    main()
