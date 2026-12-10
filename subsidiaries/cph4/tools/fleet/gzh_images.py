#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_images.py — 配图规划器：先定图位与图注，再谈生成。

CEO 2026-11-29：「配图也要非常讲究 毕竟我是设计师」。
配图最容易犯的错不是图不好看，是**图不承担信息**：放一张氛围图、写一句"示意图"，
读者什么也没多知道，还占了版面。所以本器只做三件事：

  1 按文章结构定图位：首图 + 每个小标题后一处（短篇 2-3 张，长文 4-6 张）
  2 给每张图定类型（结构剖析 / A/B 对比 / 尺度参照 / 局部特写）与**图注一句判断**
  3 输出可直接喂生成工具的提示词（统一视觉语言：深底、单光源、大留白、无字无 logo）

产物：drafts/<日期>/<slug>/IMAGES.json（含图位、类型、图注、prompt、来源占位）

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_images.py --plan <draft.md>
  python3 subsidiaries/cph4/tools/fleet/gzh_images.py --check <IMAGES.json>
  python3 subsidiaries/cph4/tools/fleet/gzh_images.py --self-test
配图分两步（2026-12-01 起）：
  ① 本器只出**图位 + 图注 + prompt**（不做 AI 生图）；
  ② 真实图片由 `gzh_images_fetch.py` 去 Wikimedia Commons / Openverse 找授权明确的图，
    存 `images/` 并落 `IMAGES-SOURCED.json` 与 `CREDITS.md`；找不到就留空写原因。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
def _fg_root():
    """仓库根：向上找 .git（2026-12-09 两条线重排后不再数点点）。"""
    import subprocess as _s
    try:
        o = _s.run(["git", "rev-parse", "--show-toplevel"],
                   cwd=os.path.dirname(os.path.abspath(__file__)),
                   capture_output=True, text=True)
        if o.returncode == 0 and o.stdout.strip():
            return o.stdout.strip().replace("/", os.sep)
    except Exception:
        pass
    return os.path.dirname(os.path.abspath(__file__))
ROOT = _fg_root()
GZH = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh")
SPEC = os.path.join(GZH, "RESEARCH", "KB-IMAGES-v1.json")

STYLE = ("极简工业质感，深灰到黑底，单一侧光源，大面积留白，材质真实（哑光/织物/玻璃/漆面），"
         "无文字无 logo 无人物正脸，像设计评审里的对照图而不是海报")

# 类型判定：题目/段落里出现什么词，就配什么图
_TYPE_HINTS = [
    ("structure", ("层", "结构", "叠", "剖面", "四层", "镀", "膜", "座舱", "中控", "仪表", "驾驶舱")),
    ("compare", ("对比", "不如", "反而", "厚", "薄", "差别", "代价")),
    ("scale", ("尺寸", "多长", "多宽", "厘米", "毫米", "参照", "比例")),
    ("macro", ("光", "反光", "手感", "缝", "质感", "蹭", "摸")),
]


def blocks(md):
    out, buf = [], []
    for ln in md.splitlines():
        if ln.startswith("#"):
            if buf:
                out.append(("p", "\n".join(buf).strip())); buf = []
            out.append(("h" if ln.startswith("## ") else "H", ln.lstrip("# ").strip()))
        elif not ln.strip():
            if buf:
                out.append(("p", "\n".join(buf).strip())); buf = []
        else:
            buf.append(ln.rstrip())
    if buf:
        out.append(("p", "\n".join(buf).strip()))
    return out


def pick_type(text):
    for tid, kws in _TYPE_HINTS:
        if any(k in text for k in kws):
            return tid
    return "macro"


def caption_for(anchor, typ):
    """图注一句判断：优先判断句，其次第一个分句，压到 24 字内，最后写清看哪里。

    2026-11-29 实锚：原来直接截前 24 字，截出「中控台上没有杯架，手机却找不到家，这反常的布局藏」
    ——半句话，读者看不出要看什么；自验段落还会被截成「1. 观察中控倾角…」这种步骤句。
    """
    anchor = re.sub(r"(^|\n)\s*\d[.、)]\s*", r"\1", anchor)   # 去掉编号，步骤句不当图注
    sents = [s.strip() for s in re.split(r"(?<=[。！？])", anchor) if s.strip()]
    cand = [s for s in sents if any(k in s for k in ("不是", "而是", "白做", "差", "决定", "代价", "只剩", "却"))]
    s = (cand[0] if cand else (sents[0] if sents else anchor)).rstrip("。")
    if len(s) > 24:
        parts = re.split(r"[，,；;]", s)
        s = parts[0] if parts and len(parts[0]) >= 8 else s[:24]
    look = {"structure": "看层的顺序", "compare": "看同一处只差这一个变量",
            "scale": "看手指与它的比例", "macro": "看高光边缘"}[typ]
    return "%s——%s" % (s, look)


def plan(path):
    md = open(path, encoding="utf-8").read()

    # 2026-12-02 加：已经有真图的稿子，图位不许重算。
    # 实锚：这篇三张图已经下到 images/ 并写进 IMAGES.json（含作者与许可），
    # READY 阶段又跑了一次本工具，把 IMAGES.json 覆盖回「首图/正文图 1…」的
    # prompt 占位，发布包于是告诉 CEO「图还没生成，只有图注与 prompt」。
    # 真图被自己的工具擦掉，比没有图更糟——所以先认已有记录。
    out0 = os.path.join(os.path.dirname(path), "IMAGES.json")
    if os.path.exists(out0):
        try:
            prev = json.load(open(out0, encoding="utf-8"))
            have = [s for s in (prev.get("slots") or [])
                    if s.get("file") and os.path.exists(
                        os.path.join(os.path.dirname(path), "images", s["file"]))]
            if have:
                prev["draft"] = os.path.relpath(path, ROOT)
                prev["chars"] = len(re.sub(r"\s", "", md))
                json.dump(prev, open(out0, "w", encoding="utf-8"),
                          ensure_ascii=False, indent=1)
                return prev, out0
        except Exception:
            pass
    bs = blocks(md)
    title = next((t for k, t in bs if k == "H"), "")
    heads = [(i, t) for i, (k, t) in enumerate(bs) if k == "h"]
    paras = [t for k, t in bs if k == "p"]
    chars = len(re.sub(r"\s", "", md))
    want = 2 if chars < 900 else (3 if chars < 1600 else 4)

    slots = []
    # 首图：从题目与首段取词
    first = paras[0] if paras else title
    t0 = pick_type(title + first)
    slots.append({"slot": "首图", "after": "标题后", "type": t0,
                  "caption": caption_for(first, t0),
                  "prompt": "%s。主题：%s。%s" % (STYLE, (title or "座舱材质")[:24], "要能一眼看出讲的是哪一层/哪一处")})
    # 正文图：小标题后一处
    for idx, (bi, ht) in enumerate(heads[: want - 1]):
        anchor = next((t for k, t in bs[bi + 1:]
                       if k == "p" and not re.match(r"^\s*\d[.、)]", t)), ht)
        typ = pick_type(ht + anchor)
        slots.append({"slot": "正文图 %d" % (idx + 1), "after": "小标题《%s》后" % ht,
                      "type": typ, "caption": caption_for(anchor, typ),
                      "prompt": "%s。主题：%s。%s" % (STYLE, ht[:24], "要能承担信息：剖面/对比/尺度/特写之一")})
    rec = {"draft": os.path.relpath(path, ROOT), "title": title, "chars": chars,
           "density_ok": 400 * len(slots) <= chars <= 600 * len(slots) + 600,
           "slots": slots,
           "_todo": "每张图补 source（自有/生成/授权）与生成记录；发布时按平台勾 AI 标识"}
    out = os.path.join(os.path.dirname(path), "IMAGES.json")
    json.dump(rec, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return rec, out


def check(path):
    d = json.load(open(path, encoding="utf-8"))
    why = []
    for s in d.get("slots") or []:
        cap = s.get("caption") or ""
        if not cap or len(cap) < 6:
            why.append("%s 缺图注" % s.get("slot"))
        if re.search(r"示意图|来源网络|配图|图片来自", cap):
            why.append("%s 图注没有信息（示意图/来源网络）" % s.get("slot"))
        # 先剥掉统一视觉约束里的否定句（"无文字无 logo 无人物正脸"），否则禁项判据会自己咬自己
        pr = (s.get("prompt") or "")
        for neg in ("无文字无 logo 无人物正脸", "无文字无 logo", "无 logo"):
            pr = pr.replace(neg, "")
        if re.search(r"logo|品牌|正脸|水印", pr, re.I):
            why.append("%s 提示词含禁项" % s.get("slot"))
        if s.get("type") not in ("structure", "compare", "scale", "macro"):
            why.append("%s 类型不合规" % s.get("slot"))
    if not d.get("slots"):
        why.append("没有图位")
    elif not (2 <= len(d["slots"]) <= 6):
        why.append("图位 %d 张（2-6）" % len(d["slots"]))
    return (not why), why


def self_test():
    fails = []
    md = ("# 素色漆难做：一点灰都藏不住\n\n"
          "洗车抬头看车顶，高光里的光源散成一团。\n\n"
          "## 四层里最上面那层决定反光\n\n"
          "色漆定颜色，最外层那层亮漆决定颜色在光下怎么反，厚薄差一档就不一样。\n\n"
          "## 代价是划痕更显眼\n\n"
          "厚一点手感更润，但细划痕更容易聚光。\n")
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "draft.md")
        open(p, "w", encoding="utf-8").write(md)
        rec, out = plan(p)
        if not os.path.exists(out):
            fails.append("没写出 IMAGES.json")
        if not (2 <= len(rec["slots"]) <= 6):
            fails.append("图位数不对：%d" % len(rec["slots"]))
        types = {s["type"] for s in rec["slots"]}
        if not types <= {"structure", "compare", "scale", "macro"}:
            fails.append("出现了不合规类型")
        for s in rec["slots"]:
            if not s["caption"] or "示意图" in s["caption"]:
                fails.append("图注为空或写了示意图")
            if "无文字无 logo" not in s["prompt"]:
                fails.append("提示词缺统一视觉约束")
        ok, why = check(out)
        if not ok:
            fails.append("正样被 check 判红：%s" % why[:2])
        # 负控：把图注改成"示意图"，必须判红
        d = json.load(open(out, encoding="utf-8"))
        d["slots"][0]["caption"] = "示意图"
        json.dump(d, open(out, "w", encoding="utf-8"), ensure_ascii=False)
        ok2, why2 = check(out)
        if ok2:
            fails.append("负控失效：图注写「示意图」也判过")
        # 负控：提示词带品牌名必须判红
        d["slots"][0]["caption"] = "看层的顺序"
        d["slots"][0]["prompt"] = "某品牌 logo 特写"
        json.dump(d, open(out, "w", encoding="utf-8"), ensure_ascii=False)
        if check(out)[0]:
            fails.append("负控失效：提示词带 logo 也判过")
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 5/5（图位2-6/类型合规/图注有信息/统一视觉约束/两个负控能红）")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", default=None)
    ap.add_argument("--check", default=None)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.plan:
        rec, out = plan(a.plan)
        print("图位 %d 张（%d 字）｜%s" % (len(rec["slots"]), rec["chars"], os.path.relpath(out, ROOT)))
        for s in rec["slots"]:
            print("  %-8s %-10s %s" % (s.get("slot") or "-", ("已就位" if s.get("file") else (s.get("type") or "-")), (s.get("caption") or "-")[:40]))
        return 0
    if a.check:
        ok, why = check(a.check)
        print("配图体检：%s" % ("过" if ok else "有问题"))
        for w in why:
            print("  -", w)
        return 0 if ok else 1
    ap.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
