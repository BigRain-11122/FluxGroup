# -*- coding: utf-8 -*-
"""求被删条目的长锚点（消除后检短锚点假阳）。只读，不改文件。"""
import io

PRE = r"D:\FluxGroup-store\backups\memory-snapshot-20261209\prepatch-memory.md"
CUR = r"D:\FluxGroup\.codely-cli\memory.md"
TS = "- [2026-12-04 11:51:28]"


def say(s):
    try:
        print(s)
    except UnicodeEncodeError:
        print(s.encode("ascii", "replace").decode("ascii"))


pre = io.open(PRE, "r", encoding="utf-8").read().split("\n")
cur = io.open(CUR, "r", encoding="utf-8").read().split("\n")

say("=== prepatch 中该时间戳的行 ===")
pre_hits = [(i + 1, ln) for i, ln in enumerate(pre) if ln.startswith(TS)]
for n, ln in pre_hits:
    say("L%d len=%d :: %s" % (n, len(ln), ln[:200].encode("ascii", "replace").decode("ascii")))

say("=== 当前 memory.md 中该时间戳的行 ===")
cur_hits = [(i + 1, ln) for i, ln in enumerate(cur) if ln.startswith(TS)]
for n, ln in cur_hits:
    say("L%d len=%d :: %s" % (n, len(ln), ln[:200].encode("ascii", "replace").decode("ascii")))

say("=== 被删条目（prepatch 有、当前无）长锚点候选 ===")
cur_set = set(cur)
for n, ln in pre_hits:
    if ln not in cur_set:
        for width in (30, 45, 60, 80):
            anc = ln[:width]
            cnt = sum(1 for x in pre if x.startswith(anc))
            say("  width=%d unique_in_pre=%d anchor=%s" % (
                width, cnt, anc.encode("ascii", "replace").decode("ascii")))
        say("  --> 建议锚点(60): %s" % repr(ln[:60]))
