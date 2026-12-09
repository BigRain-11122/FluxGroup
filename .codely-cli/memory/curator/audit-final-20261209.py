# -*- coding: utf-8 -*-
"""核验 memory.md 当前真实状态 + 并发写排查（只读）。"""
import io
import os
import re
import time

MEM = r"D:\FluxGroup\.codely-cli\memory.md"


def say(s):
    try:
        print(s)
    except UnicodeEncodeError:
        print(s.encode("ascii", "replace").decode("ascii"))


raw_disk = io.open(MEM, "rb").read()
st = os.stat(MEM)
say("磁盘字节=%d  mtime=%s" % (len(raw_disk),
                             time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime))))
say("含 \\r\\n=%d 处  含孤立 \\r=%d 处" % (
    raw_disk.count(b"\r\n"), raw_disk.count(b"\r") - raw_disk.count(b"\r\n")))

txt = io.open(MEM, "r", encoding="utf-8", newline="").read()
lines = txt.split("\n")
say("newline='' 读取: lines=%d bytes=%d" % (len(lines), len(txt.encode("utf-8"))))

say("")
say("=== 结构标记 ===")
for i, ln in enumerate(lines, 1):
    if ln.startswith("## ") or ln.startswith("### "):
        say("L%d %s" % (i, ln[:60]))

say("")
say("=== 尾部 6 行（行号/长度/首 70 字） ===")
for i in range(max(0, len(lines) - 6), len(lines)):
    say("L%d len=%d :: %s" % (i + 1, len(lines[i]),
                              lines[i][:70].encode("ascii", "replace").decode("ascii")))

say("")
say("=== 2026-12-09 条目行号清单 ===")
hits = [i + 1 for i, ln in enumerate(lines) if ln.startswith("- [2026-12-09")]
say("共 %d 条: %s" % (len(hits), hits))

say("")
say("=== L232 治理后现状条目复核 ===")
for i, ln in enumerate(lines, 1):
    if u"记忆面现状与治理口径" in ln:
        say("L%d :: %s" % (i, ln[:500]))
