# -*- coding: utf-8 -*-
"""导出待处置条目的完整原文 + 兜底扫描错盘符。
只读，不改任何记忆文件。
"""
import io, re, os

PROJ_MEM = r"D:\FluxGroup\.codely-cli\memory.md"
PROJ_CODELY = r"D:\FluxGroup\CODELY.md"
GLOB_CODELY = r"C:\Users\sjs20\.codely-cli\CODELY.md"
GLOB_MEM = r"C:\Users\sjs20\.codely-cli\memory.md"
OUT = r"D:\FluxGroup\.codely-cli\memory\curator\targets-20261209.txt"

PROJ_MEM_TARGETS = [5, 9, 14, 26, 30, 31, 34, 66, 88, 90, 91, 92, 94, 95, 96, 99,
                    101, 105, 106, 108, 111, 116, 120, 121, 131, 132, 136, 169,
                    205, 211, 212, 217, 219, 221, 222, 223, 265, 301, 304, 319,
                    358, 361]
PROJ_CODELY_TARGETS = [9, 40, 41, 44, 48, 50, 51, 52, 53, 54]
GLOB_CODELY_TARGETS = [4]
GLOB_MEM_TARGETS = [8]

buf = []


def read_lines(p):
    with io.open(p, encoding="utf-8") as f:
        return f.read().split("\n")


def dump(title, path, targets):
    buf.append("########## %s :: %s" % (title, path))
    lines = read_lines(path)
    buf.append("# total_lines=%d" % len(lines))
    for n in targets:
        if 1 <= n <= len(lines):
            buf.append("=== L%d ===" % n)
            buf.append(lines[n - 1])
            buf.append("")
        else:
            buf.append("=== L%d === OUT OF RANGE" % n)
            buf.append("")
    return lines


pm = dump("PROJ-MEM", PROJ_MEM, PROJ_MEM_TARGETS)
pc = dump("PROJ-CODELY", PROJ_CODELY, PROJ_CODELY_TARGETS)
gc = dump("GLOB-CODELY", GLOB_CODELY, GLOB_CODELY_TARGETS)
gm = dump("GLOB-MEM", GLOB_MEM, GLOB_MEM_TARGETS)

# ---- 兜底：错盘符扫描（全部四个文件） ----
DRIVE = re.compile(r"(?<![A-Za-z0-9])([A-Za-z]):\\")
BARE_G = re.compile(r"(?<![A-Za-z0-9])G\\")
for title, path, lines in [("PROJ-MEM", PROJ_MEM, pm), ("PROJ-CODELY", PROJ_CODELY, pc),
                           ("GLOB-CODELY", GLOB_CODELY, gc), ("GLOB-MEM", GLOB_MEM, gm)]:
    buf.append("########## DRIVE-SCAN %s" % title)
    hits = 0
    for i, ln in enumerate(lines, 1):
        for m in DRIVE.finditer(ln):
            d = m.group(1).upper()
            if d not in ("C", "D"):
                hits += 1
                seg = ln[max(0, m.start() - 70):m.start() + 90]
                buf.append("L%d drive=%s :: %s" % (i, d, seg))
    buf.append("# non-CD drive hits=%d" % hits)
    buf.append("########## BARE-G-SCAN %s" % title)
    hits = 0
    for i, ln in enumerate(lines, 1):
        for m in BARE_G.finditer(ln):
            hits += 1
            seg = ln[max(0, m.start() - 70):m.start() + 90]
            buf.append("L%d :: %s" % (i, seg))
    buf.append("# bare G\\ hits=%d" % hits)
    buf.append("")

with io.open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(buf))

print("WROTE %s" % OUT)
print("chars=%d" % sum(len(x) for x in buf))
