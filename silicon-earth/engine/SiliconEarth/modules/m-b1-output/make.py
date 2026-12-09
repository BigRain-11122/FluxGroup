# -*- coding: utf-8 -*-
"""m-b1-output · 每日日报《今天发生了什么》

把 m-w2-clock 的当日真实事件，加 m-w3-settle 的区域状态，写成一段 3–6 句中文：
    谁做了什么 → 街区因此怎样 → 一句可回访的钩子
不编事、不堆数字、不上模型：同一天同一份事件流，输出逐字节一致。

只认三类输入：
    events.jsonl   当日事件（type / text / region_id / actors / weights）
    regions.json   九区名字
    state.json     区域状态（growing / repairing / dispersing / waiting，仅当日有效）

CLI:
    python modules/m-b1-output/make.py               # 今天的成文日报（段落）
    python modules/m-b1-output/make.py --day 830     # 指定某一天
    python modules/m-b1-output/make.py --oneline     # 旧版一行（≤100 字，原样保留）
    python modules/m-b1-output/make.py --json        # 机读：day / text / sources / oneline

三档输出互不打架：默认是段落；--oneline 走旧的一行；--json 把段落、来源事件与一行一起给出。
"""
import argparse
import json
import os
import re
import sys

import chronicle

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
EVENTS = os.path.join(ROOT, "modules", "m-w2-clock", "data", "events.jsonl")
REGIONS = os.path.join(ROOT, "modules", "m-w1-regions", "data", "regions.json")
PEOPLE = os.path.join(ROOT, "modules", "m-p1-resident", "data", "people.json")
STATE = os.path.join(ROOT, "modules", "m-w3-settle", "data", "state.json")

# 分量：越大越先讲；表里没有的类型按 0 算，仍然算真实事件
TIER = {"blackout": 5, "breach": 5, "slip": 4, "repair": 3, "build": 3, "gather": 3,
        "help": 2, "teach": 2, "weather": 1}

# 别处发生了什么：一句话说清类型，不搬原文，免得同一段里重复
DEED = {
    "build": "有人忙着动手",
    "help": "有人搭了把手",
    "teach": "有人在教旧手艺",
    "repair": "有人把旧线接上",
    "gather": "街上照节日过了",
    "weather": "挨了天气",
    "slip": "有人手一抖",
    "breach": "有人没做到答应的事",
    "blackout": "断了电",
}

# 原文对得上类型才敢复述：对不上（规则改写过、漏了区名）就用类型概述，绝不把别的事安在头上
MARKS = {
    "blackout": ("电",),
    "breach": ("答应", "没做到", "弄丢", "托付", "不再找他", "装作"),
    "slip": ("手一抖", "弄丢", "走神", "返工", "断了"),
    "repair": ("接", "灯", "旧线", "回来"),
    "build": ("街", "墙", "空地", "忙", "东西"),
    "help": ("帮", "送", "来"),
    "teach": ("教", "讲", "上手", "手艺"),
    "weather": ("雨", "电", "太平", "消息", "扫"),
    "gather": ("节", "街", "门口"),
}

# 区域状态：state.json 里的词译成街上听得懂的话
STATE_WORD = {"growing": "人还在往这儿来", "repairing": "旧东西还在修",
              "dispersing": "人还在往外散", "waiting": "还在等一个说法"}

# 钩子：按当日最重的一类事件给，指向明天能回访的那件事
HOOKS = {
    "build": "今天多出来的那点东西，明天还在不在，去看一眼就知道。",
    "help": "被搭过手的那个人，明天会不会也去帮别人。",
    "teach": "教出去的那门旧手艺，明天有没有人接着练。",
    "repair": "接上的旧线牢不牢，要等下一次断电才见分晓。",
    "gather": "这一天过完，{r}的门口还留着扫过的痕迹，明天照旧开门。",
    "weather": "天气过去就过去了，明天再来看看{r}有没有缓过来。",
    "slip": "弄丢的那段记录还在不在，明天来问一句就知道。",
    "breach": "那件答应过却没做到的事，{r}的人还记着，明天来听听有没有下文。",
    "blackout": "灯是亮回来了，下一次断电时这条线还扛不扛得住，要再来看。",
}
DEFAULT_HOOK = "明天再来，这条街上还会有人。"

# 禁词：出现就说明写坏了；事件原文里若混进来，改走类型概述，不搬原文
FORBIDDEN = ("赋能", "闭环", "维度", "首先", "其次", "总之", "值得一提")

# 真实国家/地名/人名不许出现；事件原文里若带着，改走类型概述
REAL_WORLD = ("美国", "中国", "日本", "韩国", "欧洲", "俄罗斯", "英国", "法国", "德国",
              "印度", "联合国", "总统", "首相", "国会", "白宫", "北京", "上海", "东京",
              "纽约", "台北", "香港")

# 旧版一行的动词表：--oneline 原样保留，不跟着改写
ACT = {"build": "动工", "help": "搭手", "teach": "教人", "repair": "修好了", "gather": "过了一天节",
       "weather": "挨着", "slip": "出了错", "breach": "没做到", "blackout": "断了电"}

_CJK = r"\u3400-\u4dbf\u4e00-\u9fff"


# ---------------------------------------------------------------- 小工具
def _int(v, default=None):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def _seq(e):
    """事件序号：E0012 → 12；认不出的 id 排最后。"""
    n = _int(str(e.get("id") or "")[1:]) if e.get("id") else None
    return n if n is not None else 1 << 30


def _cost(e):
    w = e.get("weights")
    return _int(w.get("cost"), 0) if isinstance(w, dict) else 0


def _load_json(path, key, default=None):
    if not path or not os.path.exists(path):
        return default
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f).get(key, default)
    except (OSError, ValueError, AttributeError):
        return default


def _sentences(text):
    """按中文句末标点切句；用来管住 3–6 句，也用来检查原文是不是太长。"""
    out, cur = [], ""
    for ch in text:
        cur += ch
        if ch in "。！？":
            out.append(cur.strip())
            cur = ""
    if cur.strip():
        out.append(cur.strip())
    return [s for s in out if s]


def _polish(text, region_name):
    """展示级清洗：{r} 还原成区名、中文之间的空格去掉、叠句号收成一个；别的一字不动。"""
    t = str(text or "").replace("{r}", region_name)
    t = " ".join(t.split())
    t = re.sub(r"(?<=[%s])\s+(?=[%s])" % (_CJK, _CJK), "", t)
    while "。。" in t:
        t = t.replace("。。", "。")
    t = t.strip()
    if t and t[-1] not in "。！？":
        t += "。"
    return t


def _tainted(text):
    """原文里带着禁词或真实世界名字 → 不搬它，改走类型概述。"""
    return any(w in text for w in FORBIDDEN) or any(w in text for w in REAL_WORLD)


def _matches_type(etype, text):
    """原文得对得上它自己的类型，才拿来当"谁做了什么"；表里没有的类型不设门槛。"""
    marks = MARKS.get(etype)
    return not marks or any(m in text for m in marks)


def _tone(good, bad):
    if good and not bad:
        return "没出岔子，账往好里偏了一点"
    if bad and not good:
        return "不太顺，账往紧里偏"
    if good and bad:
        if good > bad:
            return "好事多过难事，到底还是偏了好一点"
        if bad > good:
            return "好事和难事都有，到底还是欠着一点"
        return "好事和难事各占一头，没往哪边偏"
    return "没什么动静"


# ---------------------------------------------------------------- 读输入
def load_state(day, path=None):
    """区域状态只在 state.json 的 day 与日报当天一致时才用；过期就当没有，不硬拿来充数。"""
    p = path or STATE
    if not os.path.exists(p):
        return {}
    try:
        with open(p, encoding="utf-8-sig") as f:
            doc = json.load(f)
    except (OSError, ValueError):
        return {}
    if _int(doc.get("day")) != _int(day):
        return {}
    out = {}
    for r in doc.get("regions") or []:
        if isinstance(r, dict) and r.get("id"):
            out[r["id"]] = r.get("state")
    return out


# ---------------------------------------------------------------- 成文日报
def report(events, day, regions=None, state=None):
    """→ {"day", "text", "sources"}。sources 只放真正被写进段落的 event_id，顺序即出场顺序。"""
    day = _int(day, 0)
    regions = chronicle.load_regions() if regions is None else regions
    names = {}
    for r in regions or []:
        if isinstance(r, dict) and r.get("id"):
            names[r["id"]] = r.get("name") or r["id"]
    if state is None:
        state = load_state(day)

    today = sorted([e for e in (events or []) if isinstance(e, dict) and _int(e.get("day")) == day],
                   key=_seq)

    # 当天没事：三句，街上照旧，留一句明天再来
    if not today:
        text = ("第%d天，街上照旧。" % day
                + "没人动工，也没人失手，门口的水照旧扫到路沟里。"
                + "明天再来看看，说不定就有人出门。")
        return {"day": day, "text": text, "sources": []}

    # ① 谁做了什么：取当日最重的一件，平手取最早的那件
    idx = 0
    for i in range(1, len(today)):
        if TIER.get(today[i].get("type"), 0) > TIER.get(today[idx].get("type"), 0):
            idx = i
    main = today[idx]
    rid = main.get("region_id")
    rname = names.get(rid, rid or "某处")
    spoken = _polish(main.get("text"), rname)
    if not spoken or _tainted(spoken) or not _matches_type(main.get("type"), spoken):
        spoken = "%s%s。" % (rname, DEED.get(main.get("type"), "有人动了动"))
    sents = _sentences(spoken)[:2]          # 原文最多复述两句，段落才收得住
    spoken = "".join(sents)
    if spoken and spoken[-1] not in "。！？":
        spoken += "。"
    parts = ["第%d天，%s" % (day, spoken)]
    sources = [main.get("id")]

    # ② 街区因此怎样：只看这个区当天自己的好事与难事，再叠一句区域状态
    good = bad = 0
    for e in today:
        if e.get("region_id") == rid:
            if _cost(e) > 0:
                bad += 1
            else:
                good += 1
    s2 = "%s这一日%s" % (rname, _tone(good, bad))
    word = STATE_WORD.get((state or {}).get(rid) or "")
    if word:
        s2 += "，" + word
    parts.append(s2 + "。")

    # ③ 别处也有人动：按分量挑，同一个区只说一次
    order = sorted(range(len(today)),
                   key=lambda i: (-TIER.get(today[i].get("type"), 0), i))
    clauses, used = [], {rid}
    for i in order:
        if i == idx:
            continue
        e = today[i]
        er = e.get("region_id")
        if er in used:
            continue
        used.add(er)
        clauses.append(names.get(er, er or "某处") + DEED.get(e.get("type"), "有人动了动"))
        sources.append(e.get("id"))
        if len(clauses) == 3:
            break
    if clauses:
        parts.append("同一天，" + "，".join(clauses) + "。")

    # ④ 留下明天能回访的钩子：跟着当日最重的那类事走
    hook = HOOKS.get(main.get("type"), DEFAULT_HOOK).replace("{r}", rname)
    parts.append(hook)

    text = "".join(parts)

    # 原文太长时先撤掉别处的补句，不硬截断主句
    while len(text) > 220 and len(parts) > 3:
        parts.pop(-2)
        if len(sources) > 1:
            sources.pop()
        text = "".join(parts)

    return {"day": day, "text": text, "sources": [s for s in sources if s]}


# ---------------------------------------------------------------- 旧版一行（保留）
def oneline(events, day, regions=None, people=None):
    """旧版输出，原样保留给 --oneline：按势力叙事的一句话，≤100 字。"""
    day = _int(day, 0)
    if not events:
        return "第0天：还没有事情发生。"
    today = sorted([e for e in events if isinstance(e, dict) and _int(e.get("day")) == day], key=_seq)
    if not today:
        return "第%d天：这一天什么都没发生。" % day

    rows = chronicle.load_regions() if regions is None else regions
    names = {r["id"]: r["name"] for r in (rows or []) if isinstance(r, dict) and r.get("id")}
    ppl = {p["id"]: p for p in (people if people is not None
                                else (_load_json(PEOPLE, "people", []) or []))
           if isinstance(p, dict) and p.get("id")}

    def who(e):
        p = ppl.get((e.get("actors") or [""])[0], {})
        return p.get("power") or names.get(e.get("region_id"), "某处")

    good = [e for e in today if not _cost(e)]
    bad = [e for e in today if _cost(e)]
    parts = []
    if good:
        parts.append("%s在%s%s" % (who(good[0]), names.get(good[0].get("region_id"), "某处"),
                                   ACT.get(good[0].get("type"), "做事")))
    if len(good) > 1:
        parts.append("%s也%s" % (who(good[1]), ACT.get(good[1].get("type"), "动了")))
    if bad:
        parts.append("%s那边%s" % (who(bad[0]), ACT.get(bad[0].get("type"), "出状况")))
    if not parts:
        parts.append("这一天什么都没发生")
    return ("第%d天：" % day + "；".join(parts) + "。")[:100]


# ---------------------------------------------------------------- CLI
def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="硅基地球 · 每日日报《今天发生了什么》")
    ap.add_argument("--day", type=int, default=None, help="哪一天（默认事件流最大天）")
    ap.add_argument("--oneline", action="store_true", help="旧版一行（≤100 字）")
    ap.add_argument("--json", action="store_true", help="机读：day / text / sources / oneline")
    args = ap.parse_args(argv)

    events = chronicle.load_events(EVENTS)
    day = args.day if args.day is not None else chronicle.latest_day(events)
    rep = report(events, day)
    one = oneline(events, day)

    if args.json:
        payload = {"day": rep["day"], "text": rep["text"], "sources": rep["sources"], "oneline": one}
        print(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
    elif args.oneline:
        print(one)
    else:
        print(rep["text"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
