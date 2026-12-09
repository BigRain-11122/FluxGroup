# -*- coding: utf-8 -*-
"""复核 memory.md 结构标记 + 本轮新增/改写条目落位（只读）。"""
import io, sys

P = r"D:\FluxGroup\.codely-cli\memory.md"
raw = io.open(P, "r", encoding="utf-8").read()
lines = raw.split("\n")


def say(s):
    try:
        print(s)
    except UnicodeEncodeError:
        print(s.encode("ascii", "replace").decode("ascii"))


say("FILE=%s lines=%d bytes=%d" % (P, len(lines), len(raw.encode("utf-8"))))
say("--- 分区标记 ---")
for i, ln in enumerate(lines, 1):
    if ln.startswith("## ") or ln.startswith("### "):
        say("L%d %s" % (i, ln[:80]))

say("--- 关键条目落位 ---")
KEYS = ["记忆面现状", "玻璃", "PV-MASTER-PLAN-v3", "DuduPV-Produce", "MK-Toon"]
for k in KEYS:
    hits = [i for i, ln in enumerate(lines, 1) if k in ln]
    say("[%s] hits=%s" % (k, hits[:12]))

say("--- 新增条目候选（2026-12-09） ---")
for i, ln in enumerate(lines, 1):
    if ln.startswith("- [2026-12-09"):
        say("L%d len=%d :: %s" % (i, len(ln), ln[:160].encode("ascii", "replace").decode("ascii")))

say("--- L9 现行行 ---")
if len(lines) >= 9:
    say("L9 len=%d :: %s" % (len(lines[8]), lines[8][:400].encode("ascii", "replace").decode("ascii")))

say("--- 首行 ---")
say("L1 :: %s" % lines[0][:80])
