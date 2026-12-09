# -*- coding: utf-8 -*-
"""m-r2-translate · 现实事 → 硅基说法 的翻译器与检查器。

只做两件事：
  translate(text)  把现实日常词换成这个世界能自然说出口的说法（最长匹配，可多次）
  lint(text)       拦住真实国家/地名/人名与 AI 腔词

只用标准库，无网络。词表在 ../data/lexicon.json，正典口径见
DESIGN/SILICON-WORLD-GEOPOLITICS-v1.md §一（影射的是结构，不是任何一国）。

用法：
  python modules/m-r2-translate/src/lexicon.py translate "公司今天停电，老板去银行"
  python modules/m-r2-translate/src/lexicon.py lint "美国那边赋能了"
  python modules/m-r2-translate/src/lexicon.py list
退出码：translate 恒 0；lint 干净 0 / 有违例 1；用法错误 2。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
LEXICON = os.path.join(HERE, "..", "data", "lexicon.json")

KINDS = ("place", "object", "action", "role", "state")

# 真实国家/地名/人名：与本仓 m-b1-output/make.py 同一口径，另补常见城市
REAL_WORLD = (
    "美国", "中国", "日本", "韩国", "欧洲", "俄罗斯", "英国", "法国", "德国",
    "印度", "联合国", "总统", "首相", "国会", "白宫", "北京", "上海", "东京",
    "纽约", "台北", "香港", "华盛顿", "莫斯科", "伦敦", "巴黎", "柏林", "首尔",
    "新加坡", "硅谷", "欧盟", "北约", "乌克兰", "伊朗", "以色列",
)

# AI 腔：出现就说明写坏了（沿用 m-b1-output 与 LLM-GENERATION-RULES-v1）
AI_TONE = ("赋能", "闭环", "维度", "首先", "其次", "总之", "值得一提",
           "底层逻辑", "组合拳", "抓手")


def load_lexicon(path=None):
    """读词表。支持 {"entries": [...]} 或裸数组，方便测试塞自己的条目。"""
    with open(path or LEXICON, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict):
        data = data.get("entries") or data.get("rules") or []
    return list(data)


def _ordered(entries):
    """最长优先；同长按原文排序，保证两次输出一致。"""
    return sorted(entries, key=lambda e: (-len(e.get("real") or ""), e.get("real") or ""))


def translate(text, entries=None):
    """把 text 里的现实词换成硅基说法。

    从左到右扫一遍，每个位置取能匹配到的最长 real（重叠词不会被短词抢走），
    一条文本里可以命中多次。已是硅基说法的文本不会二次改写（词表里没有反向项）。
    """
    if text is None:
        text = ""
    ordered = _ordered(entries if entries is not None else load_lexicon())
    out, hits, i = [], [], 0
    while i < len(text):
        for e in ordered:
            real, silicon = e.get("real") or "", e.get("silicon") or ""
            if real and text.startswith(real, i):
                out.append(silicon)
                hits.append({"real": real, "silicon": silicon})
                i += len(real)
                break
        else:
            out.append(text[i])
            i += 1
    return {"text": "".join(out), "hits": hits}


def lint(text):
    """检查真实国家/地名/人名与 AI 腔词，返回违例列表（空列表=干净）。"""
    text = text or ""
    out = []
    for word in REAL_WORLD:
        start = text.find(word)
        while start != -1:
            out.append({"kind": "real_name", "word": word, "index": start})
            start = text.find(word, start + 1)
    for word in AI_TONE:
        start = text.find(word)
        while start != -1:
            out.append({"kind": "ai_tone", "word": word, "index": start})
            start = text.find(word, start + 1)
    out.sort(key=lambda x: (x["index"], x["kind"], x["word"]))
    return out


def _emit(data):
    print(json.dumps(data, ensure_ascii=False, indent=2))


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not argv:
        print("用法：lexicon.py translate|lint|list [文本]")
        return 2
    cmd, rest = argv[0], argv[1:]
    text = " ".join(rest)
    if cmd == "translate":
        _emit(translate(text))
        return 0
    if cmd == "lint":
        bad = lint(text)
        _emit(bad)
        return 1 if bad else 0
    if cmd == "list":
        entries = load_lexicon()
        print("%-4s %-8s %-10s %s" % ("id", "kind", "real", "silicon"))
        for e in entries:
            print("%-4s %-8s %-10s %s" % (e.get("id"), e.get("kind"),
                                          e.get("real"), e.get("silicon")))
        print("合计 %d 条" % len(entries))
        return 0
    print("未知命令：%s（可用 translate / lint / list）" % cmd)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
