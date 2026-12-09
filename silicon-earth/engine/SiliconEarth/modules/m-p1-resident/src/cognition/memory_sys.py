# -*- coding: utf-8 -*-
"""
memory_sys · 居民记忆系统 v1.1：可见性（按记忆跨度）+ 工作记忆（三元检索排序）+ 反思触发

"看不见，没删"是本世界的记忆口径（认知正本 §七）：跨度之外的记忆不参与决策，但仍在事件流里。
纯函数、无随机、不调模型。

跨度口径（span_days）：三天=3 · 三年=1095 · 全部=无限 · 记不住=1（当天就忘，所以要先写下来）

检索分 retrieval_score(m, day, importance, relevance)（S1 收尾 · Generative Agents 三元检索的规则版）：
  score = [ 新近度 0.995^age_hours ×0  +  新近度 1/(1+age_days/30)  +  重要度 0–1  +  相关性 0–1 ] ÷ 权重和 → 0–1
  · 小时级指数新近度是 GA 原式，保留但权重 0：本世界以"天"为步长（1 天后 0.887、7 天后 0.39），和"三年跨度"口径对不上
  · 天级新近度 30 天减半；新近度 / 重要度 / 相关性三项等权（各占 1/3）
重要度 importance（按类型估）：lost=1.0 · taken=0.8 · 背约相关=0.8 · kept/given=0.4 · 其他 0.3
反思触发 reflect：本人「可见」记忆的重要度累计 ≥1.5 → True（纯规则；"模型起草反思"属 B33，不在本文件）
旧显著性 salience（v1 的表）保留为对照字段，工作记忆排序不再用它。
"""
SPAN_DAYS = {"三天": 3, "三年": 1095, "全部": 10 ** 9, "记不住": 1}
TOP_K = 5

GA_HOUR_DECAY = 0.995        # GA 小时级新近度底数（保留项，权重 0）
RECENCY_HALF_DAYS = 30.0     # 天级新近度：过 30 天减半
W_RECENCY, W_IMPORTANCE, W_RELEVANCE, W_HOUR = 1.0, 1.0, 1.0, 0.0   # 新近度/重要度/相关性等权；小时项权重 0
REFLECT_AT = 1.5             # 反思触发阈：可见记忆的重要度累计
IMPORTANCE = {"lost": 1.0, "taken": 0.8, "breach": 0.8, "kept": 0.4, "given": 0.4, "debt": 0.8, "goal": 0.5}
DEFAULT_IMPORTANCE = 0.3
BREACH_KINDS = ("breach",)
BREACH_MARKS = ("背约", "失约", "毁约")


def memory_day(m, default=0):
    for k in ("day", "event_day", "last_day"):
        if k in m:
            try:
                return int(m[k])
            except Exception:
                pass
    return default


def visible_memories(person, my_memories, day):
    """按本人记忆跨度过滤：返回 (可见列表, 不可见数)。"""
    span = SPAN_DAYS.get(person.get("memory_span"), 10 ** 9)
    vis = [m for m in my_memories if day - memory_day(m, day) <= span]
    return vis, len(my_memories) - len(vis)


def _unit(x):
    """夹到 0–1；给不出的按 0。"""
    try:
        return max(0.0, min(1.0, float(x)))
    except Exception:
        return 0.0


def recency(m, day):
    """天级新近度 1/(1+age_days/30)：今天=1，30 天前=0.5。未来的记忆（age<0）按今天算。"""
    return 1.0 / (1.0 + max(0, day - memory_day(m, day)) / RECENCY_HALF_DAYS)


def retrieval_score(m, day, importance, relevance=0.0):
    """三元检索分（0–1）：小时级新近度×0 + 天级新近度 + 重要度 + 相关性，等权。纯函数，排序用。"""
    age_days = max(0, day - memory_day(m, day))
    hour = GA_HOUR_DECAY ** (age_days * 24.0)
    return (W_HOUR * hour + W_RECENCY * recency(m, day) + W_IMPORTANCE * _unit(importance) + W_RELEVANCE * _unit(relevance)) \
        / (W_HOUR + W_RECENCY + W_IMPORTANCE + W_RELEVANCE)


def is_breach_related(m):
    """这条记忆是不是关于背约的：类型是 breach，或文本里写着背约/失约/毁约。"""
    return m.get("kind") in BREACH_KINDS or any(k in str(m.get("text", "")) for k in BREACH_MARKS)


def importance(m):
    """重要度估表：lost=1.0 · taken=0.8 · 背约相关=0.8 · kept/given=0.4 · 其他 0.3（与新旧无关，时间由新近度管）。"""
    kind = m.get("kind")
    if kind == "lost":
        return 1.0
    if kind == "taken":
        return 0.8
    if is_breach_related(m):
        return IMPORTANCE["breach"]
    if kind in ("kept", "given"):
        return 0.4
    return DEFAULT_IMPORTANCE


def salience(person, m, day, helped_within_30d):
    """旧显著性表（v1）：只作对照字段，排序已改用 retrieval_score。"""
    kind = m.get("kind")
    age = max(0, day - memory_day(m, day))
    if kind == "lost":
        return 1.0 if m.get("unrecognized") else 0.9
    if kind == "taken":
        return 0.8 if age <= 30 else 0.5
    if kind in ("kept", "given"):
        return round(0.6 * max(0.2, 1 - age / 365.0), 3)
    return 0.3


def _item(kind, event_id, m_day, today, imp, rel, legacy):
    return {"kind": kind, "salience": legacy, "importance": imp, "recency": round(recency({"day": m_day}, today), 4),
            "relevance": round(rel, 4), "score": round(retrieval_score({"day": m_day}, today, imp, rel), 4),
            "event_id": event_id, "day": m_day}


def working_memory(person, my_memories, day, helped_within_30d=False, relevance=None):
    """工作记忆：可见记忆按检索分（新近度+重要度+相关性，等权）降序取前 K，附债务与目标条目。
    relevance：可选 callable(m)→0–1，这条记忆与当下处境的相关性；缺省全 0（没有"正在想的事"可对照）。
    reflect：本人可见记忆的重要度累计 ≥ REFLECT_AT → True（纯规则触发）。"""
    vis, hidden = visible_memories(person, my_memories, day)
    rel = relevance if callable(relevance) else (lambda m: 0.0)
    items, weight = [], 0.0
    for m in vis:
        imp = importance(m)
        weight += imp
        items.append(_item(m.get("kind"), m.get("event_id"), memory_day(m, day), day, imp, rel(m),
                           salience(person, m, day, helped_within_30d)))
    if helped_within_30d:
        items.append(_item("debt", None, day, day, IMPORTANCE["debt"], 0.0, 0.8))
    if person.get("unfinished"):
        items.append(_item("goal", None, day, day, IMPORTANCE["goal"], 0.0, 0.5))
    items.sort(key=lambda x: (-x["score"], x["day"], str(x.get("event_id"))))
    return {"top": items[:TOP_K], "hidden": hidden, "visible": len(vis),
            "importance_sum": round(weight, 3), "reflect": weight >= REFLECT_AT}


SPAN_DAYS_FOR_TEST = SPAN_DAYS
