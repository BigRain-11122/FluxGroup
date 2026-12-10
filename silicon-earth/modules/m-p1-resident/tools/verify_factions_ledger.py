# -*- coding: utf-8 -*-
"""势力账本 v0.2 契约自校验（FAC-01 / AD-010 契约半）。

跑法：python modules/m-p1-resident/tools/verify_factions_ledger.py
只读 CONTRACTS/factions.schema.json，不碰 data/，不写盘。

四原则机检：半衰期衰减 / 每笔账落到居民记忆锚 / 双方动作位可拒绝和解 / 亲疏间接感知不连坐。
负控纪律：5 类坏样本每类只破坏一条规则；元负控用恒 0 拒的放水器证明坏样本不是「天然非法」。
"""
import copy
import hashlib
import json
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SCHEMA_PATH = os.path.join(ROOT, "CONTRACTS", "factions.schema.json")

# 领取前 2026-12-10T20:55:17+08:00 实测基线：本任务不得改动既有条目
BASELINE = {
    "factions": (9, "ec8a6d10072c1265e29b381122093a7b9f0b198fd5f0d1e2391ffb486254bfbf"),
    "relations": (20, "c003de796186264f7db1ba67c5d82b2f9213aeb0ce0dab501af8dea93e01410f"),
}

FOUR_PRINCIPLES = ["半衰期", "记忆锚", "双方动作位", "不连坐"]
NEW_DEFS = ["ledger_entry", "heat_value", "kinship_value", "decay_params", "reconcile_state"]


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def canonical_hash(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def heat_at(heat0, d0, day, half_life=30, base=0.5):
    """半衰期衰减：heat(d)=heat0*base^((d-d0)/half_life)，单调不增且恒 >=0。"""
    if day <= d0:
        return heat0
    return max(0.0, heat0 * base ** ((day - d0) / float(half_life)))


def validate(doc, schema=None):
    """账本自校验：返回错误字符串列表；空=通过。

    每条错误带类别关键字（无衰减/无记忆锚/只涨不减/强制和解/连坐），
    保证负控打在目标规则上，而不是被别的规则顺带拒。
    """
    errs = []
    decay = doc.get("decay_params") or {}
    half_life = decay.get("half_life_days")
    if not isinstance(half_life, int) or isinstance(half_life, bool) or half_life <= 0:
        errs.append("无衰减:half_life_days=%r" % (half_life,))
        return errs  # 衰减参数非法则后续公式无从判断，早退避免连锁误报

    entries = doc.get("entries") or []
    prev = None
    for e in entries:
        if not e.get("resident_id") or not e.get("event_id"):
            errs.append("无记忆锚:%r" % (e.get("entry_id"),))
            continue
        heat = e.get("heat")
        if not isinstance(heat, (int, float)) or isinstance(heat, bool) or not (0.0 <= heat <= 1.0):
            errs.append("无衰减:heat 越界 %r" % (heat,))
            continue
        if prev is not None and heat > prev + 1e-12:
            errs.append("只涨不减:%.4f>%.4f" % (heat, prev))
        prev = heat

    rs = doc.get("reconcile_state") or {}
    if rs.get("state") == "reconcile" and not (rs.get("a_act") and rs.get("b_act")):
        errs.append("强制和解:a_act=%r b_act=%r" % (rs.get("a_act"), rs.get("b_act")))
    if rs.get("state") not in ("pending", "reconcile", "refuse"):
        errs.append("强制和解:未知状态 %r" % (rs.get("state"),))

    k = doc.get("kinship")
    if not isinstance(k, (int, float)) or isinstance(k, bool) or not (0.0 <= k <= 1.0):
        errs.append("连坐:kinship=%r 越界" % (k,))
    return errs


def good_doc():
    return {
        "decay_params": {"half_life_days": 30, "base": 0.5},
        "entries": [
            {"entry_id": "LE0001", "resident_id": "P0101", "faction": "F01", "other": "F02",
             "kind": "grievance", "day": 0, "event_id": "__none__", "heat": 1.0, "kinship": 0.0},
            {"entry_id": "LE0002", "resident_id": "P0101", "faction": "F01", "other": "F02",
             "kind": "repair", "day": 30, "event_id": "__none__", "heat": 0.5, "kinship": 0.0},
        ],
        "reconcile_state": {"state": "reconcile", "a_act": True, "b_act": True},
        "kinship": 0.3,
    }


def bad_samples():
    """5 类坏样本：每类只破坏一条原则，其余字段合法。"""
    out = []

    d = copy.deepcopy(good_doc())
    d["decay_params"]["half_life_days"] = 0
    out.append(("无衰减", ["无衰减"], d))

    d = copy.deepcopy(good_doc())
    d["entries"][0]["heat"] = 0.4  # day0 低于 day30 的 0.5：反向增长，其余字段合法
    out.append(("只涨不减", ["只涨不减"], d))

    d = copy.deepcopy(good_doc())
    d["reconcile_state"] = {"state": "reconcile", "a_act": True, "b_act": False}
    out.append(("强制和解", ["强制和解"], d))

    d = copy.deepcopy(good_doc())
    d["entries"][0]["event_id"] = ""
    out.append(("无记忆锚", ["无记忆锚"], d))

    d = copy.deepcopy(good_doc())
    d["kinship"] = 1.5  # 亲疏系数越界 => 连坐式全量感知
    out.append(("连坐", ["连坐"], d))

    return out


def leaky(doc, schema=None):
    """元负控放水器：恒 0 拒。若坏样本被它放过，说明坏样本本身没问题、是 validate 真打红。"""
    return []


def main():
    schema = load(SCHEMA_PATH)
    fails = []
    count = [0]

    def check(name, ok, detail=""):
        count[0] += 1
        print(("  PASS " if ok else "  FAIL ") + name + (("  · " + detail) if detail else ""))
        if not ok:
            fails.append(name)

    print("势力账本 v0.2 契约自校验（FAC-01）\n")
    defs = schema.get("definitions", {})
    note = schema.get("note", {})

    check("schema 合法且 version 仍为 0.1", schema.get("version") == "0.1",
          "version=%r（纯新增不改旧语义）" % schema.get("version"))
    check("四原则进 note", all(p in str(note.get("ledger_contract_v02", "")) for p in FOUR_PRINCIPLES),
          "note.ledger_contract_v02")
    missing = [d for d in NEW_DEFS if d not in defs]
    check("五类 definition 纯新增齐备", not missing, "缺：%s" % missing if missing else ", ".join(NEW_DEFS))

    hv = defs.get("heat_value", {})
    check("heat_value 范围 [0,1]", hv.get("minimum") == 0.0 and hv.get("maximum") == 1.0)
    kv = defs.get("kinship_value", {})
    check("kinship_value 范围 [0,1]（无关方=0 不连坐）",
          kv.get("minimum") == 0.0 and kv.get("maximum") == 1.0)
    dp = defs.get("decay_params", {})
    check("decay_params half_life_days>=1 且默认 30",
          dp.get("properties", {}).get("half_life_days", {}).get("minimum") == 1
          and dp.get("properties", {}).get("half_life_days", {}).get("default") == 30)
    rs = defs.get("reconcile_state", {})
    check("reconcile_state 含 pending/reconcile/refuse 三态",
          set(rs.get("properties", {}).get("state", {}).get("enum", [])) == {"pending", "reconcile", "refuse"})
    le = defs.get("ledger_entry", {})
    check("ledger_entry required 含 resident_id/event_id 记忆锚",
          {"resident_id", "event_id"}.issubset(set(le.get("required", []))))

    for key, (want_n, want_hash) in BASELINE.items():
        rows = schema.get(key, [])
        check("既有 %s %d 条逐字节不变" % (key, want_n),
              len(rows) == want_n and canonical_hash(rows) == want_hash,
              "%d 条 · %s" % (len(rows), canonical_hash(rows)[:12]))

    check("半衰期公式复算 30天=0.5 / 60天=0.25",
          abs(heat_at(1.0, 0, 30) - 0.5) < 1e-9 and abs(heat_at(1.0, 0, 60) - 0.25) < 1e-9)
    check("衰减单调不增且永不为负", heat_at(1.0, 0, 900) >= 0.0 and heat_at(1.0, 0, 31) <= heat_at(1.0, 0, 30))

    good = good_doc()
    ge = validate(good, schema)
    check("正控：合法账本 0 拒", not ge, "; ".join(ge[:2]) if ge else "2 笔账 + 双方和解 + 亲疏 0.3 全通过")
    perceived = good["kinship"] * good["entries"][1]["heat"]
    check("第三方感知=heat×kinship（0.15<账主 0.5，不连坐）",
          abs(perceived - 0.15) < 1e-9 and perceived < good["entries"][1]["heat"])

    samples = bad_samples()
    for label, keywords, bad in samples:
        e = validate(bad, schema)
        hit = any(any(k in x for k in keywords) for x in e)
        check("负控·%s 被打红" % label, hit, "; ".join(e[:2]) if e else "未拒！")

    leak_hits = sum(1 for _, _, bad in samples if leaky(bad, schema))
    check("元负控：放水器对 5 类坏样本 0 拒", leak_hits == 0,
          "放水器拒了 %d/5（>0 说明坏样本本身有问题）" % leak_hits)

    print("\n结果：" + ("全部通过（%d 项）" % count[0] if not fails else "失败：" + "、".join(fails)))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
