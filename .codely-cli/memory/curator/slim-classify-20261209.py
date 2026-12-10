# -*- coding: utf-8 -*-
"""瘦身前置：复用闸的正典口径（is_law/classify/topic_of）对 proj-memory.md 逐条分类。

只读，输出分布 + 明细清单。不改任何文件。
"""
import importlib.util
import io
import os
import sys
import collections

MBG = r"D:\FluxGroup\subsidiaries\cph4\tools\memory-budget-gate.py"
MEM = r"D:\FluxGroup\.codely-cli\memory.md"
OUT = r"D:\FluxGroup\.codely-cli\memory\curator\slim-classify-20261209.txt"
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
entries = []  # (lineno, sec, body)
for i, ln in enumerate(lines, 1):
    if ln.startswith("### "):
        sec = ln[4:].strip()
        continue
    if ln.startswith("## "):
        sec = None
        continue
    if ln.startswith("- ["):
        entries.append((i, sec or "?", ln))

say("=== 解析 ===")
say("  lines=%d  entries=%d  bytes=%d" % (len(lines), len(entries), len(txt.encode("utf-8"))))
say("  分区分布: %s" % dict(collections.Counter(s for _, s, _ in entries)))

say("")
say("=== 闸常量 ===")
for name in ("SKIP_SUBSTRINGS", "FOREIGN_USER_SKIP", "LAW_MARKERS", "LAW_MAX_BYTES"):
    v = getattr(mbg, name, "<无>")
    say("  %s = %s" % (name, str(v)[:300]))

rows = []
for lineno, s, body in entries:
    try:
        tag = mbg.classify(s, body, FRESH_DAYS)
    except Exception as e:
        tag = "ERR:%s" % e
    rows.append((lineno, s, tag, len(body.encode("utf-8")), body))

say("")
say("=== 分类分布（fresh_days=%d） ===" % FRESH_DAYS)
agg = collections.defaultdict(lambda: [0, 0])
for _, _, tag, b, _ in rows:
    agg[tag][0] += 1
    agg[tag][1] += b
total_b = sum(v[1] for v in agg.values())
for tag in sorted(agg, key=lambda t: -agg[t][1]):
    n, b = agg[tag]
    say("  %-8s 条数=%4d  字节=%7d (%.1f%%)  均长=%d" % (tag, n, b, 100.0 * b / max(1, total_b), b // max(1, n)))
say("  合计 条数=%d 字节=%d" % (sum(v[0] for v in agg.values()), total_b))

say("")
say("=== move 类按 topic_of 归并分布 ===")
mv = [(ln, s, b, body) for ln, s, t, b, body in rows if t == "move"]
topic_agg = collections.defaultdict(lambda: [0, 0])
for ln, s, b, body in mv:
    try:
        tp = mbg.topic_of(body)
    except Exception as e:
        tp = "ERR"
    topic_agg[tp][0] += 1
    topic_agg[tp][1] += b
for tp in sorted(topic_agg, key=lambda t: -topic_agg[t][1]):
    n, b = topic_agg[tp]
    say("  %-42s 条数=%4d 字节=%7d" % (tp, n, b))

say("")
say("=== 超长条目（>%d 字节）分布 ===" % mbg.LAW_MAX_BYTES)
long_rows = [(ln, s, t, b) for ln, s, t, b, _ in rows if b > mbg.LAW_MAX_BYTES]
lt = collections.Counter(t for _, _, t, _ in long_rows)
say("  超长条数=%d 字节合计=%d  按类=%s" % (
    len(long_rows), sum(b for _, _, _, b in long_rows), dict(lt)))

# 明细落盘
with io.open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write("# 瘦身分类明细 2026-12-09  fresh_days=%d\n" % FRESH_DAYS)
    f.write("# 格式: 行号 | 分区 | 分类 | 字节 | 首 100 字\n\n")
    for ln, s, t, b, body in rows:
        f.write("L%-4d | %-9s | %-6s | %6d | %s\n" % (
            ln, s, t, b, body[:100].replace("\n", " ")))
say("")
say("明细 -> %s" % OUT)
