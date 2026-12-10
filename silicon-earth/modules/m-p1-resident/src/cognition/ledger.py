# -*- coding: utf-8 -*-
"""ledger · 势力账本运行时 v0.2（AD-010 实现半 / FAC-02）。

把 CONTRACTS/factions.schema.json 的 definitions（ledger_entry/heat_value/
kinship_value/decay_params/reconcile_state）与 spec/ledger-memory-interface.json
的 event_id 锚规则落成纯函数：无随机、无全局态、不读不写 data/、不调模型。

四原则（AD-010）：
  ① heat 按 30 天半衰期单调不增衰减 heat(d)=heat0*base^((d-d0)/30)；
  ② 每笔账落到具名居民的一条记忆锚 resident_id+event_id（五类坏锚拒收）；
  ③ 和解需双方动作位同时为真；拒绝和解独立成 kind=refuse，不并入 reconcile；
  ④ 第三方只能按 kinship 亲疏系数间接感知（perceived=heat×kinship），guilt_by_association 恒 false 不连坐。

所有函数纯：相同输入逐字节相同输出，不依赖世界此刻状态；world_day / event_ids
一律由调用方显式传入，函数内部不读取任何文件。
"""
import math
import re

HALF_LIFE_DAYS = 30.0
BASE = 0.5

EVENT_ID_PATTERN = re.compile(r"^E\d{4}$")
RESIDENT_ID_PATTERN = re.compile(r"^P\d{4}$")
FACTION_ID_PATTERN = re.compile(r"^F\d{2}$")
ENTRY_ID_PATTERN = re.compile(r"^LE\d{4}$")
SENTINEL = "__none__"

KINDS = ("grievance", "repair", "reconcile", "refuse")
# 账本四 kind 映射到 memory_sys 的合法 kind（FAC-14 field_map.kind）
KIND_TO_MEMORY = {"grievance": "lost", "repair": "kept", "reconcile": "given", "refuse": "taken"}
RECONCILE_STATES = ("pending", "reconcile", "refuse")


def heat(heat0, d0, day, half_life=HALF_LIFE_DAYS, base=BASE):
    """半衰期衰减：heat(d)=heat0*base^((d-d0)/half_life)，单调不增、恒 >=0。

    纯函数：day<=d0 时原值返回（账刚立不衰减）；half_life<=0 视为无衰减参数非法，
    直接抛 ValueError（负控：零半衰期必须被打红，不许静默当作常数）。
    输入 heat0 越界 [0,1] 同样拒收。
    """
    if half_life <= 0:
        raise ValueError("half_life 必须 >0（无衰减非法）")
    if not (0.0 <= heat0 <= 1.0) or isinstance(heat0, bool):
        raise ValueError("heat0 越界 [0,1]")
    if day <= d0:
        return heat0
    val = heat0 * (base ** ((day - d0) / float(half_life)))
    return max(0.0, min(1.0, val))


def make_entry(entry_id, resident_id, faction, other, kind, day, event_id=SENTINEL,
               heat0=1.0, d0=None, world_day=None, half_life=HALF_LIFE_DAYS, base=BASE):
    """立一笔账：heat 由 d0 起算复算到 day；返回带记忆锚的 dict。

    d0 缺省为 day（当天立账 heat=heat0）。构造本身不校验事件真实性——校验交给
    validate_entry（需调用方显式给 world_day 与 event_ids），保持本函数纯且不全知。
    """
    if kind not in KINDS:
        raise ValueError("未知 kind: %r" % (kind,))
    start = day if d0 is None else d0
    h = heat(heat0, start, day, half_life=half_life, base=base)
    return {
        "entry_id": entry_id,
        "resident_id": resident_id,
        "faction": faction,
        "other": other,
        "kind": kind,
        "day": day,
        "event_id": event_id,
        "heat": round(h, 6),
        "kinship": 0.0,
    }


def validate_entry(entry, world_day, event_ids=None):
    """五类坏锚拒收（FAC-14 bad_anchors）；返回错误字符串列表，空=通过。

    validate_order：无事件锚 → 孤账 → 跨居民 → 未来日；重复账需成组校验，见
    validate_entries。event_ids 为 {event_id: set(actors)}；缺省时只查格式不查存在，
    供纯离线单测用。跨居民需事件 actors，传了 event_ids 才校验。
    """
    errs = []
    eid = entry.get("event_id")
    rid = entry.get("resident_id")
    if not isinstance(rid, str) or not RESIDENT_ID_PATTERN.match(rid):
        errs.append("无记忆锚:resident_id=%r" % (rid,))
    if eid is None or eid == "" or (eid != SENTINEL and not (isinstance(eid, str) and EVENT_ID_PATTERN.match(eid))):
        errs.append("无事件锚:event_id=%r" % (eid,))
        return errs  # 短路：锚点不存在，其余规则跳过
    if eid != SENTINEL and event_ids is not None:
        if eid not in event_ids:
            errs.append("孤账:event_id=%s 不在事件流" % eid)
        elif rid not in event_ids[eid]:
            errs.append("跨居民:%s 不在 %s actors" % (rid, eid))
    day = entry.get("day")
    if not isinstance(day, int) or isinstance(day, bool) or day < 0:
        errs.append("未来日:day=%r 非法" % (day,))
    elif world_day is not None and day > world_day:
        errs.append("未来日:day=%d>%d" % (day, world_day))
    if entry.get("kind") not in KINDS:
        errs.append("未知 kind:%r" % (entry.get("kind"),))
    return errs


def validate_entries(entries, world_day, event_ids=None):
    """成组校验：逐笔 validate_entry 之外，追加第五类「重复账」独立遍历。"""
    errs = []
    seen = set()
    for i, e in enumerate(entries):
        errs.extend("[%d]%s" % (i, x) for x in validate_entry(e, world_day, event_ids))
        key = (e.get("resident_id"), e.get("event_id"), e.get("kind"))
        if key in seen:
            errs.append("[%d]重复账:%r" % (i, key))
        seen.add(key)
    return errs


def reconcile(a_action, b_action, refused=False):
    """和解状态机：双方动作位同时为真才 reconcile；refused 独立成 refuse 态。

    单方动作（哪怕另一方明确没动）只能停在 pending，绝不被强制并入 reconcile。
    refused 优先于双方动作位——拒绝和解是独立成态，不是「和解失败」的别名。
    """
    if refused:
        return "refuse"
    if a_action and b_action:
        return "reconcile"
    return "pending"


def perceived(heat_value, kinship, guilt_by_association=False):
    """第三方对该账主的间接感知强度 = heat×kinship（0–1）。

    guilt_by_association 恒 false：即使调用方传 True 也只按亲疏系数感知，绝不
    因同势力/同区就全额承袭对方的 heat（不连坐）。无关方 kinship=0 → 感知 0。
    """
    k = max(0.0, min(1.0, float(kinship)))
    h = max(0.0, min(1.0, float(heat_value)))
    # guilt_by_association 被显式吞掉：无论传什么都不放大到全额。
    return round(h * k, 6)


def to_memory(entry):
    """账目投影到 memory_sys 四字段 + kind 映射（FAC-14 field_map）。

    只做结构投影，不读文件、不写 data/；event_id 为哨兵时 memory 同样记 __none__。
    """
    return {
        "person_id": entry.get("resident_id"),
        "event_id": entry.get("event_id"),
        "day": entry.get("day"),
        "kind": KIND_TO_MEMORY.get(entry.get("kind")),
    }
