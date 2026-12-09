# -*- coding: utf-8 -*-
"""全局面失效指针改写（CEO 授权 2026-12-09）。

实测结论：
- `D:\\FluxGroup-store\\backups\\memory-retired-20261203\\` 不存在（backups 下仅
  memory-snapshot-20261209 / startup-20261207 / tasks-20261207）→ 文件真没了，非搬家。
- `mem-20261120-pipeline-change-discipline.md` 在 Desktop 旧根、D:\\FluxGroup topics、
  全局 topics 三处均不存在 → 文件真没了。
"""
import io
import os
import shutil
import sys

APPLY = "--apply" in sys.argv
GC = r"C:\Users\sjs20\.codely-cli\CODELY.md"
GM = r"C:\Users\sjs20\.codely-cli\memory.md"
SNAP_DIR = r"D:\FluxGroup-store\backups\memory-snapshot-20261209"
RECEIPT = r"D:\FluxGroup\.codely-cli\memory\curator\patch-global-receipt-20261209.txt"

# (文件, 类型, old, new)
OPS = [
    (GC, "sub",
     u"整体退到 `D:\\FluxGroup-store\\backups\\memory-retired-20261203\\`，本页只保留仍有效的跨域法",
     u"已整体清退（备份目录未留存），本页只保留仍有效的跨域法"),
    (GC, "del",
     u"- [2026-12-03] 被清退的全局 L0 旧条目（MV 时代法条/已废止线/过期常数）备份=",
     u""),
    (GM, "sub",
     u"判例全文=C:\\Users\\sjs20\\Desktop\\FluxGroup\\.codely-cli\\memory\\topics\\mem-20261120-pipeline-change-discipline.md",
     u"判例全文未落盘（原指针指向 Desktop 旧根，文件已不存在）"),
]

KEEP = {
    GC: [u"# CODELY 全局结构记忆", u"### User", u"### Feedback", u"### Reference",
         u"- [2026-12-03 18:4x]"],
    GM: [u"## Codely Structured Memories", u"### User", u"### Feedback",
         u"- [2026-11-20 19:01:07]"],
}

log = []


def say(s):
    log.append(s)
    try:
        print(s)
    except UnicodeEncodeError:
        print(s.encode("ascii", "replace").decode("ascii"))


say("=== patch-global 锚点预检（每条必须恰好命中 1 次） ===")
FAIL = []
cache = {}
for path, kind, old, new in OPS:
    if path not in cache:
        with io.open(path, "r", encoding="utf-8", newline="") as f:
            cache[path] = f.read()
    cnt = cache[path].count(old)
    ok = (cnt == 1)
    say("  [%s] %s hits=%d :: %s" % ("OK" if ok else "FAIL",
                                    os.path.basename(path), cnt,
                                    old[:70].encode("ascii", "replace").decode("ascii")))
    if not ok:
        FAIL.append((path, old[:60]))

if FAIL:
    say("")
    say("锚点预检失败 %d 处，拒绝落盘：%s" % (len(FAIL), FAIL))
    with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(log))
    sys.exit(1)

# 应用到内存副本
for path, kind, old, new in OPS:
    t = cache[path]
    if kind == "sub":
        cache[path] = t.replace(old, new)
    else:  # del：按行删
        lines = t.split("\n")
        keep_lines = [ln for ln in lines if not ln.startswith(old)]
        cache[path] = "\n".join(keep_lines)

say("")
say("=== 改后预览 ===")
for path in (GC, GM):
    for ln in cache[path].split("\n"):
        if u"清退" in ln or u"判例全文" in ln:
            say("  %s :: %s" % (os.path.basename(path), ln[:260]))

say("")
say("=== 落盘 ===")
if not APPLY:
    say("  dry-run：文件未改动（加 --apply 落盘）")
    with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(log))
    sys.exit(0)

for path in (GC, GM):
    snap = os.path.join(SNAP_DIR, "preglobal-" + os.path.basename(path))
    shutil.copyfile(path, snap)
    say("  快照 -> %s" % snap)
    before = io.open(path, "rb").read()
    before_lines = len(before.decode("utf-8").split("\n"))
    with io.open(path, "w", encoding="utf-8", newline="") as f:
        f.write(cache[path])
    after = io.open(path, "rb").read()
    say("  SAVED %s lines %d->%d bytes %d->%d" % (
        os.path.basename(path), before_lines,
        len(cache[path].split("\n")), len(before), len(after)))

say("")
say("=== 后检 ===")
GONE = [u"memory-retired-20261203", u"Desktop\\FluxGroup"]
ok_all = True
for path in (GC, GM):
    t = io.open(path, "r", encoding="utf-8", newline="").read()
    bad = [a for a in GONE if a in t]
    lost = [a for a in KEEP[path] if a not in t]
    say("  %s" % os.path.basename(path))
    say("    失效指针残留: %s" % (bad if bad else "无"))
    say("    应保留却丢失: %s" % (lost if lost else "无"))
    if bad or lost:
        ok_all = False

if not ok_all:
    say("  !! 后检失败")
    with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(log))
    sys.exit(1)

say("")
say("APPLY=True EXIT=0")
with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(log))
print("回执 -> %s" % RECEIPT)
