# -*- coding: utf-8 -*-
"""后检独立复核：查清 patch 后检 AssertionError 的具体条目。只读。"""
import io, os, re, sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

PROJ_MEM = r"D:\FluxGroup\.codely-cli\memory.md"
PROJ_CODELY = r"D:\FluxGroup\CODELY.md"

GONE = {
    PROJ_MEM: ["- [2026-12-08 11:54:59]", "- [2026-12-08 11:55:06]", "- [2026-12-08 11:55:20]",
               "- [2026-12-03 19:00:01]", "- [2026-12-03 23:51:57]", "- [2026-12-04 01:26:00]",
               "- [2026-12-04 09:41:07]", "- [2026-12-04 11:51:28]", "- [2026-12-04 02:14:06]",
               "- [2026-12-04 08:57:46]", "- [2026-12-04 11:18:44]", "- [2026-12-05 00:26:39]"],
    PROJ_CODELY: ["- [2026-11-11 立 · 2026-11-19 校订] 本机自启白名单",
                  "- agent-ownership-mechanism.md（0 条）="],
}
KEPT = {
    PROJ_MEM: ["- [2026-12-04 00:30:30]", "- [2026-12-03 20:23:31]", "- [2026-12-08 19:13:53]",
               "- [2026-12-09 00:19:21]", "- [2026-12-04 00:31:02]", "- [2026-12-03 15:40:11]",
               "- [2026-12-02 11:42:58]", "- [2026-12-08 11:55:38]", "- [2026-12-04 13:09:12]",
               "### Reference", "### Project", "### Feedback", "### User"],
    PROJ_CODELY: ["- [2026-12-08] 【卡通渲染 shader 定案】", "- [2026-11-07 00:26:02]",
                  "- [2026-11-07 立 · 2026-11-20 压缩] 堵/坏/卡点闭环 16 类",
                  "- [2026-11-11 14:24:20] 两条机队级定案",
                  "## Codely Structured Memories", "### User", "### Feedback", "### Project", "### Reference"],
}

for path in (PROJ_MEM, PROJ_CODELY):
    with io.open(path, "r", encoding="utf-8", newline="") as f:
        txt = f.read()
    lines = txt.split("\n")
    print("=== %s  lines=%d bytes=%d" % (os.path.basename(path), len(lines), os.path.getsize(path)))
    for a in GONE[path]:
        if a in txt:
            hits = [i + 1 for i, ln in enumerate(lines) if a in ln]
            print("  BAD(应消失仍存在) %r  命中行=%s" % (a, hits))
            for h in hits[:3]:
                print("      L%d| %s" % (h, lines[h - 1][:150]))
    for a in KEPT[path]:
        if a not in txt:
            print("  LOST(应保留却丢失) %r" % a)
    print("  --- 裸 modules/ 残留 ---")
    for m in re.finditer(r"(?<!SiliconEarth/)modules/", txt):
        ln_no = txt[:m.start()].count("\n") + 1
        print("    L%d | ...%s..." % (ln_no, txt[max(0, m.start() - 55):m.start() + 45].replace("\n", " ")))
    print("  --- G 盘符残留 ---")
    for m in re.finditer(r"(?<![A-Za-z0-9])G\\", txt):
        ln_no = txt[:m.start()].count("\n") + 1
        print("    L%d | ...%s..." % (ln_no, txt[max(0, m.start() - 55):m.start() + 45].replace("\n", " ")))
    print("  --- 首行 / 平台标记 ---")
    print("    first line = %r" % lines[0][:60])
    print()

# 归档件核验
for p in [r"D:\FluxGroup\.codely-cli\memory\topics\xidudu-gui-glass-lessons.md",
          r"D:\FluxGroup\.codely-cli\memory\topics\mac-startup-whitelist-retired-20261111.md",
          r"D:\FluxGroup\.codely-cli\memory\topics\silicon-voxel-3a-direction-20261207.md",
          r"D:\FluxGroup\.codely-cli\memory\topics\_INDEX.md"]:
    ex = os.path.isfile(p)
    print("ARCHIVE %-52s exists=%s size=%s" % (os.path.basename(p), ex, os.path.getsize(p) if ex else "-"))

# 快照核验
SNAP = r"D:\FluxGroup-store\backups\memory-snapshot-20261209"
print()
for n in sorted(os.listdir(SNAP)):
    print("SNAP %-28s %d" % (n, os.path.getsize(os.path.join(SNAP, n))))
