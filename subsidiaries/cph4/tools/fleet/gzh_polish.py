#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_polish.py — 定点打磨：把每篇成稿反复改到闸绿，改坏就回滚。

CEO 2026-12-01：「你自己全流程搞定，每篇成稿都要反复打磨，我可以允许你慢一点，
但质量不能敌」。此前 POLISH 动作只会调 gzh_look --fix（只重排、不改字），
于是「事实/权威/不骗人/有观点/读者价值」这几类红永远原地打转。

本器的分工（三类问题三种工具，不许拿一种糊全部）：
  ① 确定性层（纯 CPU，零编造风险）
     · 结构型计数用阿拉伯数字：三层→3 层、五步→5 步（真实语料就这么写，且撑住数字密度）
     · 删掉编造句：我的团队/我曾参与/我摸过/未核验标准号——整句删除，不补新句子
  ② 模型层（本地 longform 档，定点改段，不是整篇重写）
     · 只把「含问题的那几段」交给模型，其余段原样保留
     · 硬规则写进提示词：不许新增任何数字/单位/百分比/标准号/品牌/亲历
     · 产出后逐段校验：数字只能少不能多、长度 0.5-2.0 倍、不得含履历句式
  ③ 验收层（唯一的接受判据）
     · 改完重跑 admission 闸 + 打分；分数不涨或红点不降 → 原样回滚
     · 每轮留快照，台账落 state/polish.jsonl，供复盘器统计"哪种修法真有效"

为什么不许整篇重写：2026-12-01 实锚——4 篇重写里挂掉的 3 篇全是无素材稿，
整篇重写等于让模型重新编一遍。定点改段能把"新编造"压在极小面上。

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_polish.py --dir <草稿目录> --rounds 3
  python3 subsidiaries/cph4/tools/fleet/gzh_polish.py --all --rounds 2 --budget-s 1800
  python3 subsidiaries/cph4/tools/fleet/gzh_polish.py --report
  python3 subsidiaries/cph4/tools/fleet/gzh_polish.py --self-test
退出码：0 到闸绿 / 1 仍未绿 / 2 参数问题 / 4 自检失败
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = HERE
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
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

GZH = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh")
LEDGER = os.path.join(GZH, "state", "polish.jsonl")
LESSONS = os.path.join(GZH, "state", "gzh-lessons.json")

from gzh_core import gates, metrics, state  # noqa: E402

# 内容类红点：这些座位的问题只能靠改字解决，重排修不了
CONTENT_SEATS = {"事实", "权威", "不骗人", "有观点", "读者价值", "读得下去",
                 "严谨", "跟我有关", "有用", "好看", "结构", "主张"}

# 中文数词 → 阿拉伯数字（只在后面紧跟量词时替换，避免把「一直/一样」改坏）
CN_NUM = {"两": "2", "二": "2", "三": "3", "四": "4", "五": "5",
          "六": "6", "七": "7", "八": "8", "九": "9", "十": "10"}
# 只改"层/步/道/轮"这类结构计数。个/种/次/条/项/处/款/张/根 一律不碰——
# 2026-12-02 实锚：把"一个区域"改成"1 个区域"、把"那一个目标"改成"那 1 个目标"，
# 通篇变成机翻腔，读者一眼看出是机器改的。中文量词前的"一"永远不该数字化。
MEASURE = "层步道轮"
CN_COUNT = re.compile(r"(?<!第)([两二三四五六七八九十])([%s])" % MEASURE)

DIGIT = re.compile(r"\d+(?:\.\d+)?")

# 署名行不是正文段落：断句/断段/并段都不许碰它。
# 2026-12-02 实锚：「图片来源：…CC BY-SA 4.0；中控屏地图…」被按分号切成两段，
# 还在「4.0」后面补了个句号——署名被切碎，CC BY 要求的那句可查信息就断了。
CREDIT_HEAD = ("图片来源", "图片：", "图：", "来源：", "署名：", "Source:", "Credit:")


def _read(path, default=""):
    try:
        return open(path, encoding="utf-8").read()
    except Exception:
        return default


def _write(path, text):
    tmp = path + ".tmp"
    open(tmp, "w", encoding="utf-8").write(text)
    os.replace(tmp, path)


# ---------------------------------------------------------------- 确定性层

def arabic_counts(md):
    """清掉「实测」口径。返回 (新文本, 改动数)。

    2026-12-02 改：不再把结构计数改成阿拉伯数字。

    原来这一步是为了补数字密度（结构闸曾要求 10-40 个/千字），唯一合法来源是
    「本文自己数得出来的结构计数」：三层菜单、五道工序。但改完的结果是
    「电阻屏是2 层透明导电膜」「5 层深的菜单」——中文散文里这个写法就是机翻腔，
    CEO 当天原话「你的文笔非常非常糟糕」，实锚就在这几处。

    而且它的收益早就没了：数字密度下限已从 FAIL 降为 WARN（观点稿天然少数字），
    改成阿拉伯数字不再换来任何通过。**用可读性换一个不判红的警告，这笔买卖不成立。**
    """
    n = 0

    # 「实测」是权威词：写了它就必须有设备/环境/样本/次数，否则等于编（严谨闸 S1）。
    # 模型没有手，这类句子直接改成中性的"试过"，不保留任何实测口径。
    if "实测" in md:
        n = len(re.findall(r"实测", md))
        md = re.sub(r"实测(过)?", "试过", md)
    return md, n


def fix_short_title(md, lo=16, hi=32):
    """标题太短时，用稿子自己的小标题/首句补一个副题。只拼已有的字，不造新词。"""
    lines = md.splitlines()
    if not lines or not lines[0].startswith("# "):
        return md, 0
    title = lines[0][2:].strip()
    if len(title) >= lo:
        return md, 0
    cands = [ln[3:].strip() for ln in lines if ln.startswith("## ")]
    body = "\n".join(ln for ln in lines if not ln.startswith("#"))
    first = re.split(r"[。！？]", body.strip())[0].strip()
    if 8 <= len(first) <= 16:
        cands.append(first)
    for c in cands:
        for sep in ("：", "，"):
            t2 = title + sep + c
            if lo <= len(t2) <= hi:
                lines[0] = "# " + t2
                return "\n".join(lines), 1
    return md, 0


def retitle_to_body(md, lo=16, hi=32):
    """题文不符时，用正文自己的小标题做副题——标题只能描述正文说什么，不能替它许愿。

    2026-12-01 实锚：「为什么高端车才用 AG：一条镀膜线的账」正文讲的是光学原理，
    没有一句成本账；不换题就是永远判跑题，换成正文章节才诚实。
    """
    lines = md.splitlines()
    if not lines or not lines[0].startswith("# "):
        return md, 0
    title = lines[0][2:].strip()
    heads = [ln[3:].strip() for ln in lines if ln.startswith("## ")]
    if not heads:
        return md, 0
    base = re.split(r"[：:]", title)[0].strip()
    for h in heads:
        for t in (base + "：" + h, h, base + "，就是" + h):
            if lo <= len(t) <= hi:
                lines[0] = "# " + t
                return "\n".join(lines), 1
    return md, 0


def split_first_para(md, limit=75):
    """开篇第一段超过 limit 字就按句切成两段。

    注意：这里的"段"必须和好看闸同口径——闸的 paras 是**不以 # 开头**的块。
    2026-12-01 实锚：上一版取 blocks[1]，那其实是紧跟 H1 的小标题块，
    切开的是标题文字，正文 75 字原地不动，闸永远红。
    """
    blocks = md.split("\n\n")
    idx = next((i for i, b in enumerate(blocks) if b.strip() and not b.startswith("#")), None)
    if idx is None:
        return md, 0
    first = blocks[idx]
    if len(re.sub(r"\s", "", first)) <= limit:
        return md, 0
    sents = re.split(r"(?<=[。！？])", first)
    head, cut = "", 0
    for sent in sents:
        if head and len(re.sub(r"\s", "", head + sent)) > limit:
            break
        head += sent
        cut += 1
    if 0 < cut < len(sents):
        rest = "".join(sents[cut:]).strip()
        if len(re.sub(r"\s", "", rest)) >= 15:
            blocks[idx:idx + 1] = [head.strip(), rest]
            return "\n\n".join(blocks), 1
    return md, 0


def limit_front_screen(md, budget=180):
    """首屏（前三段）超过 budget 字就在句号处切开，让手机一屏放得下。

    闸的判据是"前三段合计"，所以只切第一段不管第二三段会一直红（2026-12-01 实锚）。
    """
    blocks = md.split("\n\n")
    idx = [i for i, b in enumerate(blocks) if b.strip() and not b.startswith("#")]
    changed = 0
    for _ in range(4):
        front = idx[:3]
        total = sum(len(re.sub(r"\s", "", blocks[i])) for i in front)
        if total <= budget or not front:
            break
        # 切最长的那一段，取句号处最接近一半的位置
        i = max(front, key=lambda k: len(blocks[k]))
        sents = re.split(r"(?<=[。！？])", blocks[i])
        if len(sents) < 2:
            break
        half = sum(len(s) for s in sents) / 2
        acc, cut = 0, 0
        for k, sent in enumerate(sents):
            acc += len(sent)
            if acc >= half:
                cut = k + 1
                break
        a, b = "".join(sents[:cut]).strip(), "".join(sents[cut:]).strip()
        if len(re.sub(r"\s", "", a)) < 20 or len(re.sub(r"\s", "", b)) < 20:
            break
        blocks[i:i + 1] = [a, b]
        idx = [k for k, x in enumerate(blocks) if x.strip() and not x.startswith("#")]
        changed += 1
    if not changed:
        return md, 0
    return "\n\n".join([b for b in blocks if b.strip()]) + "\n", changed


def split_long_paras(md, limit=110):
    """超过 110 字的段落按句切开（闸的硬线，手机读不完）。"""
    blocks = md.split("\n\n")
    n_changed = 0
    out = []
    for b in blocks:
        if (b.lstrip().startswith("#") or b.lstrip().startswith(CREDIT_HEAD)
                or len(re.sub(r"\s", "", b)) <= limit):
            out.append(b)
            continue
        sents = re.split(r"(?<=[。！？])", b)
        buf = ""
        for sent in sents:
            if buf and len(re.sub(r"\s", "", buf + sent)) > 80:
                out.append(buf.strip())
                buf = sent
                n_changed += 1
            else:
                buf += sent
        if buf.strip():
            out.append(buf.strip())
    return "\n\n".join([b for b in out if b.strip()]) + "\n", n_changed


def fix_headings(md):
    """小标题两件事：去重、删正文里混进来的目录行。

    2026-12-02 校订：原来还有「去残句」一条，做法是把标题截断或整条删掉，
    结果是「## 它不是漆，是长出来的」被判成残句、因为逗号前只有四个字不够截，
    标题被删而正文一字未动——读者看到文章少了一节。判据分不清「的」是残句
    还是名词化，也没有能力补出正确的标题，所以这一条整个撤掉：标题一律原样保留，
    残句问题交给好看闸报红、由人改。机器可以删，不能写；删掉一整节不是删字。
    """
    blocks = md.split("\n\n")
    seen, out, changed = set(), [], 0
    for b in blocks:
        if b.startswith("## "):
            h = b[3:].strip()
            if h in seen:                       # 重复小标题：去掉标题保留内容由排版层处理
                changed += 1
                continue
            if len(h) < 5:
                # 只剩两三个字的标题没有信息量，删掉不会丢一节内容；
                # 五字以上一律保留（判据见函数说明：截不准就不许动）。
                changed += 1
                continue
            seen.add(h)
            out.append("## " + h)
            continue
        # 正文里整行等于标题/目录名 → 删
        line = b.strip()
        if line and not line.startswith("#") and len(line) <= 40 and \
                re.search(r"[：:]", line) and re.search(r"从.*到.*", line):
            changed += 1
            continue
        out.append(b)
    return "\n\n".join(out), changed


def shorten_headings(md, limit=12):
    """小标题超过 12 字就截到 12 字（窄屏折行，闸的硬线）。"""
    n_changed = 0
    out = []
    for b in md.split("\n\n"):
        if b.startswith("## ") and len(b[3:].strip()) > limit:
            h = b[3:].strip()
            cut = re.split(r"[：:，,、]", h)[0]
            h2 = cut[:limit] if len(cut) >= 4 else h[:limit]
            out.append("## " + h2)
            n_changed += 1
        else:
            out.append(b)
    return "\n\n".join(out), n_changed


def dedupe(md, min_len=14):
    """删掉"几乎逐字重复"的句子。返回 (新文本, 删除数)。

    2026-12-02 实锚：补写层把"这种逻辑的改变，让操作者的身份发生了微妙的降级"
    写了两遍，读者一眼就看出是拼接的。按前 14 个汉字判重——中文实词足够判同句。
    """
    def _key(sent):
        return re.sub(r"[^\u4e00-\u9fff]", "", sent)[:14]

    seen, dropped = set(), 0
    out_blocks = []
    for b in md.split("\n\n"):
        if b.startswith("#"):
            out_blocks.append(b)
            continue
        keep = []
        for sent in re.split(r"(?<=[。！？])", b):
            st = sent.strip()
            if len(st) < min_len:
                keep.append(sent)
                continue
            k = _key(st)
            if k and k in seen:
                dropped += 1
                continue
            seen.add(k)
            keep.append(sent)
        body = "".join(keep).strip()
        if body:
            out_blocks.append(body)
    return "\n\n".join(out_blocks).strip() + "\n", dropped


def promote_short(md, need=2):
    """把 ≤20 字、带判断或具体物的句子单独成段（读者要截得到图）。

    2026-12-02 修：原文是 `blocks[i:i+1] = [rest, st]`——不管这句原来在段首、段中
    还是段尾，一律塞到段尾。实锚：段首「那不是屏幕不够灵敏，是它本来就要你用力。」
    被搬到「那一代屏幕叫电阻屏…」后面，两句的因果直接反了，读起来像作者写岔了。

    现在按它在段内的原位置切开：段首的留在段首，段中的夹在中间，段尾的留在段尾。
    """
    import gzh_look
    blocks = md.split("\n\n")
    paras = [i for i, b in enumerate(blocks) if b.strip() and not b.startswith("#")]
    have = sum(1 for i in paras if len(re.sub(r"\s", "", blocks[i])) <= 20)
    moved = 0
    for i in paras:
        if have >= need:
            break
        b = blocks[i]
        sents = re.split(r"(?<=[。！？])", b)
        words = list(gzh_look.CONCRETE) + list(gzh_look.CONCRETE_EXTRA) + ["代价", "我选", "不是", "而是"]
        for k, sent in enumerate(sents):
            st = sent.strip()
            if not (6 <= len(st) <= 22 and any(w in st for w in words)):
                continue
            before = "".join(sents[:k]).strip()
            after = "".join(sents[k + 1:]).strip()
            rest_len = len(re.sub(r"\s", "", before + after))
            if rest_len < 8:
                continue
            blocks[i:i + 1] = [x for x in (before, st, after) if x]
            have += 1
            moved += 1
            break
    return ("\n\n".join(blocks), moved) if moved else (md, 0)


def rebalance_paragraphs(md, target=(45, 70, 95)):
    """段落碎成一地时（中位 <45 字），按 45/70/95 轮换合并相邻短段。

    2026-12-01 实锚：一篇 1800 字的稿被切成 52 段（中位 35 字），好看闸判
    "11 处连续三段长度接近，读起来像念稿"——病根是段太多太齐，不是某一段太长。
    合并时保留 2 个 ≤20 字的短段（闸要求能截图），其余按轮换目标长度归并。
    """
    blocks = md.split("\n\n")
    idx = [i for i, b in enumerate(blocks) if b.strip() and not b.startswith("#")]
    lens = [len(re.sub(r"\s", "", blocks[i])) for i in idx]
    if not lens:
        return md, 0
    lens_sorted = sorted(lens)
    median = lens_sorted[len(lens_sorted) // 2]
    if median >= 45 or len(idx) < 6:
        return md, 0
    # 找两个最短段留作"截图句"；前三段是首屏，一律不并（并了首屏就爆 180 字）
    keep = set(sorted(idx, key=lambda i: len(blocks[i]))[:2]) | set(idx[:3])
    out, buf, k, changed = [], "", 0, 0
    for i in idx:
        if i in keep:
            if buf.strip():
                out.append(buf.strip()); buf = ""
                k += 1
            out.append(blocks[i])
            continue
        buf = (buf + blocks[i]).strip() if buf else blocks[i]
        if len(re.sub(r"\s", "", buf)) >= min(target[k % 3], 100):
            out.append(buf); buf = ""
            k += 1
            changed += 1
    if buf.strip():
        out.append(buf)
        changed += 1
    if changed < 3:
        return md, 0
    heads = [b for b in blocks if b.startswith("#")]
    merged = heads + out if heads else out
    return "\n\n".join(merged).strip() + "\n", changed


def break_flat_trios(md, gap=4):
    """连续三段长度接近就合并其中两段，让段长有起伏（纯排版）。"""
    blocks = md.split("\n\n")
    paras = [i for i, b in enumerate(blocks) if b.strip() and not b.startswith("#")]
    lens = {i: len(re.sub(r"\s", "", blocks[i])) for i in paras}
    changed = 0
    k = 0
    while k + 2 < len(paras):
        trio = paras[k:k + 3]
        vals = [lens.get(i, 0) for i in trio]
        if min(vals) > 20 and max(vals) - min(vals) <= gap:
            # 把中间那段按句切成不等长的两段（40% 处切），立刻拉开长度差
            mid = trio[1]
            sents = re.split(r"(?<=[。！？])", blocks[mid])
            if len(sents) >= 3:
                cut = max(1, len(sents) // 3)
                a_part, b_part = "".join(sents[:cut]).strip(), "".join(sents[cut:]).strip()
                if len(re.sub(r"\s", "", a_part)) >= 10 and len(re.sub(r"\s", "", b_part)) >= 10:
                    blocks[mid:mid + 1] = [a_part, b_part]
                    lens[mid] = len(re.sub(r"\s", "", a_part))
                    changed += 1
                    k += 2
                    continue
            # 切不动就合并前两段
            a, b2 = trio[0], trio[1]
            blocks[a] = blocks[a].rstrip() + "\n\n" + blocks[b2].lstrip()
            blocks[b2] = ""
            lens[a] = vals[0] + vals[1]
            changed += 1
            k += 1
        else:
            k += 1
    if not changed:
        return md, 0
    return "\n\n".join([b for b in blocks if b.strip()]) + "\n", changed


def lift_concrete_opening(md, first_n=6):
    """【2026-12-02 停用】开篇提具体物原来是「把前几段里含具体物的那句搬到最前面」。

    停用理由（当天实锚）：它搬的是**句子**，而句子带因果。「一直到智能手机普及之后，
    车载导航、收银台、医院仪器、工厂操作面板，还大量留着电阻屏。」被搬到文章最前面，
    另一半留在原地——开头凭空出现一句没有上下文的列举，正文断了一处因果。

    本质问题和「模型自由改写」是同一个：重排也是改写。机器看得到「这句含具体物」，
    看不到「这句在替下一句当主语」。开篇缺具体物就交给好看席报 WARN、留给人改，
    或者出稿阶段在提示词里要求，不许事后搬句子。
    """
    return md, 0


def add_heading(md, want=3):
    """小标题不足时，把最长那节里的一行短句提成小标题。不新增一个字，只改层级。"""
    blocks = md.split("\n\n")
    heads = [i for i, b in enumerate(blocks) if b.startswith("## ")]
    if len(heads) >= want:
        return md, 0
    # 找最长的一节
    spans = []
    for k, i in enumerate(heads):
        end = heads[k + 1] if k + 1 < len(heads) else len(blocks)
        spans.append((sum(len(blocks[j]) for j in range(i + 1, end)), i, end))
    if not spans:
        return md, 0
    _size, start, end = max(spans)
    # 这一节里找一行 4-12 字、不带标点的短句当小标题
    for j in range(start + 2, end):
        b = blocks[j].strip()
        if 4 <= len(b) <= 12 and not re.search(r"[。！？，、；]", b):
            blocks[j] = "## " + b
            return "\n\n".join(blocks), 1
    return md, 0


def drop_fabrication(md):
    """整句删掉编造项：履历句、亲历实测句、未核验标准号所在句。

    只删不补——补写就等于用模型再编一遍。删完如果段落空了，整段去掉。
    """
    import gzh_authority_check as A
    removed = []
    out_blocks = []
    for block in md.split("\n\n"):
        if block.lstrip().startswith("#"):
            out_blocks.append(block)
            continue
        sents = re.split(r"(?<=[。！？])", block)
        keep = []
        for s in sents:
            # 「实测」不带口径（设备/环境/样本/次数）＝无口径实测，等于编（严谨闸 S1）。
            bare_measure = ("实测" in s or "试过" in s and "数据" in s) and not re.search(
                r"设备|环境|样本|次数|台车|车型|路测|实验室", s)
            hit = (A.RESUME.search(s) or A.PHYSICAL.search(s)
                   or A.STD.search(s) or A.FAKE_PRECISION.search(s)
                   or A.VAGUE_SRC.search(s) or bare_measure)
            if hit:
                removed.append(s.strip()[:60])
                continue
            keep.append(s)
        rest = "".join(keep).strip()
        if rest:
            out_blocks.append(rest)
    return "\n\n".join(out_blocks).strip() + "\n", removed


# ------------------------------------------------------- 出稿前置：论点卡与素材

SECTION_PAT = {
    "主张": r"(我选|我建议|我的看法|我宁可|我更愿意|我认为)",
    "机制": r"(因为|所以|靠|取决于|才会|才能|一旦)",
    "反例": r"(也有人|但是|不过|相反|不是所有|有人觉得|有人就)",
    "代价": r"(代价|换来|多花|让掉|牺牲|宁可|失去)",
    "自验": r"(你可以|你自己|自己看|对着光|试一次|量一下|摸一下|打开|蹲下)",
    "改法": r"(改成|应该|挪|并到|删掉)",
    "受影响": r"(主驾|副驾|后排|高个|矮个)",
}
SELF_CONTAINED = "本文不含外部统计"
STAT_RE = re.compile(r"\d+(?:\.\d+)?\s*(?:%|％|元|万|亿|kWh|km/h|km|ms|TOPS|nits|kg|倍|分贝|dB|Hz|英寸)")


def has_stats(md):
    """正文里还有没有外部统计型数字（百分比/价格/参数）。有就不能声明自足型。"""
    return bool(STAT_RE.search(md))


def _sentences_of(md):
    body = "\n".join(b for b in md.split("\n\n") if not b.lstrip().startswith("#"))
    out = []
    for s in re.split(r"(?<=[。！？])", body):
        s = s.strip()
        if 10 <= len(s) <= 120:
            out.append(s)
    return out


def ensure_thesis(d, log=print):
    """缺论点卡就从正文反推五段。只允许引用正文已有的判断，不新增主张。

    2026-12-01 实锚：30 篇 POLISH 稿里 10 篇红在「主张」，而论点卡原来只等人工给，
    等于永久卡死。反推是编辑动作不是创作：五段都必须能在正文找到原句（下面用二元组
    做可追溯校验），提炼不出就老实报缺，不许编。
    """
    import gzh_write
    thesis, miss = gzh_write.load_thesis(d)
    if thesis and not miss:
        return True, "已有论点卡"
    md = _read(os.path.join(d, "draft.md"))
    if not md:
        return False, "没有正文"
    title = next((ln[2:].strip() for ln in md.splitlines() if ln.startswith("# ")), "")
    sents = _sentences_of(md)
    got = {}
    for lab, pat in SECTION_PAT.items():
        hit = [s for s in sents if re.search(pat, s)]
        if hit:
            got[lab] = max(hit, key=len)      # 取最长的命中句：信息量通常更大
    if "主张" not in got and title:
        got["主张"] = title + "。"            # 标题常常就是主张
    missing = [lab for lab in SECTION_PAT if lab not in got
               or len(re.sub(r"\s", "", got[lab])) < 8]
    if "主张" not in got:
        return False, "正文里连主张都提炼不出（需人给）"

    body_bg = "".join(ch for ch in md if "\u4e00" <= ch <= "\u9fff")

    def _trace(text):
        s1 = "".join(ch for ch in text if "\u4e00" <= ch <= "\u9fff")
        bgs = {s1[i:i + 2] for i in range(len(s1) - 1)}
        return sum(1 for b in bgs if b in body_bg) >= 2

    kept = {k: v for k, v in got.items() if _trace(v)}
    if "主张" not in kept:                    # 标题兜底也要可追溯
        kept["主张"] = got["主张"]
    # 部分卡也要落盘：只差反例/代价/自验时，下一环 complete_thesis 才有主张可用
    txt = ("# 论点卡：%s\n\n"
           "> 由成稿反推（只提炼正文已有的判断，待人工确认；技术正确性仍归人签）\n\n"
           % (title or os.path.basename(d)))
    for lab in ("主张", "机制", "反例", "代价", "自验"):
        txt += "%s：%s\n" % (lab, kept.get(lab) or "【待补】")
    _write(os.path.join(d, "THESIS.md"), txt)
    miss2 = [x for x in SECTION_PAT if x not in kept]
    if miss2:
        log("  + 论点卡部分反推（缺 %s，交给补写）" % "、".join(miss2))
        return True, "部分反推，缺 %s" % "、".join(miss2)
    log("  + 论点卡已从正文反推（5 段全部可追溯）")
    return True, "已反推论点卡"


FALSIFY_PROMPT = """这篇稿子的主张是：%s
它讲的机制是：%s
正文里反复出现的具体物：%s

按下面四个标签写（缺哪个补哪个，都缺就都写），每段一个标签，段与段之间空一行。硬规则（违反即作废）：
· 不许出现任何数字、百分比、单位、年份
· 不许出现品牌名、车型名、标准编号、人名、地名
· 不许写"我实测/我摸过/我参与过"这类亲历
· 每段 15-60 字，一句话说完

反例：写一个能让上面这个主张站不住的具体情况，必须用「如果…就说明…」的句式
代价：作者为了这个主张放弃了什么，句子必须以「我」开头，并且必须出现"代价/牺牲/换来/让掉"其中一个词
自验：读者今天自己就能做的一个动作，必须写成「你可以…看/摸/试/量/查…」的句式

合格样例（照这个句式写，不许照抄内容）：
【反例】如果换个界面层级它就不卡了，就说明问题不在自定义，而在层级本身。
【代价】我宁可少一个可调的图标位，也不愿意让菜单在滑动时掉帧。
【自验】你可以把壁纸换成深色再滑一遍菜单，看卡顿还在不在。
【边界】写清楚谁可以不管这件事，必须出现"不适合/用不上/如果你只/谁可以不管"其中一个词

【边界】如果你从来不在开车时自己调设置，这篇可以跳过。
【机制】用「因为…所以…」写清中间那一步，必须出现"因为/所以/靠/取决于/一旦"其中一个词
【场景】一个日常用车场景，必须出现"提车/洗车/下雨/停车/跑高速/接孩子/倒车/上车/夜里开车"其中一个词
【改法】一句这个设计该怎么改，必须出现"改成/应该/挪/并到/删掉"其中一个词
【受影响】一句谁受影响最大，必须出现"主驾/副驾/后排/高个/矮个"其中一个词

【机制】因为这个层级把入口收进了二级菜单，所以每次调整都要多一次点击。
【场景】雨夜里开车回家，仪表上那点反光比白天刺眼得多。
【改法】我建议把这个入口并到一级菜单的第二个位置，别让人翻三层。
【受影响】最先受不了的是主驾，堵车时他连换首歌都要低头两次。"""


def _parse_three(text):
    """从模型输出里取「反例/代价/自验」三段。

    三种写法都要认：【反例】正文／[反例]正文／反例：正文。
    2026-12-01 实锚：26b 一律写成【反例】正文，只认「反例：」时三条全丢，
    于是"模型没给全"连报两轮，实际它每条都给了。
    """
    got = {}
    for lab in ("反例", "代价", "自验", "边界", "机制", "场景", "改法", "受影响"):
        alias = "|".join({"边界": "边界|适用边界|谁不用看"}.get(lab, lab).split("|"))
        m = (re.search(r"[【\[]\s*(?:%s)\s*[】\]]\s*([^\n]+)" % alias, text)
             or re.search(r"(?:%s)\s*[：:]\s*([^\n]+)" % alias, text))
        if m:
            got[lab] = m.group(1).strip()
    return got


# 与 gzh_panel2.gate_opinion / gate_actionable 完全同源：打磨器与闸用同一把尺，
# 否则会出现"打磨器说合格、闸说红"的两套结论（2026-12-01 实锚）。
OPINION_PAT = r"我(选|建议|宁可|更愿意|觉得|的看法)"
COST_PAT = r"代价|牺牲|换来|多花|让掉|白做|才不值得"
ACTION_PAT = r"你可以(自己)?[^。]{0,10}(量|试|查|看|摸|换|滑|照|算)|照着|自己验|下次.{0,6}(看|摸|试)"
SCENE_PAT = r"提车|洗车|下雨|停车|跑高速|接孩子|倒车|上车|夜里开车"  # 与 panel2.gate_mine 同源
# 人机席问的是"什么场景下会变成安全问题"，所以场景句最好带夜/雨/高速/堵车/转弯
SCENE_RISK_PAT = r"夜间|夜里|雨|高速|堵车|转弯|匝道"
STEP_PAT = r"(^|\n)\s*(\d[.、)]|第[一二三四五]步)"


def _bad_three(got, need):
    """三段各自的句式硬要求。过不了就是过不了，不许放宽——这三句是读者门禁的入口。"""
    bad = []
    for lab in need:
        s = got.get(lab) or ""
        if not s:
            continue
        if lab == "反例" and not re.search(r"如果|若", s):
            bad.append("反例缺「如果/若」的可证伪句式")
        if lab == "代价" and not (re.search(OPINION_PAT, s) and re.search(COST_PAT, s)):
            bad.append("代价句要同时有「我选/我宁可/我的看法」和一个取舍词")
        if lab == "自验" and not (re.search(ACTION_PAT, s) or re.search(STEP_PAT, s)):
            bad.append("自验句要写成「你可以看/摸/试/量/查…」")
        if lab == "边界" and not re.search(r"不适合|用不上|谁(可以)?不管|只在|如果你只", s):
            bad.append("边界句要写清楚谁可以不管（不适合/用不上/如果你只）")
        if lab == "机制" and not re.search(r"因为|所以|靠|取决于|一旦", s):
            bad.append("机制句要写成因果（因为…所以…）")
        if lab == "场景" and not re.search(SCENE_PAT, s):
            bad.append("场景句要落在日常用车场景上")
        if lab == "场景" and not re.search(SCENE_RISK_PAT, s):
            bad.append("场景句最好带上夜/雨/高速/堵车之一（人机席问的就是这个）")
        if lab == "改法" and not re.search(r"改成|应该|挪|并到|删掉", s):
            bad.append("改法句要出现「改成/应该/挪/并到/删掉」")
        if lab == "受影响" and not re.search(r"主驾|副驾|后排|高个|矮个", s):
            bad.append("受影响句要出现「主驾/副驾/后排/高个/矮个」")
    return bad


def complete_thesis(d, log=print, timeout=180):
    """论点卡缺反例/代价/自验时，让模型只写这三句「论点段」，校验后补进正文。

    为什么允许模型写这三句而仍然不算"编造"：
      · 反例写成「如果…就说明我错了」，这是可证伪条件，是逻辑不是事实；
      · 代价是第一人称取舍，是立场不是事实；
      · 自验是一个动作，读者当场能验，验不了就说明写错了。
    三条校验兜底：不许新增数字/品牌/标准号/亲历，且必须落在这篇的具体物上。
    """
    import gzh_write
    thesis, miss = gzh_write.load_thesis(d)
    md = _read(os.path.join(d, "draft.md"))
    if not md:
        return False, "没有正文"

    # 2026-12-02 停用「把模型写的论点段补进正文」。
    #
    # 实锚：同一篇手稿跑一轮，正文末尾多出一段——
    # 「如果换成手指在大屏幕上直接划动就不容易点错，就说明精度本身限制了设计的自由度，
    #  被困在层层菜单里的最直接受害者是主驾，他在开车时很难精准点中。」
    # 三个问题：①这句中文本身不通（「如果换成…就不容易点错」缺主语）；
    # ②它把主驾写成「最直接受害者」，是原文没有的判断；③它被钉在文末，跟上一段不接。
    #
    # 根因不是模型写得差，是**这一步的位置错了**：反例/代价/自验本来就该长在叙述里，
    # 靠事后往文末钉三段永远接不上。缺这三样应当退回写作阶段重写，
    # 而不是在成品上贴补丁——贴上去的东西读者一眼看得见接缝。
    # 现在只报缺口，不碰正文（宁缺不脏）。
    if True:
        need0 = []
        if not re.search(r"如果[^。]{0,60}就说明", md):
            need0.append("反例")
        if not (re.search(OPINION_PAT, md) and re.search(COST_PAT, md)):
            need0.append("代价")
        if not (re.search(ACTION_PAT, md) or re.search(STEP_PAT, md)):
            need0.append("自验")
        if not need0:
            return True, "三段齐全"
        return False, "正文缺 %s（不自动补写，退回写作阶段重写）" % "、".join(need0)
    # need 按**正文**判，不按论点卡判：卡齐而正文缺句时，闸照样红。
    need = []
    if not re.search(r"如果[^。]{0,60}就说明", md):
        need.append("反例")
    if not (re.search(OPINION_PAT, md) and re.search(COST_PAT, md)):
        need.append("代价")
    if not (re.search(ACTION_PAT, md) or re.search(STEP_PAT, md)):
        need.append("自验")
    if not re.search(r"不适合|用不上|谁(可以)?不管|只在|如果你只", md):
        need.append("边界")
    if not re.search(r"改成|应该|挪|并到|删掉", md):
        need.append("改法")
    if not re.search(r"主驾|副驾|后排|高个|矮个", md):
        need.append("受影响")
    if not thesis or "机制" not in (thesis or {}):
        need.append("机制")
    if not re.search(SCENE_PAT, md):
        need.append("场景")
    if not need:
        return True, "三段齐全"
    claim = (thesis or {}).get("主张") or ""
    mech = (thesis or {}).get("机制") or ""
    if not claim:
        return False, "连主张都没有，先补论点卡"
    concrete = sorted({w for w in gzh_look_concrete() if w in md})[:6]
    # 先跑一次提取（可能只差一段），把已有段落喂进提示词，省得模型重复说
    prompt = FALSIFY_PROMPT % (claim[:200], (mech or "（未写）")[:200],
                                "、".join(concrete) or "（未识别）")
    got, bad = {}, []
    for _attempt in (1, 2):
        ok, text, why = model_rewrite(prompt, timeout=timeout)
        if not ok:
            return False, "补论点段失败：%s" % why[:40]
        got = _parse_three(text)
        bad = _bad_three(got, need)
        if not bad:
            break
        # 记忆里的正法：不过就带命中项重写一次，仍不过就交人
        prompt += ("\n\n上一版不合格：%s。请严格照合格样例的句式重写这三段。"
                   % "；".join(bad))
    if not set(need) <= set(got):
        return False, "模型没给全：%s" % "、".join(x for x in need if x not in got)
    if bad:
        return False, "句式不合格：%s" % "；".join(bad)

    def _clean(s):
        return (not DIGIT.search(s)
                and not re.search(r"[A-Za-z]{2,}", s.replace("HUD", ""))
                and len(s) <= 90)

    bad = [k for k, v in got.items() if not _clean(v)]
    if bad:
        return False, "补的段落不合规（带数字/英文/过长）：%s" % "、".join(bad)

    # 写卡：把模型给的三段并入（保留原有的）
    title = next((ln[2:].strip() for ln in md.splitlines() if ln.startswith("# ")), "")
    allsec = dict(thesis or {})
    allsec.update(got)
    txt = ("# 论点卡：%s\n\n> 由成稿反推 + 补写可证伪条件（反例/代价/自验由模型起草，待人工确认）\n\n"
           % (title or os.path.basename(d)))
    for lab in ("主张", "机制", "反例", "代价", "自验", "边界", "改法", "受影响"):
        if allsec.get(lab):
            txt += "%s：%s\n" % (lab, allsec[lab])
    _write(os.path.join(d, "THESIS.md"), txt)

    # 正文必须能找到这三句（主张席按二元组比对），插在最后一段之前
    blocks = md.split("\n\n")
    add = [got[k] for k in need if got.get(k)]
    # 合成一段再插入：每句各占一段会造出一排等长段，好看闸立刻判"连续三段长度接近"
    # （2026-12-01 实锚：补写 6 句 → 11 处等长三段）。合成一段后由排版层按句切开。
    body = ("\n\n".join(blocks[:-1]) + "\n\n" + "".join(add) + "\n\n" + blocks[-1])
    _write(os.path.join(d, "draft.md"), body.strip() + "\n")
    disp = os.path.join(d, "draft.display.md")
    if os.path.exists(disp):
        os.remove(disp)
    log("  + 论点段补写：%s（已并入正文，待人工确认）" % "、".join(got))
    return True, "补写 %d 段" % len(got)


def gzh_look_concrete():
    try:
        import gzh_look
        return list(gzh_look.CONCRETE) + list(getattr(gzh_look, "CONCRETE_EXTRA", []))
    except Exception:
        return []


def heading_index(drafts_root=None):
    """全库小标题索引：同一句小标题出现在多篇不同题的稿里＝模板串味。

    2026-12-01 实锚：11-28 那批稿里有「家用 MPV，不能只对第二排好」
    「重点工序 100% 全检」「小米工程师管到了哪一步」三句，同时出现在三篇讲
    漆面/HUD 的稿里——那是三篇稿子互相串了，不是任何一篇的问题，打磨修不了。
    """
    root = drafts_root or os.path.join(GZH, "drafts")
    idx = {}
    for day in sorted(os.listdir(root)) if os.path.isdir(root) else []:
        if day.startswith("_") or "quarantine" in day.lower():
            continue                      # 隔离区/归档区不是产线，别把它的稿图当模板
        dp = os.path.join(root, day)
        if not os.path.isdir(dp):
            continue
        for slug in sorted(os.listdir(dp)):
            f = os.path.join(dp, slug, "draft.md")
            if not os.path.isfile(f):
                continue
            md = _read(f)
            h1 = next((ln[2:].strip() for ln in md.splitlines() if ln.startswith("# ")), "")
            for ln in md.splitlines():
                if ln.startswith("## "):
                    idx.setdefault(ln[3:].strip(), []).append((h1, os.path.join(dp, slug)))
    return idx


def _bg(s):
    s = "".join(ch for ch in s if "\u4e00" <= ch <= "\u9fff")
    return {s[i:i + 2] for i in range(len(s) - 1)}


BRAND_TOKENS = ("小米", "YU7", "问界", "M9", "HUD", "MPV", "理想", "比亚迪", "特斯拉",
                "蔚来", "小鹏", "极氪", "华为", "鸿蒙", "苹果", "乐道", "智界")


def _specific_heading(h):
    """这句小标题是不是"带具体对象"的：带品牌/车型，或带数字+工序这类硬对象。

    像「你可以自己验一遍」在 28 篇里都有，那是栏目模板，不是串味；
    像「小米工程师管到了哪一步」出现在讲漆面的稿里，就是串进来的。
    """
    if any(t.lower() in h.lower() for t in BRAND_TOKENS):
        return True
    return bool(re.search(r"\d", h)) and any(w in h for w in ("全检", "工序", "产线", "批次"))


def contaminated(d, idx=None):
    """返回串味的证据（空列表=干净）。"""
    md = _read(os.path.join(d, "draft.md"))
    h1 = next((ln[2:].strip() for ln in md.splitlines() if ln.startswith("# ")), "")
    idx = heading_index() if idx is None else idx
    out = []
    for ln in md.splitlines():
        if not ln.startswith("## "):
            continue
        h = ln[3:].strip()
        if not _specific_heading(h):
            continue
        toks = [t for t in BRAND_TOKENS if t.lower() in h.lower()]
        if toks and any(t.lower() in h1.lower() for t in toks):
            continue                       # 这篇本来就在讲这个对象，不算串
        others = [x for x in idx.get(h, []) if os.path.abspath(x[1]) != os.path.abspath(d)]
        if len(others) >= 1 and len(_bg(h) & _bg(h1)) == 0:
            out.append("小标题「%s」同时出现在《%s》（与本文题目无共同内容）"
                       % (h[:20], others[0][0][:24]))
    return out


def quarantine(d, why, log=print):
    txt = ("# 隔离\n\n日期：%s\n\n原因：%s\n\n"
           "处理：这篇要重写或人工处置，不许自动回产线（state.py 见 QUARANTINE.md 即判 QUARANTINED）。\n"
           % (time.strftime("%Y-%m-%d"), "\n\n".join("- %s" % w for w in why)))
    _write(os.path.join(d, "QUARANTINE.md"), txt)
    log("  ! 已隔离：%s" % why[0][:80])


def ensure_sources(d, log=print):
    """缺素材时：先按知识库匹配；匹配不到且正文已无统计数字，才允许写自足型声明。

    声明是一条真话：写完它，正文里就不许再出现百分比/参数/价格，否则 gzh_score
    会把素材分从 15 打到 6（这条负控已在线上）。
    """
    p = os.path.join(d, "SOURCES.md")
    if os.path.exists(p):
        txt = _read(p)
        md0 = _read(os.path.join(d, "draft.md"))
        # 已有素材但没有可点 URL、正文又没有统计数字 → 按自足型重写。
        # 这样素材分才从 6 回到 15，而且说的是真话（正文确实不含外部统计）。
        if "http" not in txt and not has_stats(md0) and SELF_CONTAINED not in txt:
            _write(p, "# 素材与口径\n\n%s：这篇只讲框架与判断，不引用外部统计数字。\n"
                      "文中出现的数字都是文章自己就能数出来的结构计数（几层、几步、几项）。\n"
                      % SELF_CONTAINED)
            return True, "改为自足型"
        return True, "已有素材"
    md = _read(os.path.join(d, "draft.md"))
    title = next((ln[2:].strip() for ln in md.splitlines() if ln.startswith("# ")), "")
    try:
        import gzh_factory as F
        ents = F.match_entries({"title": title}, F.bank_entries(), top=4)
    except Exception:
        ents = []
    if len(ents) >= 3:
        lines = ["# 素材（知识库匹配，每条带依据 URL）", ""]
        for e, _sc in ents:
            lines.append("- %s｜%s" % ((e.get("说法") or "")[:60], e.get("依据") or ""))
        _write(p, "\n".join(lines) + "\n")
        log("  + 素材：知识库匹配 %d 条" % len(ents))
        return True, "已配 %d 条素材" % len(ents)
    if not has_stats(md):
        _write(p, "# 素材与口径\n\n%s：这篇只讲框架与判断，不引用外部统计数字。\n"
                  "文中出现的数字都是文章自己就能数出来的结构计数（几层、几步、几项）。\n"
                  % SELF_CONTAINED)
        log("  + 素材：正文已无统计数字，按自足型口径登记")
        return True, "自足型"
    return False, "有统计数字但无素材（要检索补源，不许声明自足）"


def unsourced_sentences(md):
    """无出处数字所在的句子（事实闸的 FAIL 行），供模型定点改。"""
    import gzh_fact_check as F
    rows, _st = F.check(md)
    bad, seen = [], set()
    sents = dict(F._sentences(md))
    for r in rows:
        if r["level"] != "FAIL":
            continue
        key = r["value"]
        if key in seen:
            continue
        seen.add(key)
        bad.append({"value": key, "excerpt": sents.get(r["sent"], "")[:120]})
    return bad


# ---------------------------------------------------------------- 模型层

RULES = """硬规则（违反任何一条，这段就作废）：
1. 不许出现任何数字、百分比、单位（不许写 "3 层" "23%" "5 秒" "两成"）。
2. 不许新增事实、标准编号、品牌名、车型名、人物、地点。
3. 不许写"我实测/我摸过/我在某项目/我的团队"这类亲历与履历。
4. 只改我给你的这几段，段数不变，顺序不变，不要加小标题。
5. 保留原段里的具体物（车顶、门板、中控、屏幕、雨刮…），别换成抽象词。
6. 长句断开：一句话不超过 40 字；可以拆成两三句。
7. 需要补观点时，用第一人称判断（我选/我建议/我宁可/我的看法），不要喊口号。"""

# AI 腔一级词的替换表（与 deai_check 的一级词对齐）。只做同义替换，不改意思。
DEAI_MAP = (
    ("底层逻辑", "真正的原因"), ("打造", "做"), ("沉浸式", "整个人被包进去"),
    ("聚焦", "只讲"), ("赋能", "帮上忙"), ("闭环", "从头走到尾"),
    ("抓手", "办法"), ("链路", "环节"), ("对齐", "说清楚"),
    ("维度", "角度"), ("组合拳", "一套办法"), ("降本增效", "省钱省事"),
)


def deai_words(md):
    """词表级去 AI 感：只替换一级词，不动句子结构。返回 (新文本, 改动数)。"""
    n = 0
    out = md
    for a, b in DEAI_MAP:
        if a in out:
            n += out.count(a)
            out = out.replace(a, b)
    return out, n


# 句首是这些词＝它不能独立成句（"…容错引导。让你变成…"），切了就成病句
CONT_WORDS = ("让", "使", "而", "就", "才", "并", "且", "也", "却", "则", "因为", "所以",
              "但是", "不过", "如果", "当", "把", "被", "对", "在", "从", "到")


def repair_breaks(md):
    """把被误切成句的地方接回逗号：X。让… / X。而… / X。所以…

    2026-12-02 实锚：自动断句把「通过容错引导。让你变成一个随意的覆盖者」切成了两句，
    读者一眼看出是机器在断句。断句只许断在能独立成句的地方。
    """
    n = 0
    for w in CONT_WORDS:
        for pat in ("。" + w, "！" + w, "？" + w):
            if pat in md:
                n += md.count(pat)
                md = md.replace(pat, "，" + w)
    return md, n


DANGLING_END = ("时", "后", "前", "时候", "阶段", "情况下", "的话", "当中", "过程中")
COND_START = ("只要", "如果", "若", "一旦", "即便", "哪怕", "虽然", "除非", "只有")


def join_dangling(md):
    """把"时间/条件从句单独成句"的地方接回去。

    实锚（2026-12-02）：「…在过弯或者经过减速带时。这种设计就是一种灾难。」
    「只要手指顺着感觉扫过去。目标就会被触发。」——都是从句被切成独立句，
    读起来像断气。判据：上句以 时/后/前/阶段 结尾，或下句以 只要/如果/一旦 开头。

    2026-12-02 再修：必须**逐段**跑，不能对整篇切句。整篇切的话，一段的最后一句
    和下一段的第一句在列表里是紧挨着的，于是「…在你有没有时间低头。」会被接到
    下一段开头「如果让我在两者之间挑…」——两段并成一段，段落结构被吃掉。
    段落边界本来就是最强的句界，不许跨过去接。
    """
    n = 0
    out_blocks = []
    for block in md.split("\n\n"):
        if not block.strip() or block.lstrip().startswith("#"):
            out_blocks.append(block)
            continue
        sents = re.split(r"(?<=[。！？])", block)
        out = []
        for sent in sents:
            if out and sent.strip():
                prev = out[-1].rstrip()
                prev_body = prev.rstrip("。！？")
                nxt = sent.strip()
                if (prev_body.endswith(DANGLING_END)
                        or nxt.startswith(COND_START)
                        or (prev_body.startswith(COND_START) and nxt.startswith(("就", "那", "也")))) \
                        and len(re.sub(r"\s", "", prev_body)) > 12:
                    out[-1] = prev_body + "，" + nxt
                    n += 1
                    continue
            out.append(sent)
        out_blocks.append("".join(out))
    return "\n\n".join(out_blocks), n


def split_long_sentences(md, limit=40):
    """【2026-12-02 停用】原来把超过 limit 字的句子在逗号/分号处断开。

    停用理由：断句不是排版，是**写作**。中文的逗号是呼吸点，断在哪里决定语气；
    同一个意思断成两句还是三句，读起来是两个人的手笔。机器只按字数断，
    断出来的东西必然合语法、不合语感。

    当天两处实锚：
      · 「一直到智能手机普及之后，车载导航、收银台、医院仪器、工厂操作面板，
         还大量留着电阻屏。」被切成「…工厂操作面板。」+「还大量留着电阻屏。」
        —— 前一句是宾语列举，没有谓语，读者一眼看出是机器断的。
      · 「指甲不导电，不行；普通塑料笔不行；戴着手套不行；湿手容易乱跳。」
        这是四项并列，从分号处断开会把并列拆散。

    长句交给严谨闸的句长起伏（R1）报 WARN，由人改；机器不许替作者断句。
    """
    return md, 0
    n = 0
    out_blocks = []
    for block in md.split("\n\n"):
        if (block.lstrip().startswith("#") or len(block) <= limit
                or block.lstrip().startswith(CREDIT_HEAD)):
            out_blocks.append(block)
            continue
        sents = re.split(r"(?<=[。！？])", block)
        new_sents = []
        for s in sents:
            if len(s) <= limit:
                new_sents.append(s)
                continue
            # 2026-12-02 改：只在分号处断，不在逗号/顿号处断。
            #
            # 实锚（当天改稿）：「一直到智能手机普及之后，车载导航、收银台、医院仪器、
            # 工厂操作面板，还大量留着电阻屏。」这是 45 字，原来在最后一个逗号处切开，
            # 得到「…工厂操作面板。」+「还大量留着电阻屏。」——前一句是宾语列举，
            # 没有谓语，读者一看就知道是机器断的。中文的逗号是呼吸点，不是句界；
            # 在逗号处断句＝替作者改语气，而机器并不知道「还」必须挂在前面的列举上。
            #
            # 分号是真句界，断在那里永远合语法；没有分号就让它长着，
            # 由严谨闸的句长起伏（R1）报 WARN 交人处理，不硬改。
            parts = re.split(r"(?<=[；;])", s)
            buf, pieces = "", []
            for p in parts:
                if buf and len(buf) + len(p) > limit:
                    pieces.append(buf)
                    buf = p
                else:
                    buf += p
            if buf:
                pieces.append(buf)
            if len(pieces) > 1 and all(len(x) >= 6 for x in pieces):
                n += len(pieces) - 1
                fixed = []
                for i, p in enumerate(pieces):
                    p = p.strip()
                    if i < len(pieces) - 1:
                        nxt = pieces[i + 1].strip()[:2]
                        if not any(nxt.startswith(w) for w in CONT_WORDS):
                            p = re.sub(r"[，,；;]$", "。", p)
                    fixed.append(p)
                new_sents.append("".join(fixed))
            else:
                new_sents.append(s)
        out_blocks.append("".join(new_sents))
    return "\n\n".join(b for b in out_blocks if b.strip()) + "\n", n


def scrub_numbers(md, bad=None):
    """删掉含无出处数字的小句（不是整段，也不是让模型重写）。

    2026-12-01 实锚：把这段交给模型自由改写，它会把「100% 全检」改成
    「若批次检测发现色差，整批产品会被报废」——数字没了，事实却多了一条。
    删小句不新增任何东西。
    匹配要容忍数字与单位之间的空格（闸报 "2万"，正文写 "2 万"，精确匹配会全漏）。
    """
    bad = bad if bad is not None else unsourced_sentences(md)
    pats = []
    for b in bad:
        tok = (b.get("value") or "").strip()
        m = re.match(r"([\d.]+)\s*(.*)$", tok)
        if not m:
            continue
        num, unit = m.group(1), m.group(2)
        pats.append(re.compile(re.escape(num) + r"\s*" + re.escape(unit) if unit
                               else re.escape(num) + r"(?!\d)"))
    if not pats:
        return md, []
    acts = []
    out_blocks = []
    for block in md.split("\n\n"):
        if block.lstrip().startswith("#"):
            # 小标题里的无源数字也要清：整句删掉小标题不现实，只摘掉那个数字
            h = block
            for p in pats:
                if p.search(h):
                    h2 = p.sub("", h)
                    h2 = re.sub(r"\s{2,}", " ", h2).strip()
                    if len(h2) > 4:
                        acts.append("小标题摘数字")
                        h = h2
            out_blocks.append(h)
            continue
        sents = re.split(r"(?<=[。！？])", block)
        keep = []
        for s in sents:
            hit = [p.pattern for p in pats if p.search(s)]
            if not hit:
                keep.append(s)
                continue
            clauses = re.split(r"(?<=[，,；;])", s)
            rest = [c for c in clauses if not any(p.search(c) for p in pats)]
            joined = "".join(rest).strip()
            joined = re.sub(r"^[，,；;、\s]+", "", joined)
            if len(re.sub(r"\s", "", joined)) >= 8:
                keep.append(joined)
                acts.append("删小句")
            else:
                acts.append("删整句")
        body = "".join(keep).strip()
        if body:
            out_blocks.append(body)
    return "\n\n".join(out_blocks).strip() + "\n", acts


def build_prompt(blockers, thesis, sources, paras):
    """只给它要改的段落 + 判据 + 论点卡 + 素材。整篇塞进去会诱发整篇重写。"""
    btxt = "\n".join("- [%s] %s" % (b.get("seat"), (b.get("why") or "")[:120])
                     for b in blockers[:10]) or "- （无）"
    ptxt = "\n\n".join("<<<%d>>>\n%s" % (i, t) for i, t in paras)
    return """你是汽车公众号的主笔编辑，读者是普通车主和准车主，手机上看三五分钟。
下面这篇稿子没通过机器闸，请按「要修的红点」逐段改。

要修的红点：
%s

这篇的主张（改稿不许偏离它）：
%s

可引用的事实（除此之外的事实一律不许写）：
%s

要改的段落（编号是段落号，输出必须用同样的 <<<编号>>> 开头）：
%s

%s

直接输出改好的段落，不要解释，不要前言后语。""" % (
        btxt, thesis[:900] or "（这篇没有论点卡，只许做删减与断句，不许补主张）",
        sources[:1200] or "（这篇没有素材，只许删掉数字与亲历，不许补任何事实）",
        ptxt, RULES)


def model_rewrite(prompt, timeout=240):
    """调本地 longform 档。返回 (ok, text, why)。"""
    import llm_client as L
    try:
        r = L.generate(prompt, cls="longform", keep_alive="2m",
                       num_predict=1600, timeout=timeout, think=False)
    except Exception as e:  # noqa: BLE001
        return False, "", "调用异常：%s" % str(e)[:80]
    if not r.get("ok"):
        return False, "", r.get("why") or "模型没产出"
    return True, r.get("text") or "", ""


def parse_patch(text):
    """解析 <<<n>>> 段落。返回 {n: 文本}。"""
    out = {}
    for m in re.finditer(r"<<<(\d+)>>>\s*([\s\S]*?)(?=<<<\d+>>>|$)", text):
        body = m.group(2).strip()
        if body:
            out[int(m.group(1))] = body
    return out


def validate_block(old, new):
    """校验一段改写。返回 (ok, why)。这里是防编造的最后一道，规则要严。"""
    if not new.strip():
        return False, "空段"
    if new.lstrip().startswith("#"):
        return False, "改写里带了小标题"
    lo, hi = 0.45 * len(old), 2.2 * len(old)
    if not (lo <= len(new) <= hi):
        return False, "长度越界 %d→%d" % (len(old), len(new))
    old_nums = set(DIGIT.findall(old))
    new_nums = set(DIGIT.findall(new))
    extra = new_nums - old_nums
    if extra:
        return False, "新增数字 %s" % "、".join(sorted(extra)[:3])
    import gzh_authority_check as A
    for pat, name in ((A.RESUME, "履历"), (A.PHYSICAL, "亲历"),
                      (A.STD, "标准号"), (A.FAKE_PRECISION, "假精度")):
        if pat.search(new) and not pat.search(old):
            return False, "新增%s" % name
    return True, ""


def apply_patch(md, patch):
    """按段落号替换。段落号以 split("\\n\n") 计，标题行不参与。"""
    blocks = md.split("\n\n")
    idx = [i for i, b in enumerate(blocks) if not b.lstrip().startswith("#")]
    changed = 0
    for k, text in patch.items():
        if k < 0 or k >= len(idx):
            continue
        blocks[idx[k]] = text.strip()
        changed += 1
    return "\n\n".join(blocks).strip() + "\n", changed


# ---------------------------------------------------------------- 验收层

def blockers_of(d):
    try:
        g = json.load(open(os.path.join(d, "gates.json"), encoding="utf-8"))
    except Exception:
        return []
    p = (g.get("presets") or {}).get("admission") or {}
    return p.get("blockers") or []


def measure(d):
    """跑闸 + 打分（跳过专家席，专家单独在 strict 阶段跑）。返回 dict。"""
    import gzh_score
    r = gates.run(d, "admission", write=True)
    st = state.infer_stage(d)  # noqa: F841  (刷新状态，供调度器用)
    state.refresh(d, "打磨测量")
    bl = r.get("blockers") or []
    seats = {b.get("seat") for b in bl}
    # 准入一过就把 strict 也跑一遍：否则改完字 strict 结论立刻过期、打磨分归零，
    # 验收会把"编排上正常"的改动判成"分数掉了"并回滚（2026-12-01 实锚）。
    # 群审现在 0.15 秒一轮，刷新的代价可忽略。
    if r.get("verdict") == "PASS":
        try:
            gates.run(d, "strict", write=True)
        except Exception:
            pass
    # 好看属于 strict 档。跑 20 席要几分钟，不适合每轮都跑；但"好看"这一项
    # 用 gzh_look.check 就能判（纯规则、几十毫秒），并进座位集合，
    # 否则重排类改动在验收里永远"没改善"（2026-12-01 实锚：开篇具体物一直修不动）。
    if r.get("verdict") == "PASS":
        try:
            import gzh_look
            disp = os.path.join(d, "draft.display.md")
            src = os.path.join(d, "draft.md")
            # 重排版比正文旧就是旧结论：拿它判好看，正文怎么改都不会变绿
            tgt = disp if (os.path.exists(disp)
                           and os.path.getmtime(disp) >= os.path.getmtime(src)) else src
            ok_look, _why, _st = gzh_look.check(_read(tgt))
            if not ok_look:
                seats.add("好看")
        except Exception:
            pass
    # 20 席里没过的席也并进来：它们问的正是"什么条件下不成立""普通人的场景"，
    # 而这两问正好对应补写层的"边界/场景"两段。群审只跑 0.15 秒，值得每轮都看。
    advice = set()
    if r.get("verdict") == "PASS":
        try:
            import subprocess as _sp
            out = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh", "state",
                               "panel-polish.json")
            _sp.run([sys.executable, os.path.join(TOOLS, "gzh_panel2.py"), "--dir", d,
                     "--strict", "--json", out], capture_output=True, timeout=120)
            j = json.load(open(out, encoding="utf-8"))
            it = j[0] if isinstance(j, list) else j
            advice = set()
            for s2 in (it.get("rounds") or [[]])[0]:
                if isinstance(s2, dict) and s2.get("verdict") == "FAIL":
                    advice.add(s2.get("seat") or "顾问")
        except Exception:
            pass
    s = gzh_score.score(d, cache={d: (0.0, -1)})
    return {"verdict": r.get("verdict"), "blockers": bl,
            "seats": sorted(seats), "advice": sorted(advice if r.get("verdict") == "PASS" else []),
            "score": s.get("总分", 0.0), "detail": s}


def snapshot(d, tag):
    """留快照，最多保留 6 份（稿子多，别把盘吃满）。"""
    box = os.path.join(d, ".polish")
    os.makedirs(box, exist_ok=True)
    dst = os.path.join(box, "%s.md" % tag)
    shutil.copyfile(os.path.join(d, "draft.md"), dst)
    olds = sorted(x for x in os.listdir(box) if x.endswith(".md"))
    for x in olds[:-6]:
        try:
            os.remove(os.path.join(box, x))
        except OSError:
            pass
    return dst


def pick_paragraphs(md, blockers, bad_nums):
    """挑出要改的段：命中无源数字的段 + 超长段 + 开篇。最多 6 段。"""
    blocks = md.split("\n\n")
    idx = [i for i, b in enumerate(blocks) if not b.lstrip().startswith("#")]
    need = set()
    for item in bad_nums:
        ex = item.get("excerpt") or ""
        for k, i in enumerate(idx):
            if ex and ex[:24] in blocks[i]:
                need.add(k)
                break
    for k, i in enumerate(idx):
        b = blocks[i]
        if len(b) > 150 or max((len(s) for s in re.split(r"(?<=[。！？])", b)), default=0) > 60:
            need.add(k)
    if idx and "好看" in {b.get("seat") for b in blockers}:
        need.add(0)
    return sorted(need)[:6]


def load_lessons():
    """复盘器沉淀的"哪种修法有效"，注入提示词，让打磨越跑越准。"""
    try:
        d = json.load(open(LESSONS, encoding="utf-8"))
        tips = d.get("tips") or []
        return "\n".join("- %s" % t for t in tips[:6])
    except Exception:
        return ""


def _better(before, after):
    """验收判据（只有这一条）：不许新增红座位，且座位数降或分数涨。

    2026-12-01 实锚：按"红点条数"验收会接受「删掉一条事实红、换来结构+主张两条红」，
    条数从 8 降到 7，稿子其实更坏。红点是分座位的，只能按座位集合判。
    """
    new_seats = set(after["seats"]) - set(before["seats"])
    if new_seats:
        return False, "新增红座位 %s" % "、".join(sorted(new_seats))
    if len(after["seats"]) < len(before["seats"]):
        return True, "座位 %d→%d" % (len(before["seats"]), len(after["seats"]))
    if after["score"] > before["score"] + 0.05 and len(after["seats"]) <= len(before["seats"]):
        return True, "分数 %.1f→%.1f" % (before["score"], after["score"])
    return False, "没改善（%.1f→%.1f）" % (before["score"], after["score"])


def _not_worse(before, after):
    """层级验收用：不许新增红座位、分数不许掉。只要不更坏就留下改动。

    为什么不是"必须更好"：删掉编造句、断长句这类改动本身是对的，但闸看不见
    （同一篇里还有别的红点压着），按"必须更好"验收会把正确改动一起回滚，
    下一轮再删一遍，永远原地转。
    """
    if set(after["seats"]) - set(before["seats"]):
        return False, "新增红座位 %s" % "、".join(sorted(set(after["seats"]) - set(before["seats"])))
    if after["score"] < before["score"] - 0.05:
        return False, "分数掉了 %.1f→%.1f" % (before["score"], after["score"])
    return True, "ok"


def _no_new_seats(before, after):
    """排版层专用：只要求不新增红座位。纯排版不掉分不掉闸，分数波动不算变坏。"""
    new = set(after["seats"]) - set(before["seats"])
    return (not new), ("新增红座位 %s" % "、".join(sorted(new)) if new else "ok")


def _restore(d, snap):
    """把某一轮某层的快照写回原稿，并作废重排版。"""
    if os.path.exists(snap):
        shutil.copyfile(snap, os.path.join(d, "draft.md"))
        disp = os.path.join(d, "draft.display.md")
        if os.path.exists(disp):
            os.remove(disp)


def drop_strict_cache(d):
    """正文改过之后，旧的 strict 结论就作废了。

    2026-12-01 实锚：打磨把准入修绿了，但 gates.json 里还留着打磨前的 strict 红，
    runner 因此一直派 EDIT，永远走不到 READY——旧结论比没有结论更坏。
    """
    p = os.path.join(d, "gates.json")
    try:
        g = json.load(open(p, encoding="utf-8"))
    except Exception:
        return
    presets = g.get("presets") or {}
    if "strict" in presets:
        presets.pop("strict")
        g["presets"] = presets
        json.dump(g, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def _sidecar_snap(d):
    """记下论点卡/素材的当前内容（None=不存在），回滚时一起还原。

    2026-12-01 实锚：只还原 draft.md 会把本轮写进去的 SOURCES.md 留下——
    一次"自足型"声明留在稿里，下一轮就靠它免掉数字密度与素材两条判据，等于自己给自己发证。
    """
    return {n: (_read(os.path.join(d, n)) if os.path.exists(os.path.join(d, n)) else None)
            for n in ("THESIS.md", "SOURCES.md")}


def _sidecar_restore(d, snap):
    for name, txt in snap.items():
        p = os.path.join(d, name)
        if txt is None:
            if os.path.exists(p):
                os.remove(p)
        else:
            _write(p, txt)


def one_round(d, round_no, log=print, timeout=240, measure_fn=None):
    """跑一轮：确定性层与模型层分别验收、分别回滚。返回 dict。

    为什么分层：两层混在一次验收里，模型层写坏了会把确定性层的成果一起回滚，
    反过来确定性层删掉编造后模型又编回来也看不出来。分层才能知道是哪一步没用。
    """
    measure_fn = measure_fn or measure
    md = _read(os.path.join(d, "draft.md"))
    if not md:
        return {"ok": False, "why": "没有 draft.md"}
    before = measure_fn(d)
    if before["verdict"] == "PASS" and not before["seats"]:
        return {"ok": True, "why": "已过闸且好看也过", "before": before,
                "after": before, "accepted": False}

    tag = "%s-r%d" % (time.strftime("%Y%m%d-%H%M%S"), round_no)
    snap0 = snapshot(d, tag + "-before")
    side0 = _sidecar_snap(d)
    cur = before
    steps, removed, patch = [], [], {}

    # ① 确定性层：删编造 + 计数改阿拉伯数字 + 补论点卡/素材
    new_md, removed = drop_fabrication(md)
    # 删掉"某大厂内部基准数据显示…"这类句子后，邻句借用的来源词会一起消失，
    # 原来被它"担保"的数字立刻变成无源数字（2026-12-01 实锚：删一句 → 事实闸新红）。
    # 所以这一步要级联：删完编造，再把剩下的无源数字清掉。
    new_md, cascade = scrub_numbers(new_md)
    if cascade:
        removed = removed + ["级联清无源数字 %d 处" % len(cascade)]
    new_md, cn = arabic_counts(new_md)
    if removed or cn:
        if removed:
            steps.append("删编造句 %d 句" % len(removed))
        if cn:
            steps.append("计数改阿拉伯数字 %d 处" % cn)
        _write(os.path.join(d, "draft.md"), new_md)
        disp = os.path.join(d, "draft.display.md")
        if os.path.exists(disp):
            os.remove(disp)
    th_ok, th_why = ensure_thesis(d, log=log)
    if th_ok and th_why != "已有论点卡":
        steps.append("论点卡：%s" % th_why)
    need_seats = {"主张", "有观点", "有用", "读者价值", "跟我有关",
                  # 20 席里的顾问问题：边界/场景/机制三段能直接回答它们
                  "paint", "hmi", "user_research", "plain", "devil"}
    if need_seats & (set(cur["seats"]) | set(cur.get("advice") or [])):
        cr_ok, cr_why = complete_thesis(d, log=log)
    else:
        cr_ok, cr_why = True, "三段齐全"
    if cr_ok and cr_why != "三段齐全":
        steps.append("论点段：%s" % cr_why)
    elif not cr_ok:
        steps.append("论点段没补上：%s" % cr_why)
    if removed or cn or (th_ok and th_why != "已有论点卡") or (cr_ok and cr_why != "三段齐全"):
        mid = measure_fn(d)
        okd, whyd = _not_worse(cur, mid)
        if okd:
            cur = mid
            drop_strict_cache(d)
            steps.append("确定性层接受（%s）" % whyd)
        else:
            _restore(d, snap0)
            # 论点卡是元数据（闸会重判），不回滚；素材声明必须跟着正文一起回滚，
            # 否则"自足型"会留在稿里替下一轮免掉两条判据。
            _write(os.path.join(d, "SOURCES.md"), side0.get("SOURCES.md") or "")
            if side0.get("SOURCES.md") is None:
                try:
                    os.remove(os.path.join(d, "SOURCES.md"))
                except OSError:
                    pass
            steps.append("确定性层回滚（%s）" % whyd)
        md = _read(os.path.join(d, "draft.md"))

    # ①' 素材独立成层：自足型声明是前置条件，不该被论点层的回滚带走。
    # 但必须自带护栏——正文一旦还有统计数字，声明立刻撤掉（否则就是自己给自己发证）。
    src_ok, src_why = ensure_sources(d, log=log)
    if src_ok and src_why != "已有素材":
        cur_md = _read(os.path.join(d, "draft.md"))
        src_txt = _read(os.path.join(d, "SOURCES.md"))
        if has_stats(cur_md) and SELF_CONTAINED in src_txt:
            try:
                os.remove(os.path.join(d, "SOURCES.md"))
            except OSError:
                pass
            steps.append("素材撤回（声明后正文仍有统计数字）")
        else:
            steps.append("素材：%s" % src_why)

    # ② 改写层（确定性）：删无源数字小句 → 断长句 → 换 AI 腔一级词
    # 2026-12-01 决策：这一层不再交模型自由改写。实锚是同一段交给 26b，它把
    # 「100% 全检」改成「若批次检测发现色差，整批产品会被报废」——数字没了，
    # 却凭空多了一条原文没有的工艺事实。读感问题用断句解决，事实问题只用删除解决。
    md = _read(os.path.join(d, "draft.md"))
    md2, acts = md, []
    md2, nrb2 = repair_breaks(md2)
    md2, njd = join_dangling(md2)
    md2, ns = split_long_sentences(md2)
    md2, nw = deai_words(md2)
    md2, nt = fix_short_title(md2)
    md2, nh = add_heading(md2)
    bl_now = {b.get("why") or "" for b in (blockers_of(d) or [])}
    if any("题文不符" in w for w in bl_now):
        md2, nrt = retitle_to_body(md2)
    else:
        nrt = 0
    md2, nop = lift_concrete_opening(md2)
    md2, nfp = split_first_para(md2)
    md2, nlp = split_long_paras(md2)
    md2, nhs = shorten_headings(md2)
    md2, nhf = fix_headings(md2)
    md2, ndp = dedupe(md2)
    md2, npr = promote_short(md2)
    md2, nft = break_flat_trios(md2)
    md2, nfs = limit_front_screen(md2)
    md2, nrb = rebalance_paragraphs(md2)
    md2, nlp2 = split_long_paras(md2)
    nlp += nlp2
    md2, nfs2 = limit_front_screen(md2)
    nfs += nfs2
    if acts:
        steps.append("删无源数字 %d 处" % len(acts))
    if ns:
        steps.append("断长句 %d 处" % ns)
    if nrb2:
        steps.append("接回误断 %d 处" % nrb2)
    if njd:
        steps.append("接回从句断句 %d 处" % njd)
    if nw:
        steps.append("换 AI 腔词 %d 处" % nw)
    if nt:
        steps.append("补副题 1 处")
    if nh:
        steps.append("提小标题 1 处")
    if nrt:
        steps.append("按正文换题 1 处")
    if nop:
        steps.append("开篇提具体物 1 处")
    if nfp:
        steps.append("首段断开 1 处")
    if nlp:
        steps.append("断超长段 %d 处" % nlp)
    if nhs:
        steps.append("压小标题 %d 处" % nhs)
    if nhf:
        steps.append("修小标题/删混入标题 %d 处" % nhf)
    if ndp:
        steps.append("删重复句 %d 处" % ndp)
    if npr:
        steps.append("提短句段 %d 处" % npr)
    if nft:
        steps.append("并等长段 %d 处" % nft)
    if nfs:
        steps.append("压首屏 %d 处" % nfs)
    if nrb:
        steps.append("并碎段 %d 处" % nrb)
    if (acts or ns or nw or nt or nh or nop or nfp or nlp or nhs or npr or nft
            or nrt or nfs or nrb or nhf or ndp or nrb2 or njd):
        snapb = snapshot(d, tag + "-b")
        sideb = _sidecar_snap(d)
        _write(os.path.join(d, "draft.md"), md2)
        disp = os.path.join(d, "draft.display.md")
        if os.path.exists(disp):
            os.remove(disp)
        mid2 = measure_fn(d)
        okb, whyb = _no_new_seats(cur, mid2)
        if okb:
            cur = mid2
            drop_strict_cache(d)
            steps.append("改写层接受（%s）" % whyb)
        else:
            _restore(d, snapb)
            _sidecar_restore(d, sideb)
            steps.append("改写层回滚（%s）" % whyb)

    after = measure_fn(d)
    accepted = len(cur["seats"]) < len(before["seats"]) or cur["score"] > before["score"] + 0.05
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "slug": os.path.basename(d),
           "dir": d, "round": round_no, "steps": steps,
           "removed": removed[:5], "patched": sorted(patch),
           "before_score": before["score"], "after_score": after["score"],
           "before_seats": before["seats"], "after_seats": after["seats"],
           "before_advice": before.get("advice") or [], "after_advice": after.get("advice") or [],
           "accepted": accepted}
    rec["why"] = "；".join(steps) or "无可执行改动"
    log("  r%d %s｜%.1f → %.1f｜%s"
        % (round_no, "接受" if accepted else "回滚",
           before["score"], after["score"], rec["why"][:140]))
    try:
        os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
        with open(LEDGER, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception:
        pass
    return {"ok": after["verdict"] == "PASS", "accepted": accepted,
            "before": before, "after": after, "rec": rec, "why": rec["why"]}


def polish(d, rounds=3, budget_s=900, log=print, measure_fn=None, timeout=240,
           hmap=None):
    """反复打磨到闸绿或到预算。返回最终记录。"""
    ev = contaminated(d, hmap)
    if ev and measure_fn is None:
        quarantine(d, ev, log=log)
        return {"dir": d, "quarantined": True, "why": ev,
                "final": {"verdict": "QUARANTINED", "score": 0.0, "blockers": [],
                          "seats": []}}
    t0 = time.time()
    last = None
    for r in range(1, rounds + 1):
        if time.time() - t0 > budget_s:
            log("  预算用尽，停在第 %d 轮" % (r - 1))
            break
        last = one_round(d, r, log=log, measure_fn=measure_fn, timeout=timeout)
        if last.get("why") == "已过闸":
            break
        if not last.get("accepted") and r >= 2:
            log("  连续无改善，停手交人")
            break
        if last.get("ok"):
            break
    fin = measure_fn(d) if measure_fn else measure(d)
    return {"dir": d, "final": fin, "rounds": (last or {}).get("round", 0)}


def report(log=print):
    rows = []
    for r in metrics.scan():
        rows.append((metrics.__dict__.get("x", 0), r))
    out = []
    for _x, r in rows:
        bl = blockers_of(r["dir"])
        out.append({"slug": r["slug"], "day": r["day"], "stage": r["stage"],
                    "blockers": len(bl), "seats": sorted({b.get("seat") for b in bl})})
    out.sort(key=lambda x: (-x["blockers"], x["slug"]))
    log("%-44s %-8s %4s %s" % ("稿", "阶段", "红点", "座位"))
    for x in out:
        log("%-44s %-8s %4d %s" % (x["slug"][:44], x["stage"], x["blockers"],
                                   "、".join(x["seats"])))
    return out


# ---------------------------------------------------------------- 自检

def self_test():
    import tempfile
    fails = []
    # ① 结构计数【不许】改阿拉伯数字（2026-12-02 契约反转），「实测」必须清掉
    t, n = arabic_counts("这套菜单分三层，我一直觉得两层就够，一样好用。")
    if ("3 层" in t) or ("2 层" in t):
        fails.append("还在把结构计数改成阿拉伯数字（机翻腔）：%s" % t)
    if "三层" not in t or "两层" not in t:
        fails.append("把中文计数改坏了：%s" % t)
    if n != 0:
        fails.append("没有实测词却报了改动：n=%d" % n)
    t2, n2 = arabic_counts("我实测过三次，都这样。")
    if "实测" in t2 or n2 != 1:
        fails.append("实测词没清掉：%s（n=%d）" % (t2, n2))
    # ② 删编造：履历句必须删，正常句必须留
    md = ("# 车顶那道光\n\n洗车抬头看车顶，那道光散成一团。\n\n"
          "我的团队在重构某旗舰车型，我摸过刚下线的样车。\n\n"
          "按 ISO 15008:2017 的要求，对比度要够。\n\n"
          "清漆不平，光就散。\n")
    got, removed = drop_fabrication(md)
    if "我的团队" in got or "ISO" in got:
        fails.append("编造句没删掉：%s" % got[:60])
    if "清漆不平" not in got:
        fails.append("删编造时把正常句也删了")
    if len(removed) < 2:
        fails.append("删编造计数不对：%d" % len(removed))
    # ③ 校验层：新增数字/履历必须拒
    ok, why = validate_block("车漆分三层。", "车漆分 3 层，提升 23%。")
    if ok:
        fails.append("新增数字没被拒（%s）" % why)
    ok2, _ = validate_block("洗车抬头看车顶。", "洗车时抬头看车顶，那道光散成一团。")
    if not ok2:
        fails.append("正常改写被误拒")
    ok3, _ = validate_block("车漆要平。", "我的团队实测过，车漆要平。")
    if ok3:
        fails.append("改写里新增履历没被拒")
    # ④ 段落替换只动点名的段
    src = "# 题\n\n第一段。\n\n第二段。\n\n第三段。\n"
    out, ch = apply_patch(src, {1: "第二段改好了。"})
    if ch != 1 or "第二段改好了" not in out or "第一段" not in out or "第三段" not in out:
        fails.append("段落替换越界：%s" % out.replace("\n", "|"))
    # ⑤ 验收必须能回滚：假测量器第一轮变差，第二轮不变
    with tempfile.TemporaryDirectory() as td:
        open(os.path.join(td, "draft.md"), "w", encoding="utf-8").write(
            "# 车顶那道光\n\n我的团队在重构某旗舰车型。\n\n洗车抬头看车顶，那道光散成一团。\n")
        open(os.path.join(td, "THESIS.md"), "w", encoding="utf-8").write("主张：清漆决定那道光\n")
        state = {"n": 0}

        def fake(_d):
            state["n"] += 1
            if state["n"] == 1:          # 第一拍=改动前
                return {"verdict": "FAIL", "blockers": [{"seat": "权威", "why": "编造履历"}],
                        "seats": ["权威"], "score": 40.0, "detail": {}}
            return {"verdict": "FAIL", "blockers": [{"seat": "权威", "why": "编造履历"},
                                                    {"seat": "结构", "why": "改坏了"}],
                    "seats": ["权威", "结构"], "score": 30.0, "detail": {}}

        r = one_round(td, 1, log=lambda *_: None, measure_fn=fake)
        if r.get("accepted"):
            fails.append("变差的改动被接受了（应该回滚）")
        body = open(os.path.join(td, "draft.md"), encoding="utf-8").read()
        if "我的团队" not in body:
            fails.append("回滚没把原稿恢复回来")
        # ⑥ 新增红座位必须拒（条数少但更坏的情况）
        ok_b, why_b = _better({"seats": ["事实", "权威"], "score": 50.0},
                              {"seats": ["事实", "结构", "主张"], "score": 55.0})
        if ok_b:
            fails.append("新增红座位仍被判改善（%s）" % why_b)
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 7/7（计数改写不误伤/删编造不误删/新增数字拒收/"
          "新增履历拒收/段落替换不越界/变差必回滚/新增红座位必拒）")
    return 0


def main(argv):
    ap = argparse.ArgumentParser(description="公众号定点打磨")
    ap.add_argument("--dir", default=None)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--only", default=None)
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--budget-s", type=int, default=900)
    ap.add_argument("--timeout", type=int, default=240)
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return self_test()
    if a.report:
        report()
        return 0
    targets = []
    if a.dir:
        targets = [a.dir]
    elif a.all or a.only:
        for r in metrics.scan():
            if a.only and a.only not in r["slug"]:
                continue
            if not a.all and a.only is None:
                continue
            targets.append(r["dir"])
    if not targets:
        ap.error("要么 --dir，要么 --all/--only")
    green = 0
    for d in targets:
        print("\n== %s" % os.path.basename(d))
        res = polish(d, a.rounds, a.budget_s, timeout=a.timeout)
        f = res["final"]
        print("→ %s｜%.1f 分｜红点 %d（%s）"
              % (f["verdict"], f["score"], len(f["blockers"]), "、".join(f["seats"]) or "-"))
        if f["verdict"] == "PASS":
            green += 1
    print("\n过闸 %d / %d 篇" % (green, len(targets)))
    return 0 if green == len(targets) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
