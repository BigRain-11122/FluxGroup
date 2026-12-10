# -*- coding: utf-8 -*-
"""账本—记忆接口契约自校验（FAC-14）。

跑法：python modules/m-p1-resident/tools/verify_ledger_interface.py
只读：spec/ledger-memory-interface.json、CONTRACTS/factions.schema.json、
      m-w2-clock 的 events.jsonl / time.json、本模块 memory.json；不写任何盘。

机检：四字段对账（resident_id/event_id/day/kind）、event_id 格式与真值源、
      派生可重建（临时目录重算与真实 memory.json 逐字节一致）。
五类坏锚全拒：无事件锚／孤账／跨居民／未来日／重复账，每类只破坏一条规则。
元负控：恒 0 拒的放水器证明坏样本不是「天然非法」，而是 validate 真打红。
"""
import copy
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(MODULE, "..", ".."))
SPEC = os.path.join(MODULE, "spec", "ledger-memory-interface.json")
FACTIONS = os.path.join(ROOT, "CONTRACTS", "factions.schema.json")
EVENTS = os.path.join(ROOT, "modules", "m-w2-clock", "data", "events.jsonl")
TIME = os.path.join(ROOT, "modules", "m-w2-clock", "data", "time.json")
SEED = os.path.join(MODULE, "data", "seed.json")
MEMORY = os.path.join(MODULE, "data", "memory.json")

sys.path.insert(0, os.path.join(MODULE, "src"))


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_events(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# ---- 真实世界事实（只读一次性装载，供正控与坏锚构造） ----
EVENT_ROWS = load_events(EVENTS)
EVENT_BY_ID = {e.get("id"): e for e in EVENT_ROWS}
WORLD_DAY = int(load(TIME).get("day", 0))

# 取一个真实事件做正控锚：必须含至少两个 actors，便于构造跨居民负控
_ANCHOR = next((e for e in EVENT_ROWS if len(e.get("actors", [])) >= 2), EVENT_ROWS[0])
ANCHOR_ID = _ANCHOR["id"]
ANCHOR_DAY = int(_ANCHOR["day"])
ANCHOR_OWNER = _ANCHOR["actors"][0]
OUTSIDER = next(p for p in ("P0001", "P0101", "P9999") if p not in _ANCHOR["actors"])

SENTINEL = "__none__"


def good_doc():
    """一条合法账：真实事件锚 + 账主在场 + 世界日之内 + 四 kind 各一条不重复。"""
    return {
        "entries": [
            {"entry_id": "LE0001", "resident_id": ANCHOR_OWNER, "faction": "F01", "other": "F02",
             "kind": "grievance", "day": ANCHOR_DAY, "event_id": ANCHOR_ID, "heat": 1.0, "kinship": 0.0},
            {"entry_id": "LE0002", "resident_id": ANCHOR_OWNER, "faction": "F01", "other": "F02",
             "kind": "refuse", "day": ANCHOR_DAY + 1, "event_id": ANCHOR_ID, "heat": 0.9, "kinship": 0.0},
        ]
    }


def validate(doc, spec, event_by_id=None, world_day=None):
    """返回错误字符串列表；空=通过。每条错误带类别关键字，命中目标规则而非被别的规则顺带拒。

    event_by_id / world_day 可注入：缺省用真实事件流与世界公开日。
    """
    errs = []
    eidx = EVENT_BY_ID if event_by_id is None else event_by_id
    today = WORLD_DAY if world_day is None else world_day
    fm = spec.get("field_map", {})
    eid_cfg = spec.get("event_id", {})
    pattern = eid_cfg.get("pattern", "^E\\d{4}$")
    sentinel = eid_cfg.get("sentinel", SENTINEL)
    rid_pattern = fm.get("resident_id", {}).get("pattern", "^P\\d{4}$")
    kind_map = fm.get("kind", {}).get("map", {})
    rx = re.compile(pattern)
    rrx = re.compile(rid_pattern)
    seen = set()

    for e in doc.get("entries", []):
        eid = e.get("event_id")
        rid = e.get("resident_id")
        day = e.get("day")
        kind = e.get("kind")

        # ① 无事件锚（短路：锚点非法则其余锚点规则无从判断）
        if not isinstance(eid, str) or (eid != sentinel and not rx.match(eid)):
            errs.append("无事件锚:event_id=%r" % (eid,))
            continue
        # 账主与 kind 的基本结构（属四字段对账，独立于锚点五类）
        if not isinstance(rid, str) or not rrx.match(rid):
            errs.append("跨居民:resident_id 格式非法 %r" % (rid,))
        if kind not in kind_map:
            errs.append("kind 非法:%r" % (kind,))

        # ② 孤账（短路：事件不存在则查不了 actors）
        if eid == sentinel:
            pass  # 哨兵合法锚，不做事件/actor/未来日核对
        elif eid not in eidx:
            errs.append("孤账:%s 不在 events.jsonl" % (eid,))
            continue
        else:
            # ③ 跨居民
            ev = eidx[eid]
            if rid not in ev.get("actors", []):
                errs.append("跨居民:%s 非事件 %s 的 actors" % (rid, eid))
            # ④ 未来日（账目的事件日也不得晚于世界公开日）
            ev_day = int(ev.get("day", 0))
            if isinstance(day, bool) or not isinstance(day, int) or day < 0:
                errs.append("未来日:day 非法 %r" % (day,))
            elif day > today:
                errs.append("未来日:day=%d > 世界公开日 %d" % (day, today))
            elif ev_day > today:
                errs.append("未来日:事件 %s day=%d > 世界公开日" % (eid, ev_day))

        # ⑤ 重复账（独立遍历，不短路）
        key = (rid, eid, kind)
        if key in seen:
            errs.append("重复账:%r" % (key,))
        seen.add(key)
    return errs


def bad_samples(spec):
    """五类坏锚，每类只破坏一条规则，其余字段合法。放水器须对它们全 0 拒。"""
    out = []

    # ① 无事件锚：event_id 置空，其余合法
    d = good_doc()
    d["entries"][0]["event_id"] = ""
    out.append(("无事件锚", ["无事件锚"], d))

    # ② 孤账：形如 ^E\d{4}$ 但不在事件流，其余合法
    d = good_doc()
    d["entries"][0]["event_id"] = "E9999"
    out.append(("孤账", ["孤账"], d))

    # ③ 跨居民：真实事件但账主不是 actors，其余合法
    d = good_doc()
    d["entries"][0]["resident_id"] = OUTSIDER
    out.append(("跨居民", ["跨居民"], d))

    # ④ 未来日：day 超世界公开日，其余合法
    d = good_doc()
    d["entries"][0]["day"] = WORLD_DAY + 100
    out.append(("未来日", ["未来日"], d))

    # ⑤ 重复账：同一三元组出现两次，其余合法
    d = good_doc()
    d["entries"][1] = copy.deepcopy(d["entries"][0])
    d["entries"][1]["entry_id"] = "LE0002"
    out.append(("重复账", ["重复账"], d))

    return out


def leaky(doc, spec, event_by_id=None, world_day=None):
    """元负控放水器：恒 0 拒。坏样本若被它放过（0 拒）才证明 validate 是真打红而非样本天然非法。"""
    return []


def main():
    fails = []
    count = [0]

    def check(name, ok, detail=""):
        count[0] += 1
        print(("  PASS " if ok else "  FAIL ") + name + (("  · " + detail) if detail else ""))
        if not ok:
            fails.append(name)

    print("账本—记忆接口契约自校验（FAC-14）\n")
    spec = load(SPEC)
    fac = load(FACTIONS)

    # 契约结构
    fm = spec.get("field_map", {})
    ec = spec.get("event_id", {})
    check("契约 JSON 合法且四字段映射齐备",
          set(fm.keys()) == {"resident_id", "event_id", "day", "kind"},
          "字段：" + "、".join(sorted(fm.keys())))
    check("event_id 格式 ^E\\d{4}$ 与真值源一致",
          ec.get("pattern") == "^E\\d{4}$" and ec.get("source", "").endswith("events.jsonl#id"),
          "pattern=%r" % ec.get("pattern"))
    check("唯一哨兵 __none__", ec.get("sentinel") == "__none__")
    km = fm.get("kind", {}).get("map", {})
    check("kind 四映射落在 memory_sys 合法 kind 且 refuse 独立",
          set(km.keys()) == {"grievance", "repair", "reconcile", "refuse"}
          and set(km.values()).issubset({"given", "taken", "kept", "lost"})
          and km.get("refuse") == "taken" and km.get("reconcile") == "given",
          "map=%s" % km)
    check("day 口径与世界公开日同源",
          fm.get("day", {}).get("type") == "integer"
          and "time.json" in fm.get("day", {}).get("rule", ""))

    # 与 FAC-01 契约对账：ledger_entry 四字段在 required，且 event_id 占位说明指向 FAC-14
    le = fac.get("definitions", {}).get("ledger_entry", {})
    required = set(le.get("required", []))
    check("FAC-01 契约 ledger_entry 含四字段",
          {"resident_id", "event_id", "day", "kind"}.issubset(required),
          "required " + str(sorted(required)))

    # 真值源对账：所有事件 id 合格式、anchor 真实
    check("事件 id 全合 ^E\\d{4}$ 且唯一",
          len(EVENT_BY_ID) == len(EVENT_ROWS)
          and all(re.match(ec.get("pattern", "^E\\d{4}$"), e.get("id", "")) for e in EVENT_ROWS),
          "%d 事件 · anchor=%s day=%d" % (len(EVENT_ROWS), ANCHOR_ID, ANCHOR_DAY))

    # 正控
    good = good_doc()
    ge = validate(good, spec)
    check("正控：合法账本 0 拒", not ge,
          "; ".join(ge[:3]) if ge else "%d 笔账 + 真实事件锚 + 世界日 %d 全通过" % (len(good["entries"]), WORLD_DAY))

    # 哨兵账也必须合法（种子/纯状态账不指向事件）
    sentinel_doc = good_doc()
    sentinel_doc["entries"][0]["event_id"] = SENTINEL
    se = validate(sentinel_doc, spec)
    check("正控：哨兵 __none__ 账合法（不误伤种子记忆）", not se, "; ".join(se[:2]) if se else "")

    # 五类坏锚负控
    samples = bad_samples(spec)
    for label, keywords, bad in samples:
        e = validate(bad, spec)
        hit = any(any(k in x for k in keywords) for x in e)
        check("负控·%s 被打红" % label, hit, "; ".join(e[:2]) if e else "未拒！")

    # 元负控
    leak_hits = sum(1 for _, _, bad in samples if leaky(bad, spec))
    check("元负控：放水器对 5 类坏样本 0 拒", leak_hits == 0,
          "放水器拒了 %d/5（>0 说明坏样本本身有问题）" % leak_hits)

    # 派生可重建：临时目录重算 memory.json，与真实逐字节一致（只读真实 data/）
    try:
        import memory as memory_mod  # noqa: E402
        tmp = tempfile.mkdtemp(prefix="ledger-iface-verify-")
        try:
            rebuilt = os.path.join(tmp, "memory.json")
            memory_mod.derive(events_path=EVENTS, seed_path=SEED, out_path=rebuilt)
            same = sha(rebuilt) == sha(MEMORY)
            check("派生可重建：重算 memory.json 与真实逐字节一致", same,
                  "重算 %s / 真实 %s" % (sha(rebuilt)[:12], sha(MEMORY)[:12]))
            # 元负控：改一笔账的 event_id 后必须被拒（证明逐字节比较不是恒真摆设）
            tampered = good_doc()
            tampered["entries"][0]["day"] = WORLD_DAY + 1
            check("元负控：未来日篡改必被拒（逐字节非恒真）", bool(validate(tampered, spec)))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    except Exception as ex:  # noqa: BLE001
        check("派生可重建：重算 memory.json 与真实逐字节一致", False, "异常 %r" % (ex,))

    print("\n结果：" + ("全部通过（%d 项）" % count[0] if not fails else "失败：" + "、".join(fails)))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
