#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""text_clean.py — 出稿前文本净化（质量优先档必备）

为什么需要（2026-11-30 实测）：
  · gemma4:e4b 质量分最高（业务可发 7/9、闸 F1 1.0），但长文里渗出 LaTeX：
      "厚度控制在 $\\pm 0.05 \\text{mm}$ 以内"
  · 短评带 emoji 与营销套话："咱家追求的是「低调奢华有内味儿」😎 别太挑剔了哈。"
  · 这类"格式污染"会让稿子看起来像机器产出，是质量问题，不是速度问题。

做三件事：去 LaTeX/公式、去 emoji、去 markdown 强调符，并报告改了什么。
不做：改事实、改语气（那是模型和作者的事）。
用法：
  python3 subsidiaries/cph4/tools/fleet/text_clean.py "待清洗的文本"
  python3 subsidiaries/cph4/tools/fleet/text_clean.py --self-test
"""
import re
import sys

LATEX_INLINE = re.compile(r"\$[^$]{1,120}\$")
LATEX_CMD = re.compile(r"\\[a-zA-Z]+\{[^}]{0,40}\}")
LATEX_BARE = re.compile(r"\\[a-zA-Z]{2,}")
# emoji 与常见符号区
EMOJI = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F2FF✨😀-🙏]")
MD_EMPHASIS = re.compile(r"\*\*([^*]{1,60})\*\*|\*([^*]{1,60})\*")
MD_HEAD = re.compile(r"^\s{0,3}#{1,6}\s+", re.M)


def clean(text: str) -> dict:
    t = text or ""
    raw_len = len(t)
    removed = []

    def _plain(m):
        """把 $\\pm 0.05 \\text{mm}$ 还原成 ±0.05mm，避免替换后出现'以内以内'这类重复"""
        s = m.group(0)
        plus_minus = "\\pm" in s or "±" in s
        nums = re.findall(r"\d+(?:\.\d+)?", s)
        unit = ""
        mu = re.search(r"\\text\{([^}]+)\}", s)
        if mu:
            unit = mu.group(1).strip()
        else:
            mw = re.search(r"([a-zA-Z]{1,4})\s*\}?$", s)
            if mw:
                unit = mw.group(1)
        core = nums[0] if nums else ""
        if not core:
            return ""
        return ("±" if plus_minus else "") + core + unit

    n = len(LATEX_INLINE.findall(t))
    if n:
        t = LATEX_INLINE.sub(_plain, t)
        removed.append(f"LaTeX公式×{n}→已还原为纯文本")

    n = len(LATEX_CMD.findall(t))
    if n:
        t = LATEX_CMD.sub("", t)
        removed.append(f"LaTeX命令×{n}")

    n = len(LATEX_BARE.findall(t))
    if n:
        t = LATEX_BARE.sub("", t)
        removed.append(f"反斜杠命令×{n}")

    n = len(EMOJI.findall(t))
    if n:
        t = EMOJI.sub("", t)
        removed.append(f"emoji×{n}")

    if MD_EMPHASIS.search(t):
        t = MD_EMPHASIS.sub(lambda m: m.group(1) or m.group(2) or "", t)
        removed.append("markdown强调符")

    if MD_HEAD.search(t):
        t = MD_HEAD.sub("", t)
        removed.append("markdown标题符")

    t = re.sub(r"[ \t]{2,}", " ", t)
    t = re.sub(r"\n{3,}", "\n\n", t).strip()

    return {"text": t, "removed": removed, "chars_before": raw_len,
            "chars_after": len(t), "clean": not removed}


def self_test() -> bool:
    cases = []
    src = "厚度必须控制在 $\\pm 0.05 \\text{mm}$ 以内，否则会看出橘皮。"
    r = clean(src)
    # 口径更新：LaTeX 不是删掉而是还原成纯文本（±0.05mm），数字必须保留
    cases.append(("去LaTeX并还原数字", "$" not in r["text"] and "±0.05mm" in r["text"]))
    cases.append(("保留正文", "厚度必须控制" in r["text"] and "橘皮" in r["text"]))

    src2 = "咱家追求「低调奢华有内味儿」😎 别太挑剔了哈。"
    r2 = clean(src2)
    cases.append(("去emoji", "😎" not in r2["text"] and "别太挑剔" in r2["text"]))

    src3 = "**素色漆**最难做，关键在*平整度*。"
    r3 = clean(src3)
    cases.append(("去markdown", "**" not in r3["text"] and "素色漆" in r3["text"]))

    r4 = clean("素色漆难做，因为没有片材可以藏瑕疵。")
    cases.append(("干净文本不动", r4["clean"] and r4["text"].startswith("素色漆")))

    ok = True
    for name, passed in cases:
        print(("PASS " if passed else "FAIL ") + name)
        ok &= bool(passed)
    print(f"\n自检 {sum(1 for _, p in cases if p)}/{len(cases)}")
    return ok


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        sys.exit(0 if self_test() else 1)
    arg = " ".join(a for a in sys.argv[1:] if not a.startswith("-"))
    if not arg:
        print("用法: python3 subsidiaries/cph4/tools/fleet/text_clean.py \"文本\"  或 --self-test")
        sys.exit(2)
    r = clean(arg)
    print(r["text"])
    print(f"\n[清洗] {r['removed'] or '无需清洗'} | {r['chars_before']}→{r['chars_after']} 字", file=sys.stderr)
