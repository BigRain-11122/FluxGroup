# -*- coding: utf-8 -*-
"""导出 23 条超长条目（>LAW_MAX_BYTES）元信息 + 全文，供下沉/摘要决策。只读。"""
import importlib.util
import io

MBG = r"D:\FluxGroup\subsidiaries\cph4\tools\memory-budget-gate.py"
MEM = r"D:\FluxGroup\.codely-cli\memory.md"
OUT = r"D:\FluxGroup\.codely-cli\memory\curator\slim-long-20261209.txt"
FRESH_DAYS = 30

spec = importlib.util.spec_from_file_location("mbg", MBG)
mbg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mbg)


def say(s):
    try:
        print(s)
    except UnicodeEncodeError:
        print(s.encode("ascii", "replace").decode("ascii"))


txt = io.open(MEM, "r", encoding="utf-8", newline="").read()
lines = txt.split("\n")

sec = None
rows = []
for i, ln in enumerate(lines, 1):
    if ln.startswith("### "):
        sec = ln[4:].strip()
        continue
    if ln.startswith("## "):
        sec = None
        continue
    if ln.startswith("- ["):
        b = len(ln.encode("utf-8"))
        if b > mbg.LAW_MAX_BYTES:
            tag = mbg.classify(sec or "?", ln, FRESH_DAYS)
            try:
                tp = mbg.topic_of(ln)
            except Exception:
                tp = "?"
            rows.append((i, sec, tag, b, tp, ln))

say("=== 超长条目清单（>%d 字节） ===" % mbg.LAW_MAX_BYTES)
say("共 %d 条，合计 %d 字节" % (len(rows), sum(r[3] for r in rows)))
say("")
say("行号 | 分区 | 类 | 字节 | 主题 | 首 90 字")
for ln, s, tag, b, tp, body in rows:
    say("L%-4d | %-9s | %-5s | %5d | %-30s | %s" % (
        ln, s, tag, b, tp[:30], body[:90].encode("ascii", "replace").decode("ascii")))

with io.open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write("# 超长条目全文 2026-12-09  阈值=%d\n\n" % mbg.LAW_MAX_BYTES)
    for ln, s, tag, b, tp, body in rows:
        f.write("<!-- L%d | sec=%s | tag=%s | bytes=%d | topic=%s -->\n" % (ln, s, tag, b, tp))
        f.write(body + "\n\n")
say("")
say("全文 -> %s" % OUT)
