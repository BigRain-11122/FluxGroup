# -*- coding: utf-8 -*-
"""生成 topics/_INDEX.md（项目 + 全局主题文件全清单）。
重跑即刷新；新增 topic 后必须重跑，否则注入面导航会漏。
"""
import io, os, time

PROJ_TOPICS = r"D:\FluxGroup\.codely-cli\memory\topics"
GLOB_TOPICS = r"C:\Users\sjs20\.codely-cli\memory\topics"
OUT = os.path.join(PROJ_TOPICS, "_INDEX.md")


def scan(d):
    rows = []
    if not os.path.isdir(d):
        return rows
    for n in sorted(os.listdir(d)):
        if not n.lower().endswith(".md") or n == "_INDEX.md":
            continue
        p = os.path.join(d, n)
        if not os.path.isfile(p):
            continue
        st = os.stat(p)
        rows.append((n, st.st_size, time.strftime("%Y-%m-%d %H:%M", time.localtime(st.st_mtime))))
    return rows


proj = scan(PROJ_TOPICS)
glob = scan(GLOB_TOPICS)

L = []
L.append("# 记忆主题索引（L2 主题层·按需读）")
L.append("")
L.append("> 生成器=`.codely-cli/memory/curator/gen-topic-index.py`；生成时间=%s"
         % time.strftime("%Y-%m-%d %H:%M"))
L.append("> 本文件是 topics 的唯一导航面；注入面（两个 CODELY.md）只留一行指针指向这里。")
L.append("> 新增/删除 topic 后必须重跑生成器，否则导航与磁盘不一致。")
L.append("")
L.append("## 项目 topics（%d 份）" % len(proj))
L.append("")
L.append("| 文件 | 字节 | mtime |")
L.append("|---|---|---|")
for n, sz, mt in proj:
    L.append("| %s | %d | %s |" % (n, sz, mt))
L.append("")
L.append("## 全局 topics（%d 份）" % len(glob))
L.append("")
L.append("| 文件 | 字节 | mtime |")
L.append("|---|---|---|")
for n, sz, mt in glob:
    L.append("| %s | %d | %s |" % (n, sz, mt))
L.append("")

with io.open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(L))

print("WROTE %s" % OUT)
print("proj=%d glob=%d total_bytes=%d"
      % (len(proj), len(glob), sum(s for _, s, _ in proj) + sum(s for _, s, _ in glob)))
