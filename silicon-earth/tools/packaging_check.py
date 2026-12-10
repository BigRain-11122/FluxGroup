# -*- coding: utf-8 -*-
"""公开文本包装机检（packaging_check）

词表分两级：
  HARD（硬禁，命中 rc=1）= 现实地缘/经济制度指涉词。它们一旦出现就是让玩家
    一眼看穿原型、且带 Steam 内容审核风险的败笔。
  SOFT（软提示，不失败）= 现实工业/技术词汇。硅基世界用「芯片/栅极/能量」是
    世界内自有词汇（硅基生命之于芯片≈人类之于心脏），禁它们属于误伤设定；
    但出现频率异常时值得人看一眼，故保留提示。

公开面（扫描对象）= 会随快照/协议到达玩家眼前的东西：
  CONTRACTS/*.json、data/{people,memory,bonds,seed}.json、data/regions/*.json
豁免（内部分析/映射层，允许直白）：DESIGN/**、subsidiaries/cph4/subsidiaries/cph4/docs/**、subsidiaries/cph4/**、*.md、
  代码与注释、origin-map.json（地球侧职业映射档案，不下发）、本扫描器自身。

对应评审会 M0「内容预审」与 CEO 令「包装一下，别直白影射」。
"""
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

HARD_WORDS = [
    "制裁", "禁运", "冷战", "霸权", "地缘", "代理人战争", "颜色革命", "长臂",
    "全球南方", "不结盟", "崩溃带", "世界工厂", "SWIFT", "美元", "石油美元",
    "OPEC", "流亡政府", "军阀", "联合国", "大使馆", "关税", "汇率", "国债",
    "股票", "做空基金", "评级机构", "NGO",
]
SOFT_WORDS = ["芯片", "光刻", "石油", "供应链", "基金", "银行", "公司"]

HARD = [(w, re.compile(re.escape(w))) for w in HARD_WORDS]
SOFT = [(w, re.compile(re.escape(w))) for w in SOFT_WORDS]

SELF = os.path.abspath(__file__)


def public_files():
    d = os.path.join(ROOT, "CONTRACTS")
    if os.path.isdir(d):
        for n in os.listdir(d):
            if n.endswith(".json"):
                yield os.path.join(d, n)
    base = os.path.join(ROOT, "modules", "m-p1-resident", "data")
    for rel in ("people.json", "memory.json", "bonds.json", "seed.json"):
        p = os.path.join(base, rel)
        if os.path.exists(p):
            yield p
    d = os.path.join(base, "regions")
    if os.path.isdir(d):
        for n in os.listdir(d):
            if n.endswith(".json"):
                yield os.path.join(d, n)


def main():
    hard_bad, soft_info = [], {}
    checked = 0
    for p in public_files():
        if os.path.abspath(p) == SELF:
            continue
        try:
            text = io.open(p, encoding="utf-8").read()
        except (OSError, UnicodeDecodeError):
            continue
        checked += 1
        rel = os.path.relpath(p, ROOT)
        for w, pat in HARD:
            for m in pat.finditer(text):
                ln = text.count("\n", 0, m.start()) + 1
                hard_bad.append((rel, ln, w))
        for w, pat in SOFT:
            c = len(pat.findall(text))
            if c:
                soft_info[(rel, w)] = soft_info.get((rel, w), 0) + c
    print("扫描公开文件：%d 个" % checked)
    if soft_info:
        print("（软提示：硅基自有工业词汇，不判失败）")
        for (rel, w), c in sorted(soft_info.items(), key=lambda kv: -kv[1])[:6]:
            print("  · %s 「%s」×%d" % (rel, w, c))
    if hard_bad:
        print("✗ 公开面出现硬禁指涉词 %d 处（改世界内名词或移入 DESIGN 分析层）：" % len(hard_bad))
        seen = set()
        for rel, ln, w in hard_bad:
            if (rel, w) in seen:
                continue
            seen.add((rel, w))
            cnt = sum(1 for r, _, ww in hard_bad if r == rel and ww == w)
            print("  - %s  L~%d  「%s」×%d" % (rel, ln, w, cnt))
        return 1
    print("✓ 公开面无硬禁指涉词，包装合格")
    return 0


if __name__ == "__main__":
    sys.exit(main())
