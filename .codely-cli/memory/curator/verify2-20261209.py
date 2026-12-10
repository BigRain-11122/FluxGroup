# -*- coding: utf-8 -*-
"""第二轮核验：fleet 全清单 / MK-Toon Lib / PV PLAN 版本 / 两个记忆面骨架。只读。"""
import io, os, re

OUT = r"D:\FluxGroup\.codely-cli\memory\curator\verify2-20261209.txt"
buf = []

def lsdir(tag, d, exts=None, depth=0):
    buf.append("########## LS %s :: %s" % (tag, d))
    if not os.path.isdir(d):
        buf.append("# DIR MISSING")
        buf.append("")
        return
    items = sorted(os.listdir(d))
    for n in items:
        p = os.path.join(d, n)
        if os.path.isdir(p):
            buf.append("D  %s" % n)
        else:
            if exts and not any(n.lower().endswith(e) for e in exts):
                continue
            buf.append("F  %s" % n)
    buf.append("")

lsdir("FLEET", r"D:\FluxGroup\subsidiaries\cph4\fleet")
lsdir("TOOLS-FLEET", r"D:\FluxGroup\subsidiaries\cph4\tools\fleet")
lsdir("MK-TOON", r"D:\FluxGroup\silicon-earth\engine\Assets\_Reference\MK-Toon")
lsdir("MK-TOON-MKToon", r"D:\FluxGroup\silicon-earth\engine\Assets\_Reference\MK-Toon\MKToon")
lsdir("PV-STORYBOARD", r"D:\FluxGroup\subsidiaries\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll\subsidiaries\cph4\tools\pv\storyboard")
lsdir("BACKUPS", r"D:\FluxGroup-store\backups")

# MK-Toon 下所有 Lib 目录
buf.append("########## MK-TOON Lib 搜索")
root = r"D:\FluxGroup\silicon-earth\engine\Assets\_Reference\MK-Toon"
if os.path.isdir(root):
    for dp, dn, fn in os.walk(root):
        for d in dn:
            if d.lower() == "lib":
                buf.append("LIBDIR %s" % os.path.join(dp, d))
        for f in fn:
            if f.lower().endswith(".hlsl"):
                buf.append("HLSL %s" % os.path.join(dp, f))
buf.append("")

# PV-MASTER-PLAN v2 / v3 头部
for tag, p in [("PV-MASTER-PLAN-v2", r"D:\FluxGroup\subsidiaries\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll\subsidiaries\cph4\tools\pv\storyboard\PV-MASTER-PLAN-v2.md"),
               ("PV-MASTER-PLAN-v3", r"D:\FluxGroup\subsidiaries\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll\subsidiaries\cph4\tools\pv\storyboard\PV-MASTER-PLAN-v3.md")]:
    buf.append("########## HEAD %s" % tag)
    if os.path.isfile(p):
        with io.open(p, encoding="utf-8", errors="replace") as f:
            head = f.read(1500)
        buf.append(head)
        buf.append("--- mtime=%s size=%d" % (os.path.getmtime(p), os.path.getsize(p)))
    else:
        buf.append("# FILE MISSING")
    buf.append("")

# 两个记忆面骨架（行号 + 前 70 字）
for tag, p in [("PROJ-CODELY", r"D:\FluxGroup\CODELY.md"),
               ("PROJ-MEM", r"D:\FluxGroup\.codely-cli\memory.md"),
               ("GLOB-CODELY", r"C:\Users\sjs20\.codely-cli\CODELY.md"),
               ("GLOB-MEM", r"C:\Users\sjs20\.codely-cli\memory.md")]:
    buf.append("########## SKELETON %s :: %s" % (tag, p))
    with io.open(p, encoding="utf-8") as f:
        lines = f.read().split("\n")
    buf.append("# lines=%d" % len(lines))
    for i, ln in enumerate(lines, 1):
        if len(ln) <= 120:
            buf.append("%4d| %s" % (i, ln))
        else:
            buf.append("%4d| %s ...[%d chars]" % (i, ln[:70], len(ln)))
    buf.append("")

with io.open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(buf))
print("WROTE %s chars=%d" % (OUT, sum(len(x) for x in buf)))
