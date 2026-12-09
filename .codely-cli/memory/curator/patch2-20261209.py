# -*- coding: utf-8 -*-
"""patch2：修正 L232 现状条目的三处失真数字 + 独立后检（长锚点）+ 回执。

背景：patch-20261209.py 落盘后，L232 自称「2026-12-09 实测」但写的是补丁前数字，
落盘即过时。本脚本把它改为治理后实测值，并重做一次后检产出干净回执。
"""
import io
import os
import re
import sys
import shutil

APPLY = "--apply" in sys.argv
MEM = r"D:\FluxGroup\.codely-cli\memory.md"
CODELY = r"D:\FluxGroup\CODELY.md"
SNAP_DIR = r"D:\FluxGroup-store\backups\memory-snapshot-20261209"
RECEIPT = r"D:\FluxGroup\.codely-cli\memory\curator\patch2-receipt-20261209.txt"

log = []


def say(s):
    log.append(s)
    try:
        print(s)
    except UnicodeEncodeError:
        print(s.encode("ascii", "replace").decode("ascii"))


# ===================== 1. L232 数字修正 =====================
SUBS = [
    (u"【记忆面现状与治理口径·2026-12-09 实测】",
     u"【记忆面现状与治理口径·2026-12-09 治理后实测】"),
    (u"项目 CODELY.md（39.5KB/128 行，git 跟踪）",
     u"项目 CODELY.md（32.8KB/59 行，git 跟踪）"),
    (u"项目 275KB/382 行/298 条，超 L1 预算 7 倍",
     u"项目 266KB/371 行/288 条，超 L1 预算约 6.6 倍"),
    (u"L2 topics=项目 97 份（git 跟踪 71，26 份未入库；本次治理再归档 2 份 → 99 份）",
     u"L2 topics=项目 99 份（git 跟踪 71，未入库 29 含导航 _INDEX.md；本次治理新归档 2 份）"),
]

with io.open(MEM, "r", encoding="utf-8", newline="") as f:
    txt = f.read()
before_bytes = len(txt.encode("utf-8"))
before_lines = len(txt.split("\n"))

say("=== patch2 锚点预检（每条必须恰好命中 1 次） ===")
FAILURES = []
for old, new in SUBS:
    cnt = txt.count(old)
    ok = (cnt == 1)
    say("  [%s] hits=%d :: %s" % ("OK" if ok else "FAIL", cnt,
                                 old[:60].encode("ascii", "replace").decode("ascii")))
    if not ok:
        FAILURES.append(old)

if FAILURES:
    say("")
    say("锚点预检失败 %d 处，拒绝落盘：%s" % (len(FAILURES), FAILURES))
    with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(log))
    sys.exit(1)

# dry-run 打印改后效果
say("")
say("=== 改后 L232 预览 ===")
for old, new in SUBS:
    txt = txt.replace(old, new)
for ln in txt.split("\n"):
    if ln.startswith(u"- [2026-12-09 11:20] 【记忆面现状与治理口径"):
        say(ln[:900])

# ===================== 2. 落盘 =====================
say("")
say("=== 落盘 ===")
if not APPLY:
    say("  dry-run：文件未改动（加 --apply 落盘）")
else:
    snap = os.path.join(SNAP_DIR, "postpatch2-memory.md")
    shutil.copyfile(MEM, snap)
    say("  快照 -> %s" % snap)
    with io.open(MEM, "w", encoding="utf-8", newline="") as f:
        f.write(txt)
    after = len(txt.encode("utf-8"))
    say("  SAVED memory.md lines %d->%d bytes %d->%d" % (
        before_lines, len(txt.split("\n")), before_bytes, after))

# ===================== 3. 后检（长锚点） =====================
say("")
say("=== 后检 ===")
if not APPLY:
    say("  dry-run：后检跳过")
else:
    for path, gone, kept in [
        (MEM,
         ["- [2026-12-08 11:54:59]", "- [2026-12-08 11:55:06]", "- [2026-12-08 11:55:20]",
          "- [2026-12-03 19:00:01]", "- [2026-12-03 23:51:57]", "- [2026-12-04 01:26:00]",
          "- [2026-12-04 09:41:07]",
          "- [2026-12-04 11:51:28] [2026-12-04] 首页 GUI 验收取证工具链（build/qa",
          "- [2026-12-04 02:14:06]", "- [2026-12-04 08:57:46]", "- [2026-12-04 11:18:44]",
          "- [2026-12-05 00:26:39]"],
         ["- [2026-12-04 00:30:30]", "- [2026-12-03 20:23:31]", "- [2026-12-08 19:13:53]",
          "- [2026-12-09 00:19:21]", "- [2026-12-04 00:31:02]", "- [2026-12-03 15:40:11]",
          "- [2026-12-02 11:42:58]", "- [2026-12-08 11:55:38]", "- [2026-12-04 13:09:12]",
          "- [2026-12-04 11:51:28] [2026-12-04] CEO",
          "## Codely Structured Memories",
          "### Reference", "### Project", "### Feedback", "### User"]),
        (CODELY,
         ["- [2026-11-11 立 · 2026-11-19 校订] 本机自启白名单",
          "- agent-ownership-mechanism.md（0 条）="],
         ["- [2026-12-08] 【卡通渲染 shader 定案】", "- [2026-11-07 00:26:02]",
          "- [2026-11-07 立 · 2026-11-20 压缩] 堵/坏/卡点闭环 16 类",
          "- [2026-11-11 14:24:20] 两条机队级定案",
          "## Codely Structured Memories",
          "### User", "### Feedback", "### Project", "### Reference"]),
    ]:
        with io.open(path, "r", encoding="utf-8", newline="") as f:
            t = f.read()
        bad = [a for a in gone if a in t]
        lost = [a for a in kept if a not in t]
        say("  %s" % os.path.basename(path))
        say("    应消失仍存在: %s" % (bad if bad else "无"))
        say("    应保留却丢失: %s" % (lost if lost else "无"))
        if bad or lost:
            say("    !! 后检失败 bad=%s lost=%s" % (bad, lost))
            with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as f:
                f.write("\n".join(log))
            sys.exit(1)

    # 残留扫描
    with io.open(MEM, "r", encoding="utf-8", newline="") as f:
        t = f.read()
    hits = [m.start() for m in re.finditer(r"(?<!SiliconEarth/)modules/", t)]
    say("  残留裸 modules/: %d 处" % len(hits))
    for h in hits:
        say("    ... %s ..." % t[max(0, h - 50):h + 50].replace("\n", " "))
    gh = [m.start() for m in re.finditer(r"(?<![A-Za-z0-9])G\\", t)]
    say("  残留 G 盘符: %d 处" % len(gh))
    for h in gh:
        say("    ... %s ..." % t[max(0, h - 50):h + 50].replace("\n", " "))

say("")
say("APPLY=%s EXIT=0" % APPLY)
with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(log))
print("回执 -> %s" % RECEIPT)
