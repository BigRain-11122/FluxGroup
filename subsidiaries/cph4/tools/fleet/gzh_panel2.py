#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_panel2.py — 16 席汽车专业群审，三轮：各自判 → 交叉质询 → 决断。

CEO 2026-11-29：「群审现在不够也不专业，去找汽车各方面的专业席位，多找点，
一轮不够可以两轮三轮」＋「尤其要普通用户爱看喜欢看，有自己的思考，但不要太深奥」。

与 gzh_panel.py（七席通用规则）的分工：
  · 七席管"能不能发"（结构/严谨/权威/事实/价值/合规/主张/人签）
  · 本器管"哪个专业的人会挑出什么错"：涂装、HMI、人机、软件、NVH、布置、电气、
    法规、售后、用户研究、成本、对标、人设、可读性、来源、魔鬼代言人、人签
席位定义在 subsidiaries/cph4/fleet/social/gzh/EXPERT-SEATS-v2.json，本器只执行，不写死判据。

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_panel2.py --dir <草稿目录>
  python3 subsidiaries/cph4/tools/fleet/gzh_panel2.py --all            # 审 drafts 下全部
  python3 subsidiaries/cph4/tools/fleet/gzh_panel2.py --all --quarantine  # 连隔离区一起审（负控用）
  python3 subsidiaries/cph4/tools/fleet/gzh_panel2.py --self-test
退出码：0 全过 / 1 有席不过 / 4 自检失败
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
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
sys.path.insert(0, HERE)
GZH = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh")
DRAFTS = os.path.join(GZH, "drafts")
SPEC = os.path.join(GZH, "EXPERT-SEATS-v2.json")

# 普通读者看得见的具体物：把"抽象判断"落地成"你在车上能看到什么"
CONCRETE = ("车顶 门板 中控 屏幕 屏 方向盘 座椅 接缝 螺丝 雨刮 后视镜 扶手 按键 手套箱 "
            "踏板 轮毂 漆面 玻璃 图标 按钮 菜单 标题 副标题 列表 空调 出风口 氛围灯 "
            "仪表 遮阳板 杯架 后备箱 车灯 尾灯 车窗").split()

JARGON = ("光学件 膜厚 交联 折射率 雾度 色阶 亮度预算 视觉语言 设计哲学 品牌基因 "
          "体系化 赋能 闭环 心智 认知负荷 视觉权重 层级体系").split()

PARAM = re.compile(r"\d+\s*(?:℃|°C|微米|μm|um|mm|毫米|MPa|bar|秒|min|小时)\b")


# ---------------------------------------------------------------- 门禁：第一性五条
# CEO 2026-11-29：「也不用这么严，主要还是面对公众号的主力用户群，第一性原理」。
# 公众号主力读者是普通车主/准车主，手机上读三五分钟。他真正在意的只有五件事：
#   ①读得下去（不查词、不喘不过气）②读完记得住一句判断 ③跟我自己的车对得上
#   ④没被编的东西骗 ⑤能给一个自己能做/能查的动作
# 其余 20 个专业席位是"哪里薄弱"的顾问，不进准入——把顾问当门禁，最后只会把稿子
# 改成一封给同行的述职报告，没人看。
GATE5 = [
    ("读得下去", "readable"),
    ("有观点", "opinion"),
    ("跟我有关", "mine"),
    ("不骗人", "honest"),
    ("有用", "actionable"),
]


def gate_readable(body):
    """读得下去：只拦真正的长句堆积，不拦正常的三十来字句。

    2026-12-02 重标：原来「超 40 字的句子占三成即红」是拍出来的，拿对标账号验一下就崩——
    42 号车库 12 篇 1265 句里，超 40 字的占 38%、超 45 字占 30%、超 50 字占 22%。
    也就是说原阈值会把标杆本身判成"读不下去"，而它逼出来的改法（把 25 字以上的句子
    都断开）正好是 CEO 说的"不流畅"：句子碎成一片，读着一直被顿号打断。

    现在按语料标定：超 50 字的尾巴超过 35% 才红（标杆 22%，留一档缓冲），
    中位句长交给成文闸（30-42），两道闸各管一头，不再互相打架。
    """
    why = []
    sents = _sents(body)
    if sents:
        lens = [len(re.sub(r"\s", "", x)) for x in sents]
        tail_ratio = sum(1 for x in lens if x > 50) / len(lens)
        if tail_ratio > 0.35:
            why.append("超长句（50 字以上）占 %.0f%%，标杆是 22%%（长句堆起来手机上读着累）"
                       % (100 * tail_ratio))
    hits = [w for w in JARGON if w in body]
    if len(hits) >= 5:
        why.append("术语 %d 个（%s），普通读者要查词" % (len(hits), "、".join(hits[:3])))
    if re.search(r"赋能|闭环|抓手|链路", body):
        why.append("黑话出现（赋能/闭环/抓手/链路）")
    return (not why), why


def gate_opinion(body):
    why = []
    if not re.search(r"我(选|建议|宁可|更愿意|觉得|的看法)", body):
        why.append("全文没有一句明确判断（读者读完记不住你要说什么）")
    if not re.search(r"代价|牺牲|换来|多花|让掉|白做|才不值得", body):
        why.append("没有取舍代价（只有好处没有代价，读起来像广告）")
    return (not why), why


def gate_mine(body):
    """跟我有关：要么一个日常场景，要么三处以上具体物。"""
    # 2026-12-01 修：原来只认「停车 」带空格和「停车，」，正文写「停车位/停车时」全漏，
    # 而同一个词的其它写法（提车/洗车）都不带空格——这是正则里的笔误，不是判据严。
    scene = re.search(r"提车|洗车|下雨|停车|跑高速|接孩子|倒车|上车|夜里开车", body)
    n_concrete = sum(1 for w in CONCRETE if w in body)
    if scene or n_concrete >= 3:
        return True, []
    return False, ["读者对不上号：既没有日常场景（提车/洗车/下雨/停车），具体物也只有 %d 处"
                   % n_concrete]


def gate_honest(d):
    r1 = subprocess.run([sys.executable, os.path.join(HERE, "gzh_authority_check.py"),
                         "--in", os.path.join(d, "draft.md")],
                        capture_output=True, text=True, timeout=180)
    r2 = subprocess.run([sys.executable, os.path.join(HERE, "gzh_fact_check.py"),
                         "--in", os.path.join(d, "draft.md")],
                        capture_output=True, text=True, timeout=180)
    why = []
    for r, tag in ((r1, "权威闸"), (r2, "事实闸")):
        if r.returncode != 0:
            why += [tag + "：" + ln.strip(" -") for ln in (r.stdout or "").splitlines()
                    if ln.strip().startswith(("FAIL", "- "))][:2]
    return (not why), why


def gate_actionable(body):
    # 2026-12-01 修：原正则要求「你可以」后紧跟动词，而模型写的
    # 「你可以在操作中控屏幕时不断切换菜单」是合格动作却被判红——把判据放宽到
    # 「你可以…（10 字内出现动词）」，不是放松要求，是修掉判据的字面匹配。
    step = bool(re.search(r"(^|\n)\s*(\d[.、)]|第[一二三四五]步)", body)) or \
        bool(re.search(r"你可以(自己)?[^。]{0,10}(量|试|查|看|摸|换|滑|照|算)|照着|自己验|下次.{0,6}(看|摸|试)", body))
    return step, ([] if step else ["读完不知道能做什么：缺一个自己能验/能做的动作"])



def adv_hook(title, body):
    """顾问：开篇有没有钩子。只看两件事，不判好坏——细则由人看。"""
    first = ""
    for ln in body.splitlines():
        ln = ln.strip()
        if ln and not ln.startswith("#"):
            first = ln
            break
    why = []
    if not first:
        return ["没有开篇"]
    if len(re.sub(r"\s", "", first)) > 40:
        why.append("开篇第一句 %d 字，钩子被铺陈盖住了" % len(re.sub(r"\s", "", first)))
    if not any(w in first for w in CONCRETE):
        why.append("开篇没有具体物（车顶/门板/中控/屏幕/座椅），读者抓不住")
    if not re.search(r"却|反而|其实|因为|没想到|结果|不是.{0,16}而是|并不只是|不只是", first):
        why.append("开篇没有反差或冲突（只在介绍，不在勾人）")
    return why


def adv_humor(body):
    """顾问：有没有段子。三法任一即可；机械玩梗另算。"""
    why = []
    # 「像…一样」「像极了」都算类比；把日常物拟人（手机找不到家）也算反差式段子
    metaphor = re.search(r"就像|好比|相当于|像极了|像.{2,14}(一样|似的)|等于把|跟.{2,8}一样|"
                         r"(手机|水杯|钥匙|雨伞|眼镜).{0,6}(找不到|没地方|无处|认生)", body)
    self_dep = re.search(r"我自己也|我也这么干过|我也踩过|我原来也|说实话我也", body)
    reversal = re.search(r"反倒|反而|其实不是|说白了|听着像|说起来挺", body)
    if not (metaphor or self_dep or reversal):
        why.append("通篇没有类比/自嘲/反差，读起来像说明书")
    if re.search(r"yyds|绝了|笑哭|离谱到|绷不住|doge", body):
        why.append("机械玩梗（网络热词代替句子），那是 AI 味不是段子")
    return why



def adv_look(d):
    """顾问：好看体检（首屏密度/段长/小标题长度/金句独立段）。"""
    try:
        import gzh_look
        # 有重排版就看重排版：原稿的分段本来就不适合手机（那是给机器看的）
        f = os.path.join(d, "draft.display.md")
        if not os.path.exists(f):
            f = os.path.join(d, "draft.md")
        md = open(f, encoding="utf-8").read()
        ok, why, _st = gzh_look.check(md)
        return [] if ok else why[:3]
    except Exception as e:  # noqa: BLE001
        return ["好看体检跑不起来：%s" % str(e)[:40]]

def adv_form(dirpath):
    """顾问：最近三篇是不是同一个写法（CEO 2026-11-29「写作要多样化」）。"""
    import glob
    try:
        files = sorted(glob.glob(os.path.join(DRAFTS, "*", "*", "draft.md")),
                       key=os.path.getmtime)[-4:]
    except Exception:
        return []
    seq = []
    for f in files:
        fj = os.path.join(os.path.dirname(f), "FORM.json")
        try:
            seq.append(json.load(open(fj, encoding="utf-8")).get("name"))
        except Exception:
            seq.append(None)
    if len(seq) >= 3 and seq[-3] == seq[-2] == seq[-1] and seq[-1]:
        return ["最近三篇都是%s——换一种骨架，别让读者觉得是同一个模子" % seq[-1]]
    if sum(1 for x in seq if not x) >= 3:
        return ["最近几篇都没有排写法（FORM.json）——排期器没用上，形式会自然趋同"]
    return []

def gate5(d, body):
    out = []
    for label, fn in GATE5:
        if fn == "readable":
            ok, why = gate_readable(body)
        elif fn == "opinion":
            ok, why = gate_opinion(body)
        elif fn == "mine":
            ok, why = gate_mine(body)
        elif fn == "honest":
            ok, why = gate_honest(d)
        else:
            ok, why = gate_actionable(body)
        out.append({"seat": label, "verdict": "PASS" if ok else "FAIL", "why": why})
    return out


def load_spec(path=None):
    return json.load(open(path or SPEC, encoding="utf-8"))


def _text(d):
    p = os.path.join(d, "draft.md")
    return open(p, encoding="utf-8").read() if os.path.exists(p) else ""


def _title(t):
    return t.splitlines()[0][2:].strip() if t.startswith("# ") else ""


def _sents(t):
    body = re.sub(r"(?m)^#.*$", "", t)
    # 2026-12-02 修：图片 Markdown 与署名行不是散文句子，不许计入句长。
    # 实锚：一篇 3 张图的稿子，「超 40 字」比例算成 33% 被判「读得下去」红，
    # 而真正的正文只有 29%——多出来的三句是 ![图注](images/xxx.jpg) 那三行，
    # 每行九十来个字。配图越多越容易被判读不下去，方向完全错了。
    body = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", body)
    body = re.sub(r"(?m)^\s*(图片来源|图片：|图：|来源：|署名：).*$", "", body)
    return [s.strip() for s in re.split(r"[。！？\n]", body) if s.strip()]


def _applies(seat, title, body):
    """这一席是否适用于本篇。**至少命中 2 个词**才算。

    2026-11-29 实锚：漆面稿里写了「光线与我们对视的唯一界面」，一个"界面"就把稿子
    送进了座舱 HMI 席，被判"没讲图标和点击代价"——不是稿子错，是适用性判据太松。
    单字/泛词（界面、屏、字）在中文里到处出现，按一个词放行等于把所有稿子都送去全席。
    """
    cond = seat.get("applies_if") or []
    if "*" in cond:
        return True
    hay = title + "\n" + body
    hits = sum(1 for c in cond if c in hay)
    return hits >= 2


# ---------------------------------------------------------------- 单席判据

def seat_gate(seat, d):
    p = os.path.join(HERE, seat["script"])
    f = os.path.join(d, "draft.md")
    r = subprocess.run([sys.executable, p, "--in", f], capture_output=True, text=True, timeout=180)
    why = [ln.strip() for ln in (r.stdout or "").splitlines() if ln.strip().startswith("FAIL")][:3]
    return r.returncode == 0, why


def seat_terms(seat, title, body):
    hits = [w for w in (seat.get("banned") or []) if w in body]
    return (not hits), (["本席禁用说法：%s" % "、".join(hits)] if hits else [])


def seat_must_ask(seat, title, body):
    """本域必须被回答的问题。判的是**正文**，不是标题。

    2026-11-29 自检实锚：标题写了「清漆和图标」，正文一个字没讲层，原实现按全文匹配
    就判过了——标题点名不等于文章回答了这个问题。
    """
    miss, why = [], []
    body_wo_title = re.sub(r"(?m)^#.*$", "", body)
    for q in seat.get("must_ask") or []:
        if not any(k in body_wo_title for k in q["kw"]):
            miss.append(q)
            why.append("没回答「%s」" % q["q"])
    return (not miss), why


def seat_persona(title, body):
    """人设席：设计师口吻，不是工程师也不是文案。

    CEO 2026-11-29「我只是个设计师，从这些角度去写，略加一些技术常识」
    ＋「尤其要普通用户爱看喜欢看，有自己的思考，但不要太深奥」。
    """
    why = []
    if not re.search(r"我(选|建议|宁可|更愿意|会怎么做|的看法)", body):
        why.append("没有第一人称表态（读起来像说明文，不像一个人在做判断）")
    if PARAM.search(body):
        why.append("出现了工艺参数（%s）——设计师身份不该断言参数" % PARAM.search(body).group(0))
    bad = [w for w in JARGON if w in body]
    if bad:
        why.append("同行腔/术语：%s（普通读者看不懂）" % "、".join(bad[:4]))
    if re.search(r"我曾参与|我的团队|我摸过|我拆过|我量过", body):
        why.append("编造亲历（人设里没有这些经历）")
    return (not why), why


def seat_plain(title, body):
    """可读性席：术语密度、句长、具体物密度。判据都是可复算的数。"""
    why = []
    n_chars = len(re.sub(r"\s", "", body))
    if not n_chars:
        return False, ["空稿"]
    hits = [w for w in JARGON if w in body]
    if len(hits) >= 3:
        why.append("术语过多（%d 个：%s）" % (len(hits), "、".join(hits[:4])))
    sents = _sents(body)
    if sents:
        lens = [len(re.sub(r"\s", "", s)) for s in sents]
        long_ratio = sum(1 for x in lens if x > 35) / len(lens)
        if long_ratio > 0.2:
            why.append("长句（>35 字）占 %.0f%%，普通读者读着累" % (100 * long_ratio))
    n_concrete = sum(1 for w in CONCRETE if w in body)
    need = max(2, n_chars // 400)
    if n_concrete < need:
        why.append("具体物太少（%d 个，%d 字至少要 %d 个）" % (n_concrete, n_chars, need))
    return (not why), why


def seat_devil(title, body):
    """魔鬼代言人：文章有没有把最强反例正面接住，而不是只证不伪。"""
    why = []
    if not re.search(r"也有人|但是|不过|反例|相反|有人说|即便如此", body):
        why.append("没有反例（只证不伪）")
    if not re.search(r"只在|条件是|如果.*成立|这种情况下|不成立|用不上", body):
        why.append("没说清结论的边界条件")
    return (not why), why


def seat_struct(seat, d, body):
    """结构闸：按篇幅选 long/short 模式跑 gzh_article_check。"""
    mode = "long" if len(re.sub(r"\s", "", body)) > 1500 else "short"
    r = subprocess.run([sys.executable, os.path.join(HERE, "gzh_article_check.py"),
                        "--in", os.path.join(d, "draft.md"), "--mode", mode],
                       capture_output=True, text=True, timeout=180)
    why = [ln.strip(" -") for ln in (r.stdout or "").splitlines()
           if ln.strip().startswith(("-  ", "FAIL"))][:3]
    return r.returncode == 0, (why if r.returncode else [])


def seat_claim(d, body):
    """主张席：论点卡五段齐 + 正文能找到反例与代价（复用七席里的同一套判据）。"""
    try:
        import gzh_panel
        return gzh_panel.seat_thesis(d, body, "")
    except Exception as e:  # noqa: BLE001
        return False, ["主张席跑不起来：%s" % str(e)[:60]]


def seat_human(seat, d):
    f = os.path.join(d, seat.get("sign_file") or "SIGNOFF.md")
    if not os.path.exists(f):
        return False, ["没人签：缺 %s（%s 认不了这个）" % (os.path.basename(f), seat["name"])]
    t = open(f, encoding="utf-8").read()
    if not re.search(r"20\d{2}-\d{2}-\d{2}", t):
        return False, ["签字缺日期"]
    return True, []


def judge(seat, d, title, body):
    kind = seat.get("kind")
    if kind == "gate":
        return seat_gate(seat, d)
    if kind == "terms":
        return seat_terms(seat, title, body)
    if kind == "must_ask":
        return seat_must_ask(seat, title, body)
    if kind == "persona":
        return seat_persona(title, body)
    if kind == "plain":
        return seat_plain(title, body)
    if kind == "devil":
        return seat_devil(title, body)
    if kind == "human":
        return seat_human(seat, d)
    if kind == "struct":
        return seat_struct(seat, d, body)
    if kind == "claim":
        return seat_claim(d, body)
    return True, []


# ---------------------------------------------------------------- 三轮

def review(d, spec=None, strict=False):
    """审一篇。默认走**门禁五条**；strict=True 才把 20 席都当门禁（给要打磨的稿用）。"""
    spec = spec or load_spec()
    body = _text(d)
    if not body:
        return {"dir": d, "verdict": "NO-DRAFT", "rounds": []}
    title = _title(body)

    if not strict:
        g = gate5(d, body)
        # 品牌硬拦：CEO 2026-11-29「垃圾品牌不能入场」。
        # 不进五条门禁（那是读者视角），但命中就一票否决——名单由 CEO 定，机器不代判。
        try:
            import gzh_brand
            bh, _u, _m = gzh_brand.check(body)
            if bh:
                g.append({"seat": "品牌席", "verdict": "FAIL",
                          "why": ["命中禁入品牌：%s" % "、".join(bh)]})
        except Exception as e:  # noqa: BLE001
            g.append({"seat": "品牌席", "verdict": "FAIL",
                      "why": ["品牌册读不出来：%s" % str(e)[:40]]})
        adv = []
        for seat in spec["seats"]:
            if seat.get("kind") in ("struct", "gate", "claim", "human"):
                continue
            if not _applies(seat, title, body):
                continue
            ok, why = judge(seat, d, title, body)
            if not ok:
                adv.append("%s：%s" % (seat["name"], "；".join(why)[:80]))
        # 两个纯顾问席（CEO 2026-11-29「有段子 引人」）：只出建议，不拦稿。
        for nm, fn in (("钩子", lambda: adv_hook(title, body)),
                       ("段子", lambda: adv_humor(body)),
                       ("形式", lambda: adv_form(d)),
                       ("好看", lambda: adv_look(d))):
            w = fn()
            if w:
                adv.append("%s：%s" % (nm, "；".join(w)[:100]))
        verdict = "PASS" if all(x["verdict"] == "PASS" for x in g) else "REJECT-FIX"
        # 把结论写回 manifest：指标（过闸率）必须从产物里读，不能从日志里猜
        try:
            mp = os.path.join(d, "manifest.json")
            man = json.load(open(mp, encoding="utf-8")) if os.path.exists(mp) else {}
            man["panel"] = {"verdict": verdict,
                            "failed": [x["seat"] for x in g if x["verdict"] == "FAIL"]}
            man["status"] = "PASS" if verdict == "PASS" else "NEEDS-HUMAN"
            json.dump(man, open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        except Exception:
            pass
        return {"dir": os.path.relpath(d, DRAFTS), "title": title, "verdict": verdict,
                "failed": [x["seat"] for x in g if x["verdict"] == "FAIL"],
                "rounds": [g, [{"group": ["advice"], "level": "NOTE",
                                "why": w} for w in adv[:6]], {"verdict": verdict}],
                "mode": "gate5"}

    # R1：各席独立判，只出本席问题
    r1 = []
    for seat in spec["seats"]:
        if not _applies(seat, title, body):
            r1.append({"seat": seat["id"], "name": seat["name"], "verdict": "NA",
                       "why": ["本题不涉及这一域"]})
            continue
        ok, why = judge(seat, d, title, body)
        r1.append({"seat": seat["id"], "name": seat["name"],
                   "verdict": "PASS" if ok else "FAIL", "why": why})

    # R2：交叉质询——同组里"该覆盖却没覆盖"要单独点出来
    r2 = []
    by_id = {s["seat"]: s for s in r1}
    for grp in spec.get("cross_groups") or []:
        failed = [i for i in grp if by_id.get(i, {}).get("verdict") == "FAIL"]
        na = [i for i in grp if by_id.get(i, {}).get("verdict") == "NA"]
        if len(failed) >= 2:
            r2.append({"group": grp, "level": "RED",
                       "why": "同组 %d 席同时不过：%s —— 建议整段重写，不是逐条修"
                              % (len(failed), "、".join(failed))})
        elif failed:
            r2.append({"group": grp, "level": "AMBER",
                       "why": "%s 不过，同组其余通过——按该席意见改这一段" % "、".join(failed)})
        elif na:
            r2.append({"group": grp, "level": "NOTE",
                       "why": "%s 在本篇不适用（确认不是漏写）" % "、".join(na)})

    # R3：决断
    fails = [s for s in r1 if s["verdict"] == "FAIL"]
    red = [x for x in r2 if x["level"] == "RED"]
    verdict = "PASS" if not fails else ("REJECT-REWRITE" if red else "REJECT-FIX")
    return {"dir": os.path.relpath(d, DRAFTS), "title": title, "verdict": verdict,
            "failed": [s["name"] for s in fails], "rounds": [r1, r2, {"verdict": verdict}]}


def all_dirs(include_quarantine=False):
    out = []
    for root, _dd, files in os.walk(DRAFTS):
        if "draft.md" not in files:
            continue
        if not include_quarantine and "_quarantine" in root:
            continue
        out.append(root)
    return sorted(out)


def self_test():
    fails = []
    spec = load_spec()
    good = {"lanes": [{"id": "paint"}, {"id": "persona"}, {"id": "plain"}, {"id": "devil"}]}
    body = ("# 车身那层亮漆，决定颜色好不好看\n\n"
            "我选薄一点的清漆。摸门板时你能感觉到表面那层亮漆，它决定颜色在光下怎么反。\n"
            "也有人觉得素色漆白车十年只是略黄，看不出差别——这条只在深色金属漆上成立。\n"
            "把车停在车顶能看到高光的地方，斜着看光源是一个点还是一团糊；\n"
            "如果是一团糊，说明这一层没做好，底下色漆再准也白费。代价是薄漆更容易显划痕。\n"
            "我建议先看车顶高光，再看门板接缝。\n")
    t = _title(body)
    for seat in spec["seats"]:
        if seat["id"] not in ("paint", "persona", "plain", "devil"):
            continue
        ok, why = judge(seat, "/tmp", t, body)
        if seat["id"] == "paint" and not ok:
            fails.append("正样被涂装席误杀：%s" % why)
        if seat["id"] == "persona" and not ok:
            fails.append("正样被人设席误杀：%s" % why)
        if seat["id"] == "plain" and not ok:
            fails.append("正样被可读性席误杀：%s" % why)
        if seat["id"] == "devil" and not ok:
            fails.append("正样被魔鬼席误杀：%s" % why)

    # 负控 1：术语堆砌 + 编造亲历，人设席与可读性席必须红
    bad = ("# 清漆的光学件属性\n\n我曾参与某项目的视觉迭代，交联密度与膜厚微米决定雾度。\n"
           "视觉语言体系与设计哲学必须体系化赋能，认知负荷与视觉权重需要闭环心智。\n")
    ok_p, _ = seat_persona(_title(bad), bad)
    ok_pl, _ = seat_plain(_title(bad), bad)
    if ok_p or ok_pl:
        fails.append("负控失效：术语堆砌/编造亲历没被人设席或可读性席拦住")

    # 负控 2：涂装题没回答"哪一层管什么"，涂装席必须红
    drift = "# 清漆和图标\n\n我选简单。图标要统一，按钮要够大，菜单别太深。\n"
    ok_paint, why = seat_must_ask(
        {"must_ask": [{"q": "这几层分别是什么", "kw": ["清漆", "色漆", "中涂", "电泳"]}]},
        _title(drift), drift)
    if ok_paint:
        fails.append("负控失效：涂装题没讲层也没被拦住")

    # 负控 3：只有论点没有反例，魔鬼席必须红
    ok_devil, _ = seat_devil("题", "我选薄的清漆，因为好看。要用好漆。")
    if ok_devil:
        fails.append("负控失效：只证不伪也被判过")

    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 7/7（4 席正样 / 术语堆砌负控 / 跑题负控 / 只证不伪负控）")
    return 0


def print_rec(rec):
    print("%s｜%s｜%s" % (rec["verdict"], rec["title"] or "(无题)", rec["dir"]))
    if not rec.get("rounds"):
        return
    for s in rec["rounds"][0]:
        if s["verdict"] == "FAIL":
            nm = s.get("name") or s.get("seat")
            print("    ✗ %s：%s" % (nm, "；".join(s["why"])[:150]))
    for g in rec["rounds"][1]:
        if g["level"] in ("RED", "AMBER"):
            print("    [R2 %s] %s" % (g["level"], g["why"][:150]))
        elif g["level"] == "NOTE" and rec.get("mode") == "gate5":
            print("    [建议] %s" % g["why"][:140])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=None)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--quarantine", action="store_true", help="连隔离区一起审（负控）")
    ap.add_argument("--strict", action="store_true", help="20 席全部当门禁（打磨期用，准入默认不用）")
    ap.add_argument("--json", default=None, help="把全量结果写成 JSON")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    dirs = [a.dir] if a.dir else (all_dirs(a.quarantine) if a.all else [])
    if not dirs:
        ap.print_help()
        return 1
    recs = []
    for d in dirs:
        rec = review(d, strict=a.strict)
        recs.append(rec)
        print_rec(rec)
    passed = [r for r in recs if r["verdict"] == "PASS"]
    print("\n群审 %d 篇：全过 %d / 退回 %d" % (len(recs), len(passed), len(recs) - len(passed)))
    if a.json:
        json.dump(recs, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("明细：%s" % a.json)
    return 0 if passed or not recs else 1


if __name__ == "__main__":
    sys.exit(main())
