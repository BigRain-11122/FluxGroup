# -*- coding: utf-8 -*-
"""全局面失效指针审计：区分「文件没了」与「路径搬家了」。只读。"""
import io
import os

GC = r"C:\Users\sjs20\.codely-cli\CODELY.md"
GM = r"C:\Users\sjs20\.codely-cli\memory.md"
DTOPIC = r"D:\FluxGroup\.codely-cli\memory\topics"


def say(s):
    try:
        print(s)
    except UnicodeEncodeError:
        print(s.encode("ascii", "replace").decode("ascii"))


PATTERNS = [u"Desktop\\FluxGroup", u"Desktop/FluxGroup",
            u"memory-retired-20261203", u"mem-20261120-pipeline-change-discipline"]

for path in (GC, GM):
    txt = io.open(path, "r", encoding="utf-8", newline="").read()
    lines = txt.split("\n")
    say("=== %s  lines=%d bytes=%d ===" % (os.path.basename(path), len(lines),
                                           len(txt.encode("utf-8"))))
    for i, ln in enumerate(lines, 1):
        for p in PATTERNS:
            if p in ln:
                say("  L%d [%s] %s" % (i, p, ln[:230]))
                break

say("")
say("=== D 盘 topics 是否存在同名文件（判断是删除还是搬家） ===")
for name in ["mem-20261120-pipeline-change-discipline.md",
             "mem-20261120-pipeline-change-discipline.txt"]:
    p = os.path.join(DTOPIC, name)
    say("  %s exists=%s" % (name, os.path.exists(p)))

say("")
say("=== D 盘 topics 中含 pipeline/discipline 关键字的文件 ===")
if os.path.isdir(DTOPIC):
    for f in sorted(os.listdir(DTOPIC)):
        low = f.lower()
        if "pipeline" in low or "discipline" in low or "20261120" in low:
            say("  %s" % f)

say("")
say("=== D 盘 topics 中含 20261120 的文件（全量） ===")
if os.path.isdir(DTOPIC):
    hits = [f for f in sorted(os.listdir(DTOPIC)) if "20261120" in f]
    say("  共 %d 个: %s" % (len(hits), hits))

say("")
say("=== 全局 topics 目录是否另有该文件 ===")
GT = r"C:\Users\sjs20\.codely-cli\memory\topics"
if os.path.isdir(GT):
    hits = [f for f in sorted(os.listdir(GT)) if "20261120" in f or "pipeline" in f.lower()]
    say("  全局 topics 命中: %s" % hits)
else:
    say("  全局 topics 目录不存在")
