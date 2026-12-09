# -*- coding: utf-8 -*-
"""
m-w4-history · 纪年：用一件「大事」给一段年代命名。确定性、零模型、可复算。

compute(events) -> {
    "eras":        [{"era_id", "name", "start_day", "end_day", "reason_event_id"}, ...],
    "era_count":   N,
    "event_count": 有效事件数,
    "span":        [首日, 末日],
}

规则（B6）：
  冲击分  每件事算一个可复算的分：impact = positive * 1000 + 后果链长 * 10 - (同区当日事件数 - 1) * 5
          - positive  取 weights.positive（0/1/2），没有则 0；候选只收 positive > 0 的事件
          - 后果链长  这条事件在 causes 图上「直接或间接」引出的下游事件数（BFS 去重，环安全）
          - 同区当日  同 region_id、同 day 的事件越多，单件越不突出，按件数扣分
          平手按 (day, id) 升序，保证唯一。
  切段    把「有事件的天」按时间排好，等分成 ≤3 段（段数 = min(3, 天数)）；每段取冲击分最高的
          那件事作该段代表（大事）。
  年代    段即区间：第 i 段 [起, 止]，止 = 下一段起 - 1，最后一段止 = 世界末日；
          首段起 = 世界首日。于是年代首尾相接、不重叠、覆盖全部天数。
  命名    由代表事件的 text 提炼：去占位符、去九区地名（含「洲/区」异体）、去阿拉伯数字、
          只留汉字、截断到 ≤10 字；若清洗后为空，退回该事件的类型短名。

同一份事件流，永远算出同一份纪年：没有随机、没有时钟、没有模型。

CLI：见 cli.py（python modules/m-w4-history/cli.py eras [--json]）。
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
LIVE_EVENTS = os.path.join(ROOT, "modules", "m-w2-clock", "data", "events.jsonl")
SNAPSHOT_EVENTS = os.path.join(HERE, "data", "events.snapshot.jsonl")
REGIONS = os.path.join(ROOT, "modules", "m-w1-regions", "data", "regions.json")

MAX_ERAS = 3          # 至多切几个年代
NAME_MAX = 10         # 年代名至多几个汉字
NAME_MIN = 2          # 短于这个长度就退回类型短名

# 事件类型 → 中文短名（text 清洗后为空时兜底，保证 name 永远是中文、无数字）
TYPE_PHRASE = {
    "build": "营建", "help": "相援", "teach": "传艺", "repair": "修复", "gather": "聚众",
    "weather": "天候", "blackout": "断电", "slip": "失序", "breach": "背约",
}
FALLBACK_NAME = "无名之日"

# 真实国家/地区名：name 里出现即算违规，清洗时一并不留（防御性）
REAL_PLACES = [
    "中国", "美国", "日本", "俄罗斯", "英国", "法国", "德国", "印度",
    "台湾", "香港", "澳门", "北京", "上海", "广州", "深圳",
    "欧洲", "亚洲", "非洲", "美洲",
]

_CJK = re.compile(r"[\u4e00-\u9fff]")
_PLACEHOLDER = re.compile(r"\{[A-Za-z]\}")
_DIGIT = re.compile(r"[0-9]")
_CLAUSE = re.compile(r"[，。、；：！？…—,.!?;:()（）\[\]【】「」『』\"'“”‘’]+")
# 结尾悬空的虚词/介词：去掉，名字才像个名字
_TRAIL = re.compile(r"[把是和与的了让给在从对被就又也都着过]+$")


# ---------------------------------------------------------------- 小工具
def _int(v, default=None):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def _day(e):
    return _int(e.get("day")) if isinstance(e, dict) else None


def _positive(e):
    w = e.get("weights")
    return _int(w.get("positive"), 0) if isinstance(w, dict) else 0


def _event_id(e):
    return str(e.get("id") or "")


# ---------------------------------------------------------------- 读文件
def load_events(path=None):
    """读 events.jsonl：跳过空行与坏行，只收字典。path 缺省时先找真实事件流，再退回快照。"""
    for p in ([path] if path else [LIVE_EVENTS, SNAPSHOT_EVENTS]):
        if p and os.path.exists(p):
            return _read_jsonl(p)
    return []


def _read_jsonl(path):
    out = []
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if isinstance(e, dict):
                out.append(e)
    return out


def load_region_names(path=None):
    """九区地名（含「X洲 → X区」异体 + 真实地名），用来把地名从年代名里剥掉。"""
    names = []
    p = path or REGIONS
    if os.path.exists(p):
        try:
            with open(p, encoding="utf-8-sig") as f:
                rows = json.load(f).get("regions", [])
        except (OSError, ValueError, AttributeError):
            rows = []
        for r in rows if isinstance(rows, list) else []:
            n = r.get("name") if isinstance(r, dict) else None
            if n:
                names.append(n)
    # 事件文本里常见「X洲」写成「X区」的异体
    names += [n[:-1] + "区" for n in names if n.endswith("洲")]
    names += REAL_PLACES
    # 去重保序；长的先剥，避免「新洲」这类子串互相挡
    return sorted(dict.fromkeys(names), key=lambda s: (-len(s), s))


# ---------------------------------------------------------------- 冲击分
def _downstream_counts(events):
    """每个事件在 causes 图上直接/间接引出的下游事件数（BFS 去重，成环安全）。"""
    children = {}
    for e in events:
        for c in (e.get("causes") or []):
            children.setdefault(c, [])
            children[c].append(_event_id(e))
    out = {}
    for e in events:
        eid = _event_id(e)
        seen = set()
        stack = list(children.get(eid, ()))
        while stack:
            x = stack.pop()
            if x in seen:
                continue
            seen.add(x)
            stack.extend(children.get(x, ()))
        out[eid] = len(seen)
    return out


def _density_counts(events):
    """同区当日事件数：键 (region_id, day) → 件数。"""
    dens = {}
    for e in events:
        key = (e.get("region_id"), _day(e))
        dens[key] = dens.get(key, 0) + 1
    return dens


def _impact(e, downstream, density):
    return _positive(e) * 1000 + downstream.get(_event_id(e), 0) * 10 - (density - 1) * 5


# ---------------------------------------------------------------- 命名
def extract_name(text, place_names=None):
    """从事件 text 提炼中文短名：去占位符/地名/阿拉伯数字，取首个分句，只留汉字，≤ NAME_MAX 字。"""
    t = _PLACEHOLDER.sub("", str(text or ""))
    for p in (place_names or []):
        if p:
            t = t.replace(p, "")
    t = _DIGIT.sub("", t)
    # 取第一个分句（到第一个中文标点为止），名字才够短、够醒目
    clauses = [c for c in _CLAUSE.split(t) if _CJK.search(c)]
    t = clauses[0] if clauses else t
    t = "".join(ch for ch in t if _CJK.match(ch))[:NAME_MAX]
    t = _TRAIL.sub("", t)
    if len(t) < NAME_MIN:
        return None  # 交给调用方退回类型短名
    return t


def _name_for(event, place_names):
    name = extract_name(event.get("text"), place_names)
    if name:
        return name
    return TYPE_PHRASE.get(str(event.get("type") or ""), FALLBACK_NAME)


# ---------------------------------------------------------------- 核心
def _split_days(days, n):
    """把有序的天列表等分成 n 段（尽量均匀），返回 [(lo_idx, hi_idx_exclusive), ...]。"""
    total = len(days)
    n = max(1, min(n, total))
    return [(i * total // n, (i + 1) * total // n) for i in range(n)]


def compute(events, place_names=None):
    """从事件流算出年代列表（纯函数；输入顺序不影响结果）。"""
    events = [e for e in (events or []) if isinstance(e, dict) and _day(e) is not None]
    if not events:
        return {"eras": [], "era_count": 0, "event_count": 0, "span": None}

    place_names = load_region_names() if place_names is None else place_names
    downstream = _downstream_counts(events)
    density = _density_counts(events)

    days = sorted({_day(e) for e in events})
    first_day, last_day = days[0], days[-1]

    # 每天的事件（取「代表事件」用）
    by_day = {}
    for e in events:
        by_day.setdefault(_day(e), []).append(e)

    eras = []
    groups = _split_days(days, MAX_ERAS)
    for i, (lo, hi) in enumerate(groups):
        seg_days = days[lo:hi]
        # 该段内冲击分最高的那件事（平手：day 升序、id 升序）
        cand = [e for d in seg_days for e in by_day[d]]
        cand.sort(key=lambda e: (-_impact(e, downstream, density[(e.get("region_id"), _day(e))]),
                                 _day(e), _event_id(e)))
        reason = cand[0]

        start_day = first_day if i == 0 else seg_days[0]
        end_day = last_day if i == len(groups) - 1 else days[hi] - 1
        eras.append({
            "era_id": "era-%02d" % (i + 1),
            "name": _name_for(reason, place_names),
            "start_day": start_day,
            "end_day": end_day,
            "reason_event_id": _event_id(reason),
        })

    return {
        "eras": eras,
        "era_count": len(eras),
        "event_count": len(events),
        "span": [first_day, last_day],
    }


# ---------------------------------------------------------------- 序列化
def render(result):
    """把 compute 的结果渲染成一份可直接贴出的文本。"""
    if not result["eras"]:
        return "纪年 · 还没有任何年代（事件流为空）"
    lines = ["纪年 · 共 %d 个年代 · 第 %d–%d 天 · %d 条事件" % (
        result["era_count"], result["span"][0], result["span"][1], result["event_count"])]
    for era in result["eras"]:
        lines.append("- %s  第 %d–%d 天  %s  (%s)" % (
            era["era_id"], era["start_day"], era["end_day"], era["name"], era["reason_event_id"]))
    return "\n".join(lines)


def dumps(result):
    """规范化的 JSON 文本：同一份结果永远逐字节一致。"""
    return json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True)
