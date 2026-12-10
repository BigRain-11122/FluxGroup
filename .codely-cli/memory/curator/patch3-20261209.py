# -*- coding: utf-8 -*-
"""patch3：把 L232 的瞬时计数改为量级表述 + 指向审计脚本取精确值。

判例：patch2 刚把「288 条」写进去，10 秒后并发会话 append 一条就变 289。
多会话并发写下，记忆面记瞬时行数/条数必然立刻过时——改为量级 + 可复算命令。
"""
import io
import os
import shutil
import sys

APPLY = "--apply" in sys.argv
MEM = r"D:\FluxGroup\.codely-cli\memory.md"
SNAP = r"D:\FluxGroup-store\backups\memory-snapshot-20261209\prepatch3-memory.md"
RECEIPT = r"D:\FluxGroup\.codely-cli\memory\curator\patch3-receipt-20261209.txt"

ANCHOR = u"- [2026-12-09 11:20] 【记忆面现状与治理口径"

NEW = (
    u"- [2026-12-09 11:20] 【记忆面现状与治理口径】四层：注入面=全局 CODELY.md（约 9KB）"
    u"+ 项目 CODELY.md（约 33KB，git 跟踪）；**memory.md 不进注入**"
    u"（项目约 270KB/近 290 条，超 L1 预算 6 倍以上，git 未跟踪），它只是平台工具面；"
    u"L2 topics=项目约 100 份（git 跟踪 71，其余未入库）+ 全局 35 份，"
    u"导航一律走 `.codely-cli/memory/topics/_INDEX.md`。"
    u"**记忆面在多会话并发写入下持续变化，瞬时行数/条数一律不记入本条**——"
    u"精确值跑 `py .codely-cli/memory/curator/pointer-audit-20261209.py` 取。"
    u"`subsidiaries/cph4/tools/memory-budget-gate.py` 在盘但 12-07 删 125 个计划任务后无人调度，"
    u"4h 闸与日班均已停，治理改由会话接令手动执行。"
    u"四条铁律：①改 memory.md 前先快照到 `D:\\FluxGroup-store\\backups\\memory-snapshot-<date>\\`；"
    u"②删条目必先归档全文到 topics；"
    u"③写任何指针前必先实测该路径存在（PowerShell Select-String 对反斜杠路径会零命中，须用 Python 兜底）；"
    u"④新增/删除 topic 后必须重跑 `gen-topic-index.py` 刷新 `_INDEX.md`，"
    u"否则导航与磁盘不一致（审计会报 proj_not_indexed）。"
)

log = []


def say(s):
    log.append(s)
    try:
        print(s)
    except UnicodeEncodeError:
        print(s.encode("ascii", "replace").decode("ascii"))


with io.open(MEM, "r", encoding="utf-8", newline="") as f:
    txt = f.read()
lines = txt.split("\n")
before_bytes = len(txt.encode("utf-8"))
before_lines = len(lines)

hits = [i for i, ln in enumerate(lines) if ln.startswith(ANCHOR)]
say("=== patch3 锚点预检 ===")
say("  锚点=%s hits=%d（必须恰好 1）" % (ANCHOR[:40], len(hits)))
if len(hits) != 1:
    say("  锚点预检失败，拒绝落盘")
    with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(log))
    sys.exit(1)

idx = hits[0]
say("  命中 L%d len=%d" % (idx + 1, len(lines[idx])))
say("")
say("=== 改后预览 ===")
say(NEW)

if not APPLY:
    say("")
    say("dry-run：文件未改动（加 --apply 落盘）")
    with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(log))
    sys.exit(0)

shutil.copyfile(MEM, SNAP)
say("")
say("  快照 -> %s" % SNAP)

lines[idx] = NEW
out = "\n".join(lines)
with io.open(MEM, "w", encoding="utf-8", newline="") as f:
    f.write(out)

say("  SAVED memory.md lines %d->%d bytes %d->%d" % (
    before_lines, len(lines), before_bytes, len(out.encode("utf-8"))))

# 后检
say("")
say("=== 后检 ===")
t = io.open(MEM, "r", encoding="utf-8", newline="").read()
must = [u"## Codely Structured Memories", u"### Reference", u"### Project",
        u"### Feedback", u"### User", u"记忆面现状与治理口径",
        u"pointer-audit-20261209.py", u"gen-topic-index.py"]
must_not = [u"266KB/371 行/288 条", u"项目 99 份", u"治理后实测"]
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
