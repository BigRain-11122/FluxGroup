# -*- coding: utf-8 -*-
"""
director · 节奏导演 v1（B38，承 RimWorld 讲故事者思路：确定性、零模型、无状态）

一句话：每天只突出一件事，旁边最多五件可自取；大事有间隔（N=5），死水有提权（连续 3 天无大事 →
提一件"世界需要"）；同输入同输出——不读盘、不看时钟、不用随机、不改任何入参。

输入（全部只读）
  profile        玩家画像 {familiarity: 0–1, identity: 'visitor'|'resident'|'creator',
                            minutes: 5–60, last_big_event_day: int|None}
  opportunities  今日机会表 = opportunities.build(...) 的输出 {区ID: [机会, ...]}
                 （也吃扁平列表 / {"regions": [...]} / 混进 creative() 的行）
  day            当前公开日（int）
  regions        九区状态：{区ID: (positivity, band)}（agent_core.region_state() 形态）
                 或 {区ID: {"positivity":…, "state":…, "prev_state":…}} 或 {"regions":[…]} 或 [ … ]
                 档位由好到坏：growing < repairing < waiting < dispersing < stalled

输出（固定四个键，不加别的）
  {"focus":   机会 或 None,   # 今日唯一焦点：原条目字段原样 + score / reasons / cls / big
   "side":    [机会, …],      # 旁边可自取：同一排序里焦点之后的前 5 条（同文同人的重复只留一条；同一种类先最多 2 条，不够再补齐）
   "tension": "low" | "mid" | "high",
   "why":     [理由码, …]}    # 决策级理由码（见文末）

规则（顺序即优先级）
  1 时间是硬的   effort 上限 ≤ minutes 才能当焦点；全表都不合时间才退而取最高分（why 记 fallback:over-budget）
  2 大事有间隔   blackout_help(断电) / mediate(背约) / 跌档区的 street_need 是"大事"；
                 今天刚发生（距上次 0 天＝新闻）或距上次 ≥N 天才可当焦点，否则 −100 降权（有别的就轮不到它）
  3 死水有提权   连续 ≥3 天无大事 → 给"最好的那件世界需要类"（street_need / blackout_help / mediate，
                 不在冷却、合时间）+50，让它成为焦点
  4 匹配定名次   身份亲和（creator→partner/创作类；resident→街区/居民自发；visitor→回访/居民自发）
                 + 熟悉度（低→回访、≤5 分钟首动作加分；高→深承诺加分）+ 时间余量 / 区档位轻重微倾斜
  5 并列按内容定序（分数→类→种类→区→称呼→person_id→文案），与输入顺序无关

tension 的含义（今天这个故事有多紧）
  high  焦点本身是大事（断电 / 背约 / 跌档）
  mid   连续 ≥3 天无大事（世界在等人出手，提权已发或无处可提）
  low   平常日子（大事刚过后的喘息，或新世界的头两天）

用法
  from director import direct
  out = direct(profile, table, day, regions)
  python modules/m-v3-interact/src/director.py --identity creator --minutes 20 --familiarity 0.3 [--day N] [--last-big N] [--json]

理由码（why 里的一条，按出现顺序）
  focus=<kind>@<区>:eligible | fallback:over-budget | none:empty-table
  tension=high:focus=big:<名> | tension=mid:quiet=<n>d | tension=low:calm
  tension:quiet=<n>d<3:no-boost | tension:quiet=<n>d≥3→boost=<kind>@<区> | →boost:none-eligible
  tension:cooldown=<gap>d<5:<大事名+大事名>      （被降权的大事类）
  tension:region_drop=<区>:<prev>→<band>,…        （判得出的跌档）
  side=<n>/<剩余候选>:dedup=<n>:kind-cap=<n>       （旁边列表条数 / 填充时跳过的重复数与超种类上限数）
  profile:… / day=…                               （入参被纠偏时的说明）
"""
import copy
import json
import math
import os
import re
import sys

__all__ = ["direct", "effort_range", "region_drops", "classify"]

# ---- 常量：改这里就是改导演的口味；全是确定性数值 ----
N_BIG_GAP = 5             # 大事间隔：距上次大事 ≥N 天才允许"再"成为焦点
QUIET_DAYS = 3            # 连续 ≥N 天无大事 → 提权一件"世界需要"（避免死水）
SIDE_MAX = 5              # 旁边可自取的上限（不刷屏）
SIDE_KIND_CAP = 2         # 旁边列表里同一种类最多几条（含焦点那类），免得五条全是"街区需要人手"
FIRST_ACTION_MIN = 5      # "首动作" = effort 上限 ≤5 分钟
MIN_MINUTES, MAX_MINUTES, DEFAULT_MINUTES = 5, 60, 15
DEFAULT_FAMILIARITY = 0.5
OTHER_AFFINITY = 0.5      # 表里出现导演不认识的种类时的基础亲和

BIG_KINDS = {"blackout_help": "blackout", "mediate": "breach"}    # 机会种类 → 大事名
WORLD_NEED_KINDS = ("street_need", "blackout_help", "mediate")    # "世界需要"类（opportunities 的 B 层）
CREATIVE_KINDS = ("tool", "prop", "sign", "creative")             # creative() 的行 = 创作类
DEEP_CLASSES = ("partner", "creative", "mediate", "street_need")  # 熟悉之后才接的深承诺
BAND_SEVERITY = {"growing": 0, "repairing": 1, "waiting": 2, "dispersing": 3, "stalled": 4}  # CONTRACTS/world.schema.json state_bands
IDENTITIES = ("visitor", "resident", "creator")

IDENTITY_AFFINITY = {
    "visitor":  {"return_visit": 3.0, "resident_intent": 2.0, "blackout_help": 1.0, "mediate": 0.5,
                 "street_need": 0.5, "partner": 0.5, "creative": 1.0, "other": OTHER_AFFINITY},
    "resident": {"resident_intent": 2.5, "street_need": 2.5, "mediate": 2.0, "blackout_help": 2.0,
                 "return_visit": 1.0, "partner": 1.0, "creative": 1.0, "other": OTHER_AFFINITY},
    "creator":  {"partner": 4.0, "creative": 4.0, "resident_intent": 1.0, "street_need": 1.0,
                 "blackout_help": 1.0, "mediate": 0.5, "return_visit": 0.5, "other": OTHER_AFFINITY},
}
W_RETURN_VISIT_LOW = 2.0     # 低熟悉度：回访（有人记得你）
W_FIRST_ACTION_LOW = 1.5     # 低熟悉度：≤5 分钟首动作
W_DEEP_HIGH = 1.0            # 高熟悉度：深承诺（搭档 / 创作 / 调解 / 街区）
W_CREATOR_HINT = 2.0         # creator：带创作意味的居民意图（写下来 / 帮他记）
W_FIT = 0.5                  # 时间余量：越短越优先（很轻，只做并列时的倾向）
W_BAND_URGENCY = 0.5         # 区越差越急（很轻）
OVER_BUDGET_PENALTY = -20.0  # 超出时间预算：不当焦点（全表都超才退而取之），旁边也排后
COOLDOWN_PENALTY = -100.0    # 大事冷却中：有别的就轮不到它
STAGNATION_BOOST = 50.0      # 死水提权：直接成为焦点
FRESH_BONUS = 6.0            # 今天刚发生的大事＝新闻：优先成为当日故事

_CREATIVE_TEXT = ("写下来", "帮他记", "作品", "创作")
_NUM = re.compile(r"\d+(?:\.\d+)?")


# ---------------------------------------------------------------- 解析
def effort_range(opp):
    """→ (lo, hi) 分钟；(None, None) = 解析不了。
    '5 分钟'→(5,5) · '5–10 分钟'→(5,10) · '约 1 分钟'→(1,1) · '1 小时'→(60,60) · 数值 7→(7,7) · (15,30)→(15,30)。"""
    e = opp.get("effort") if isinstance(opp, dict) else None
    if isinstance(e, bool):
        return (None, None)
    if isinstance(e, (int, float)):
        v = float(e)
        return (v, v) if math.isfinite(v) and v >= 0 else (None, None)
    if isinstance(e, (list, tuple)) and len(e) == 2 and all(
            isinstance(x, (int, float)) and not isinstance(x, bool) for x in e):
        a, b = sorted(float(x) for x in e)
        return (a, b)
    if isinstance(e, str):
        nums = [float(x) for x in _NUM.findall(e)]
        if not nums:
            return (None, None)
        if "小时" in e or re.search(r"\d\s*h\b", e, re.I):
            nums = [x * 60.0 for x in nums]
        return (min(nums), max(nums))
    return (None, None)


def _int_or_none(v):
    if v is None or isinstance(v, bool):
        return None
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def _norm_regions(regions):
    """四种形态都归一成 {区ID: {"positivity", "band", "prev_band"}}；坏项跳过，不猜。"""
    out = {}
    if not regions:
        return out
    if isinstance(regions, dict) and isinstance(regions.get("regions"), (list, tuple, dict)):
        regions = regions["regions"]
    if isinstance(regions, dict):
        pairs = list(regions.items())
    elif isinstance(regions, (list, tuple)):
        pairs = [(x.get("id"), x) for x in regions if isinstance(x, dict)]
    else:
        return out
    for rid, payload in pairs:
        if not rid:
            continue
        pos = band = prev = None
        if isinstance(payload, dict):
            pos = payload.get("positivity", payload.get("pos"))
            band = payload.get("state") or payload.get("band")
            prev = (payload.get("prev_state") or payload.get("prev_band")
                    or payload.get("previous_state") or payload.get("prev"))
        elif isinstance(payload, (list, tuple)):
            if len(payload) >= 2:
                pos, band = payload[0], payload[1]
            elif len(payload) == 1:
                band = payload[0]
        elif isinstance(payload, str):
            band = payload
        out[str(rid)] = {"positivity": _int_or_none(pos), "band": str(band) if band else None,
                         "prev_band": str(prev) if prev else None}
    return out


def region_drops(norm):
    """→ {区ID: (prev_band, band)}：档位由好到坏跌了一档及以上。没给 prev 的区判不了（不猜）。"""
    drops = {}
    for rid, r in norm.items():
        b, pb = r.get("band"), r.get("prev_band")
        if b in BAND_SEVERITY and pb in BAND_SEVERITY and BAND_SEVERITY[b] > BAND_SEVERITY[pb]:
            drops[rid] = (pb, b)
    return drops


def _norm_items(opportunities):
    """→ [(区ID, 机会), …]：{区:[…]} / [ … ] / {"regions"|"opportunities": …} 全吃；非 dict 行跳过。"""
    rows = []
    if not opportunities:
        return rows
    if isinstance(opportunities, dict):
        for key in ("opportunities", "regions", "items"):
            v = opportunities.get(key)
            if isinstance(v, (list, tuple, dict)):
                opportunities = v
                break
    if isinstance(opportunities, dict):
        for rid, lst in opportunities.items():
            if isinstance(lst, dict):
                lst = [lst]
            if not isinstance(lst, (list, tuple)):
                continue
            for opp in lst:
                if isinstance(opp, dict):
                    rows.append((str(opp.get("region_id") or opp.get("region") or rid), opp))
    elif isinstance(opportunities, (list, tuple)):
        for opp in opportunities:
            if isinstance(opp, dict):
                rows.append((str(opp.get("region_id") or opp.get("region") or ""), opp))
    return rows


def _why_list(opp):
    w = opp.get("why") or []
    if isinstance(w, str):
        return [w]
    if isinstance(w, (list, tuple)):
        return [str(x) for x in w]
    return []


def _creative_hint(opp):
    text = "%s %s" % (opp.get("what") or "", opp.get("need") or opp.get("title") or "")
    for t in _CREATIVE_TEXT:
        if t in text:
            return "text:" + t
    for code in _why_list(opp):
        # goal:progress=0 几乎每条居民意图都带着，只有 >0（搭档在推进的那件未了的事）才算创作线索
        if re.search(r"goal:progress=[1-9]\d*", code):
            return "why:goal:progress>0"
        for t in ("write_down", "unfinished"):
            if t in code:
                return "why:" + t
    return None


def classify(opp, drops):
    """→ (cls, big, hint)。
    cls：partner / creative（tool·prop·sign 等创作行）/ 六种机会 kind / other
    big：blackout / breach / region_drop（跌档区的 street_need）/ None
    hint：creator 加分用的创作线索（写下来 / 帮他记 / 作品 / 创作 …），没有则 None"""
    kind = str(opp.get("kind") or "")
    big = BIG_KINDS.get(kind)
    if kind == "street_need" and str(opp.get("region_id") or opp.get("region") or "") in drops:
        big = "region_drop"
    hint = _creative_hint(opp)
    if kind == "partner":
        cls = "partner"
    elif kind in CREATIVE_KINDS:
        cls = "creative"
    else:
        cls = kind if kind in IDENTITY_AFFINITY["visitor"] else "other"
    return cls, big, hint


# ---------------------------------------------------------------- 画像
def _norm_day(day, notes):
    try:
        d = int(day)
    except (TypeError, ValueError):
        notes.append("day=%r→0" % (day,))
        return 0
    if d < 0:
        notes.append("day=%d→0" % d)
        return 0
    return d


def _norm_profile(profile, notes):
    p = profile if isinstance(profile, dict) else {}
    if not isinstance(profile, dict):
        notes.append("profile=%r→{}" % (profile,))
    identity = str(p.get("identity") or "").strip().lower()
    if identity not in IDENTITIES:
        if identity:
            notes.append("profile:identity=%s→visitor" % identity)
        identity = "visitor"
    fam = p.get("familiarity")
    try:
        fam = float(fam)
        if not math.isfinite(fam):
            raise ValueError
    except (TypeError, ValueError):
        notes.append("profile:familiarity=%r→%.1f" % (fam, DEFAULT_FAMILIARITY))
        fam = DEFAULT_FAMILIARITY
    if fam < 0.0 or fam > 1.0:
        notes.append("profile:familiarity=%g→clamp[0,1]" % fam)
        fam = min(1.0, max(0.0, fam))
    minutes = p.get("minutes")
    try:
        minutes = float(minutes)
        if not math.isfinite(minutes):
            raise ValueError
    except (TypeError, ValueError):
        notes.append("profile:minutes=%r→%d" % (minutes, DEFAULT_MINUTES))
        minutes = float(DEFAULT_MINUTES)
    if minutes < MIN_MINUTES or minutes > MAX_MINUTES:
        notes.append("profile:minutes=%g→clamp[%d,%d]" % (minutes, MIN_MINUTES, MAX_MINUTES))
        minutes = min(float(MAX_MINUTES), max(float(MIN_MINUTES), minutes))
    last = p.get("last_big_event_day")
    if last is not None:
        try:
            last = int(last)
        except (TypeError, ValueError):
            notes.append("profile:last_big_event_day=%r→None" % (last,))
            last = None
    return {"identity": identity, "familiarity": fam, "minutes": minutes, "last_big_event_day": last}


# ---------------------------------------------------------------- 打分
def _score(opp, cls, big, hint, prof, ctx):
    """→ (分数, [逐条理由码])。只用入参与常量；运算顺序固定，所以浮点结果也固定。"""
    s = 0.0
    codes = []
    identity, f, minutes = prof["identity"], prof["familiarity"], prof["minutes"]
    hi, gap = ctx["hi"], ctx["gap"]
    aff = IDENTITY_AFFINITY[identity].get(cls, OTHER_AFFINITY)
    s += aff
    codes.append("identity=%s:%s%+.1f" % (identity, cls, aff))
    if identity == "creator" and hint:
        s += W_CREATOR_HINT
        codes.append("creator:hint=%s%+.1f" % (hint, W_CREATOR_HINT))
    low = 1.0 - f
    if f < 0.5:
        if cls == "return_visit":
            s += W_RETURN_VISIT_LOW * low
            codes.append("familiarity=%.2f:return_visit%+.1f" % (f, W_RETURN_VISIT_LOW * low))
        if hi is not None and hi <= FIRST_ACTION_MIN:
            s += W_FIRST_ACTION_LOW * low
            codes.append("familiarity=%.2f:first_action=%gmin%+.1f" % (f, hi, W_FIRST_ACTION_LOW * low))
    elif cls in DEEP_CLASSES:
        s += W_DEEP_HIGH * f
        codes.append("familiarity=%.2f:deep:%s%+.1f" % (f, cls, W_DEEP_HIGH * f))
    if hi is None:
        codes.append("effort:unknown")
    elif hi <= minutes:
        b = W_FIT * (1.0 - hi / minutes)
        s += b
        codes.append("effort=%g≤%g%+.2f" % (hi, minutes, b))
    else:
        s += OVER_BUDGET_PENALTY
        codes.append("effort=%g>%g:over-budget%+.0f" % (hi, minutes, OVER_BUDGET_PENALTY))
    sev = BAND_SEVERITY.get(ctx["band"])
    if sev is not None:
        b = W_BAND_URGENCY * sev / 4.0
        s += b
        codes.append("band=%s:urgency%+.2f" % (ctx["band"], b))
    if big:
        if big == "region_drop" or gap == 0:
            s += FRESH_BONUS
            codes.append("big=%s:fresh-today%+.1f" % (big, FRESH_BONUS))
        elif ctx["in_cooldown"]:
            s += COOLDOWN_PENALTY
            codes.append("big=%s:cooldown=%dd<%d%+.0f" % (big, gap, N_BIG_GAP, COOLDOWN_PENALTY))
    return s, codes


def _rank_key(r):
    o = r["opp"]
    return (-r["score"], r["cls"], str(o.get("kind") or ""), r["rid"], str(o.get("called") or ""),
            str(o.get("person_id") or ""), str(o.get("what") or o.get("need") or ""))


def _dup_key(o):
    return (str(o.get("kind") or ""), str(o.get("called") or ""), str(o.get("what") or o.get("need") or ""))


def _emit(r):
    """原条目深拷贝 + 导演的四个字段（score / reasons / cls / big）；绝不把分数写回入参。"""
    out = copy.deepcopy(r["opp"])
    out["score"] = round(r["score"], 3)
    out["reasons"] = list(r["codes"])
    out["cls"] = r["cls"]
    out["big"] = r["big"]
    return out


# ---------------------------------------------------------------- 主函数
def direct(profile, opportunities, day, regions):
    """→ {"focus": 机会|None, "side": [机会, …], "tension": "low"|"mid"|"high", "why": [理由码, …]}
    纯函数：不读盘、不看时钟、不用随机、不改入参；同输入同输出，且与输入顺序无关。"""
    notes = []
    today = _norm_day(day, notes)
    prof = _norm_profile(profile, notes)
    nreg = _norm_regions(regions)
    drops = region_drops(nreg)
    last = prof["last_big_event_day"]
    gap = None if last is None else today - last
    quiet = today if gap is None else max(gap, 0)
    in_cooldown = gap is not None and not (gap == 0 or gap >= N_BIG_GAP)

    rows = []
    for rid, opp in _norm_items(opportunities):
        cls, big, hint = classify(opp, drops)
        lo, hi = effort_range(opp)
        score, codes = _score(opp, cls, big, hint, prof,
                              {"hi": hi, "gap": gap, "in_cooldown": in_cooldown,
                               "band": (nreg.get(rid) or {}).get("band")})
        rows.append({"opp": opp, "rid": rid, "cls": cls, "big": big, "hi": hi,
                     "eligible": hi is None or hi <= prof["minutes"],
                     "cooldown": bool(big) and big != "region_drop" and in_cooldown,
                     "score": score, "codes": codes})

    # 规则 3：死水有提权（先于排序：给"最好的那件世界需要类"加到最高）
    why = []
    if quiet >= QUIET_DAYS:
        cands = [r for r in rows if r["cls"] in WORLD_NEED_KINDS and r["eligible"] and not r["cooldown"]]
        if cands:
            boosted = min(cands, key=_rank_key)
            boosted["score"] += STAGNATION_BOOST
            boosted["codes"].append("boost:quiet=%dd≥%d%+.0f" % (quiet, QUIET_DAYS, STAGNATION_BOOST))
            why.append("tension:quiet=%dd≥%d→boost=%s@%s" % (
                quiet, QUIET_DAYS, boosted["opp"].get("kind"), boosted["rid"]))
        else:
            why.append("tension:quiet=%dd≥%d→boost:none-eligible" % (quiet, QUIET_DAYS))
    else:
        why.append("tension:quiet=%dd<%d:no-boost" % (quiet, QUIET_DAYS))
    suppressed = sorted({r["big"] for r in rows if r["cooldown"]})
    if suppressed:
        why.append("tension:cooldown=%dd<%d:%s" % (gap, N_BIG_GAP, "+".join(suppressed)))
    if drops:
        why.append("tension:region_drop=" + ",".join(
            "%s:%s→%s" % (rid, pb, b) for rid, (pb, b) in sorted(drops.items())))

    # 规则 1 + 4 + 5：先按分数排，焦点只在"合时间"的候选里取
    rows.sort(key=_rank_key)
    pool = [r for r in rows if r["eligible"]] or rows
    head = pool[0] if pool else None
    if head is None:
        tension = "mid" if quiet >= QUIET_DAYS else "low"
        why.insert(0, "focus=none:empty-table")
        why.insert(1, "tension=%s:%s" % (tension, "quiet=%dd" % quiet if tension == "mid" else "calm"))
        return {"focus": None, "side": [], "tension": tension, "why": why + notes}
    why.insert(0, "focus=%s@%s:%s" % (head["opp"].get("kind"), head["rid"],
                                      "eligible" if head["eligible"] else "fallback:over-budget"))
    if head["big"]:
        tension = "high"
        why.insert(1, "tension=high:focus=big:%s" % head["big"])
    elif quiet >= QUIET_DAYS:
        tension = "mid"
        why.insert(1, "tension=mid:quiet=%dd" % quiet)
    else:
        tension = "low"
        why.insert(1, "tension=low:calm")

    # 旁边可自取：焦点之后的前 5 条。第一遍：同文同人的重复只留一条，同一种类（含焦点那类）最多 SIDE_KIND_CAP 条；
    # 不够 5 条再走第二遍按分数补齐——先多样，后填满，都不刷屏
    focus_kind = str(head["opp"].get("kind") or "")
    seen = {_dup_key(head["opp"])}
    kind_count = {focus_kind: 1}
    rest = [r for r in rows if r is not head]
    side, dedup, capped, taken = [], 0, 0, set()
    for strict in (True, False):
        for i, r in enumerate(rest):
            if len(side) >= SIDE_MAX:
                break
            if i in taken:
                continue
            k = _dup_key(r["opp"])
            if k in seen:
                if strict:
                    dedup += 1
                continue
            kind = str(r["opp"].get("kind") or "")
            if strict and kind_count.get(kind, 0) >= SIDE_KIND_CAP:
                capped += 1
                continue
            taken.add(i)
            seen.add(k)
            kind_count[kind] = kind_count.get(kind, 0) + 1
            side.append(r)
        if len(side) >= SIDE_MAX:
            break
    why.append("side=%d/%d:dedup=%d:kind-cap=%d" % (len(side), len(rest), dedup, capped))
    return {"focus": _emit(head), "side": [_emit(r) for r in side], "tension": tension, "why": why + notes}


# ---------------------------------------------------------------- 命令行（只读演示：真实九区表）
def _load_opportunities():
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                        "m-p1-resident", "src", "cognition", "opportunities.py")
    spec = importlib.util.spec_from_file_location("opportunities", os.path.abspath(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def today_table(op, day=None):
    """与 opportunities.main('today') 同样的取数方式构建今日表；只读，不写盘。"""
    core = op.core
    people = {p["id"]: p for p in core.first_list(core.load(core.PEOPLE, [])) if isinstance(p, dict)}
    memories, bonds = core.first_list(core.load(core.MEMORY)), core.first_list(core.load(core.BONDS))
    events = core.load_events()
    day = int(core.load(core.TIME, {"day": 0})["day"]) if day is None else int(day)
    regions = core.region_state()
    intents = op.load_intents(day)
    pm = [m for m in memories if isinstance(m, dict) and (m.get("by") == "player"
          or "外来" in str(m.get("text", "")) or "外来" in str(m.get("note", "")))]
    table = op.build(day, regions, people, intents, events, pm, bonds, None, memories, core.load(core.PROFILES, None))
    return table, day, regions


def _main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    import argparse
    ap = argparse.ArgumentParser(description="节奏导演 v1 · 今天突出什么（真实九区机会表，只读）")
    ap.add_argument("--identity", default="visitor", choices=IDENTITIES)
    ap.add_argument("--familiarity", type=float, default=0.3)
    ap.add_argument("--minutes", type=float, default=DEFAULT_MINUTES)
    ap.add_argument("--day", type=int, default=None, help="公开日；缺省读 time.json")
    ap.add_argument("--last-big", type=int, default=None, help="上次大事的公开日；缺省 None（从未有大事）")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    op = _load_opportunities()
    table, day, regions = today_table(op, a.day)
    out = direct({"familiarity": a.familiarity, "identity": a.identity, "minutes": a.minutes,
                  "last_big_event_day": a.last_big}, table, day, regions)
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0

    def line(x):
        return "[%s] %s（%s · %s）" % (x.get("kind"), x.get("what") or x.get("need") or "",
                                      x.get("effort") or "时长未知", x.get("region_id") or "?")
    print("第 %d 天 · %s · 熟悉度 %.2f · %g 分钟 · 张力 %s" % (day, a.identity, a.familiarity, a.minutes, out["tension"]))
    f = out["focus"]
    if f:
        print("今日焦点：" + line(f))
        print("  理由：" + "; ".join(f["reasons"]))
    else:
        print("今日焦点：无（今日机会表为空）")
    for x in out["side"]:
        print("  旁边可自取：" + line(x))
    print("决策理由码：" + " | ".join(out["why"]))
    return 0


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
