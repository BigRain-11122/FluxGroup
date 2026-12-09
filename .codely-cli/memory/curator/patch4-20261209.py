# -*- coding: utf-8 -*-
"""patch4：修正 L232 的预算口径错误（memory.md 不适用 L1 预算）+ 记入瘦身实测判据。

错误来源：patch3 写「memory.md 超 L1 预算 6 倍以上」——误把 L1（仓根 CODELY.md，
≤40KB/≤60 条）的预算套在 memory.md 上。实测：闸（memory-budget-gate.py）的治理对象
是 CODELY.md（skill SOP 明确 `--path <repo>/CODELY.md`），memory.md 不在四层预算表内。
"""
import io
import os
import shutil
import sys

APPLY = "--apply" in sys.argv
MEM = r"D:\FluxGroup\.codely-cli\memory.md"
SNAP = r"D:\FluxGroup-store\backups\memory-snapshot-20261209\prepatch4-memory.md"
RECEIPT = r"D:\FluxGroup\.codely-cli\memory\curator\patch4-receipt-20261209.txt"

SUBS = [
    (u"（项目约 270KB/近 290 条，超 L1 预算 6 倍以上，git 未跟踪），它只是平台工具面；",
     u"（项目约 270KB/近 290 条，git 未跟踪），它只是平台工具面——**不适用 L1 预算**："
     u"闸（memory-budget-gate.py）只治 CODELY.md，memory.md 不在四层预算表内；"),
    (u"治理改由会话接令手动执行。",
     u"治理改由会话接令手动执行。瘦身判据（2026-12-09 实测）：按闸 classify 口径 **move=0**"
     u"（224 条 fresh + 65 条 law，零条符合下沉条件）；23 条超长条目全部压到 1500B 阈值"
     u"也只省约 17KB，离 40KB 目标仍差 6 倍——memory.md 的预算与治理机制目前无正典，"
     u"要真瘦身须先定它的口径。"),
]

log = []


def say(s):
    log.append(s)
    try:
        print(s)
    except UnicodeEncodeError:
        print(s.encode("ascii", "replace").decode("ascii"))


with io.open(MEM, "r", encoding="utf-8", newline="") as f:
    txt = f.read()
before_b = len(txt.encode("utf-8"))
before_l = len(txt.split("\n"))

say("=== patch4 锚点预检 ===")
FAIL = []
for old, new in SUBS:
    cnt = txt.count(old)
    ok = (cnt == 1)
    say("  [%s] hits=%d :: %s" % ("OK" if ok else "FAIL", cnt,
                                 old[:56].encode("ascii", "replace").decode("ascii")))
    if not ok:
        FAIL.append(old)

if FAIL:
    say("锚点预检失败，拒绝落盘：%s" % FAIL)
    with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(log))
    sys.exit(1)

for old, new in SUBS:
    txt = txt.replace(old, new)

say("")
say("=== 改后 L232 ===")
for ln in txt.split("\n"):
    if u"记忆面现状与治理口径" in ln:
        say(ln[:1400])

if not APPLY:
    say("")
    say("dry-run：文件未改动（加 --apply 落盘）")
    with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(log))
    sys.exit(0)

shutil.copyfile(MEM, SNAP)
say("")
say("  快照 -> %s" % SNAP)
with io.open(MEM, "w", encoding="utf-8", newline="") as f:
    f.write(txt)
say("  SAVED memory.md lines %d->%d bytes %d->%d" % (
    before_l, len(txt.split("\n")), before_b, len(txt.encode("utf-8"))))

say("")
say("=== 后检 ===")
t = io.open(MEM, "r", encoding="utf-8", newline="").read()
must = [u"## Codely Structured Memories", u"### Reference", u"### Project",
        u"### Feedback", u"### User", u"记忆面现状与治理口径",
        u"不适用 L1 预算", u"move=0"]
must_not = [u"超 L1 预算 6 倍以上"]
bad = [a for a in must_not if a in t]
lost = [a for a in must if a not in t]
say("  应消失仍存在: %s" % (bad if bad else "无"))
say("  应保留却丢失: %s" % (lost if lost else "无"))
if bad or lost:
    say("  !! 后检失败")
    with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(log))
    sys.exit(1)

say("")
say("APPLY=True EXIT=0")
with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(log))
print("回执 -> %s" % RECEIPT)
