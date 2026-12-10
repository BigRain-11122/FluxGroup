# -*- coding: utf-8 -*-
"""
social · 居民关系与群体 v1（S2）：信任 / 名声 / 群体倾向。纯规则、确定性、不调模型、无全知。

  trust(bonds, pid) = (帮出 − 背约出 + 被帮 × 0.5) / max(1, 与本人有关的关系条数)，钳 −1..1
  reputation(memory, pid, events=None) = 有多少「别人」在 kept 记忆里提到他 / 总记忆
  public_reputation(pid, events, day) = 近 30 天公开事件流里本人作为主事人（actors[0]）的 help/teach − breach×2，
                                        除以 (1+事件数)，钳 −1..1；只读公开事件，不读任何人的记忆
  group_bias(person, people, intents, day=None) = 同区同势力居民今天的意图分布 {code: 比例}（不含本人）
  Group(people, intents, day) = 上面那份分布的一次性索引：全员跑时建一次、逐人 O(1)，结果与 group_bias 逐位相同

口径：
  · bonds：a=给出方、b=接受方（help/teach 的 a 帮/教 b；breach 的 a 负 b）；只计 helped/breached，taught 不计分
  · 名声只认 kept——"被记住"是别人留下的记忆，lost/given 不算。"提到他"= 这条记忆的来源事件里有他（actors），
    或文本 / 引用字段（about/who/other）指向他；本人的记忆不算"被别人记住"
  · 公开名声只认公开事件流（人人看得见的记录），主事人=actors[0]（帮/教/背约的那一个）；作为对方（actors[1]）不算——
    被帮不等于好人。窗口=近 30 天（day−29..day），30 天前及更早的不计；没做过公开好事坏事 = 0
  · 群体倾向是街面上看得见的动向（同区同势力的人今天打算做什么），不是读别人的记忆；本人不计入，免得自己给自己加码
"""
import collections
import re

REF_FIELDS = ("about", "who", "other")
PUBLIC_REP_DAYS = 30
PUBLIC_GOOD = ("help", "teach")


def _n(x):
    try:
        return int(x or 0)
    except Exception:
        return 0


def _index(people):
    """户籍：{id: 居民} 原样用；列表则按 id 建索引。"""
    if isinstance(people, dict):
        return people
    return {p.get("id"): p for p in (people or []) if isinstance(p, dict)}


def _list(x):
    if isinstance(x, list):
        return x
    if isinstance(x, dict):
        for v in x.values():
            if isinstance(v, list):
                return v
    return []


def trust(bonds, pid):
    """信任（关系资本）：帮过的人多、负过的人少、也被人帮过 → 高；只进不出或屡屡背约 → 低。无关系 = 0。"""
    if not pid:
        return 0.0
    helped_out = breached_out = helped_in = total = 0
    for b in bonds or []:
        if not isinstance(b, dict):
            continue
        if b.get("a") == pid:
            total += 1
            helped_out += _n(b.get("helped"))
            breached_out += _n(b.get("breached"))
        elif b.get("b") == pid:
            total += 1
            helped_in += _n(b.get("helped"))
    score = (helped_out - breached_out + 0.5 * helped_in) / max(1, total)
    return max(-1.0, min(1.0, score))


def _actors_by_event(events):
    out = {}
    for e in events or []:
        if isinstance(e, dict) and e.get("id"):
            out[e["id"]] = [a for a in (e.get("actors") or []) if a]
    return out


def _mentions(m, pid, actors):
    if any(m.get(k) == pid for k in REF_FIELDS):
        return True
    if re.search(r"(?<![0-9A-Za-z])" + re.escape(str(pid)) + r"(?![0-9])", str(m.get("text", ""))):
        return True
    return pid in actors.get(m.get("event_id"), [])


def reputation(memory, pid, events=None):
    """名声（被记住）：有多少「别人」在 kept 记忆里提到他，除以总记忆（0–1）。没人记得 = 0。
    events 可选：给了才认"来源事件里有他"这条线（有人帮过我 → 帮的人被记住）。"""
    mems = [m for m in _list(memory) if isinstance(m, dict)]
    if not pid or not mems:
        return 0.0
    actors = _actors_by_event(events)
    who = {m.get("person_id") for m in mems
           if m.get("kind") == "kept" and m.get("person_id") not in (None, pid) and _mentions(m, pid, actors)}
    return round(len(who) / len(mems), 4)


def public_reputation(person_id, events, day):
    """公开名声（避免全知）：只读公开事件流，不读任何人的记忆。
    近 30 天（day−29..day）本人作为主事人（actors[0]）的 help/teach 各 +1、breach −2，除以 (1+事件数)，钳 −1..1。
    帮 3 次 = 3/4 = 0.75；背约 2 次 = −4/3 → 钳 −1；作为被帮的一方（actors[1]）不算；没做过 = 0。"""
    if not person_id:
        return 0.0
    score = n = 0
    for e in events or []:
        if not isinstance(e, dict):
            continue
        gap = day - _n(e.get("day"))
        if gap < 0 or gap >= PUBLIC_REP_DAYS:      # 30 天前（含）更早的不计；未来日的不计
            continue
        actors = e.get("actors") or []
        if not actors or actors[0] != person_id:
            continue
        t = e.get("type")
        if t in PUBLIC_GOOD:
            score += 1
            n += 1
        elif t == "breach":
            score -= 2
            n += 1
    return round(max(-1.0, min(1.0, score / (1 + n))), 4)


class Group:
    """同区同势力群体的意图索引：建一次、全员复用（intents / evaluate 批量跑用）。"""

    def __init__(self, people, intents, day=None):
        idx = _index(people)
        self._groups = {}
        for it in intents or []:
            if not isinstance(it, dict) or not it.get("code"):
                continue
            if day is not None and "day" in it and _n(it.get("day")) != day:
                continue
            q = idx.get(it.get("person_id"))
            if not q:
                continue
            g = self._groups.setdefault((q.get("region_id"), q.get("power")),
                                        {"n": 0, "counts": collections.Counter(), "own": {}})
            if it["person_id"] in g["own"]:
                continue
            g["n"] += 1
            g["counts"][it["code"]] += 1
            g["own"][it["person_id"]] = it["code"]

    def bias(self, person):
        g = self._groups.get((person.get("region_id"), person.get("power")))
        if not g:
            return {}
        own = g["own"].get(person.get("id"))
        n = g["n"] - (1 if own else 0)
        if n <= 0:
            return {}
        return {c: round((k - (1 if c == own else 0)) / n, 4)
                for c, k in sorted(g["counts"].items()) if k > (1 if c == own else 0)}


def group_bias(person, people, intents, day=None):
    """群体倾向：同区同势力居民今天的意图分布 {code: 比例}，不含本人；没有同类居民的意图 → {}。
    people 可以是户籍（{id: 居民} 或列表）配 intents 清单，也可以直接传建好的 Group 索引（此时 intents 不用）。"""
    if callable(getattr(people, "bias", None)):    # Group 索引按鸭子类型认：别处另加载一份 social 副本也不会认不出
        return people.bias(person)
    return Group(people, intents, day).bias(person)


# FAC-11：跨区同势力的关系型弱互动。只按势力关系（同 power、不同 region）取人，
# 强度按 CROSS_REGION_FACTOR 严格小于同区群体项（0.3 < 1.0）；纯外势力一个人也不进桶 → 零影响。
CROSS_REGION_FACTOR = 0.3


def cross_region_bias(person, people, intents, day=None):
    """跨区同势力居民今天的意图分布 {code: 比例}（同 power、region≠本人、不含本人）。

    与 group_bias 互补：group_bias 只取同区同势力，本函数只取跨区同势力，两者不重叠、
    不双计。people 为户籍；纯外势力或没有跨区同势力意图 → {}。
    """
    idx = _index(people)
    own_region = person.get("region_id")
    own_power = person.get("power")
    pid = person.get("id")
    n = 0
    counts = collections.Counter()
    for it in intents or []:
        if not isinstance(it, dict) or not it.get("code"):
            continue
        if day is not None and "day" in it and _n(it.get("day")) != day:
            continue
        q = idx.get(it.get("person_id"))
        if not q:
            continue
        if it["person_id"] == pid:
            continue                                   # 本人不计，免得自己给自己加码
        if q.get("power") != own_power:
            continue                                   # 纯外势力：零影响（负控打红点）
        if q.get("region_id") == own_region:
            continue                                   # 同区归 group_bias，跨区桶不收（不双计）
        n += 1
        counts[it["code"]] += 1
    if n <= 0:
        return {}
    return {c: round(k / float(n), 4) for c, k in sorted(counts.items())}


def weak_mutual(person, people, intents, day=None, code="help_neighbor"):
    """跨区同势力关系型弱互动强度 = CROSS_REGION_FACTOR × 该 code 的跨区比例（0–0.3）。

    严格小于同区群体项（系数 0.3 < 1.0）；纯外势力、同区、无意图一律 0。纯函数、确定性。
    """
    bias = cross_region_bias(person, people, intents, day)
    return round(CROSS_REGION_FACTOR * float(bias.get(code, 0.0)), 4)
