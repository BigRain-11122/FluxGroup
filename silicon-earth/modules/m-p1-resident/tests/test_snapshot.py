# -*- coding: utf-8 -*-
"""快照契约自校验（AD-013）：按 CONTRACTS/snapshot.schema.json 从真实 data/ 现算一份快照。

证明三件事：
  1) 契约可实现：能按 note 里的 sha256 规则从真实数据算出合法快照；
  2) 正控：合法快照过契约校验，且同输入重算逐字节一致（可复算）；
  3) 负控：篡改 sha256 / 版本不匹配 / 增量游标断裂 / 多出字段 → 必须被拒。

跑法：python modules/m-p1-resident/tests/test_snapshot.py
真实 data/ 全程只读，快照只在临时目录。
"""
import hashlib
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(MODULE))
sys.path.insert(0, os.path.join(MODULE, "src"))

import paths  # noqa: E402
from store import load_json, load_events, load_memories  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SCHEMA = load_json(os.path.join(ROOT, "CONTRACTS", "snapshot.schema.json"), {}) or {}
PATTERN_OK = re.compile(r"^[0-9a-f]{64}$")


def digest(obj):
    return hashlib.sha256(
        json.dumps(obj, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()


def seal(snap):
    """按契约 note 的规则算内容摘要：去掉 sha256 字段后紧凑升序序列化。"""
    body = {k: v for k, v in snap.items() if k != "sha256"}
    return hashlib.sha256(
        json.dumps(body, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def build_snapshot():
    people = load_json(paths.PEOPLE, {}) or {}
    mem = load_json(paths.MEMORY, {}) or {}
    bonds = load_json(paths.BONDS, {}) or {}
    time_data = load_json(paths.TIME, {}) or {}
    events = load_events(paths.EVENTS)
    regions = (load_json(paths.REGIONS, {}) or {}).get("regions", [])

    snap = {
        "schema_version": 1,
        "world": "silicon-earth",
        "day": int(time_data.get("day") or 0),
        "seq": int(time_data.get("seq") or 0),
        "generated_at": "2026-12-03T00:00:00+08:00",  # 固定值：保证可复算逐字节一致
        "events_from_to": [1, len(events)],
        "cursor": {"from_seq": 0, "to_seq": int(time_data.get("seq") or 0),
                   "incremental": False},
        "counts": {
            "people": len(people.get("people", [])),
            "memories": len(mem.get("memories", [])),
            "bonds": len(bonds.get("bonds", [])),
            "events": len(events),
            "regions": len(regions),
        },
        "digests": {
            "people": digest(people.get("people", [])),
            "memory": digest(mem.get("memories", [])),
            "bonds": digest(bonds.get("bonds", [])),
            "events": digest(events),
        },
        "rules_hash": digest({"schema_v": SCHEMA.get("version"),
                              "world_schema_v": (
                                  load_json(os.path.join(ROOT, "CONTRACTS", "world.schema.json"), {})
                                  or {}).get("version")}),
    }
    snap["sha256"] = seal(snap)
    return snap


# ---------------- 轻量契约校验（对齐 world_ops 的 _check_val 思路） ----------------

def validate(snap, schema, supported_version=1):
    errs = []
    props = schema.get("properties", {})
    for k in schema.get("required", []):
        if k not in snap:
            errs.append(f"缺必填 {k}")
    if schema.get("additionalProperties") is False:
        for k in snap:
            if k not in props:
                errs.append(f"多出字段 {k}")
    if snap.get("schema_version") != supported_version:
        errs.append("schema_version 不匹配，拒绝渲染")
    for k, spec in props.items():
        if k not in snap:
            continue
        t = spec.get("type")
        if t == "integer" and not isinstance(snap[k], int):
            errs.append(f"{k} 应为 integer")
        if t == "string":
            if not isinstance(snap[k], str):
                errs.append(f"{k} 应为 string")
            pat = spec.get("pattern") or (
                SCHEMA.get("definitions", {}).get("hash64", {}) or {}).get("pattern") \
                if spec.get("$ref") else spec.get("pattern")
            if pat and isinstance(snap[k], str) and not re.match(pat, snap[k]):
                errs.append(f"{k} 不符 pattern")
        if t == "object" and spec.get("properties"):
            sub = spec
            for rk in sub.get("required", []):
                if rk not in snap[k]:
                    errs.append(f"{k}.{rk} 缺")
            for kk in snap[k]:
                if sub.get("additionalProperties") is False and kk not in sub["properties"]:
                    errs.append(f"{k}.{kk} 多出")
        if t == "array":
            if not isinstance(snap[k], list):
                errs.append(f"{k} 应为 array")
            elif len(snap[k]) < spec.get("minItems", 0) or len(snap[k]) > spec.get("maxItems", 10 ** 9):
                errs.append(f"{k} 长度越界")
    # 语义规则（note 里写的两条）
    if isinstance(snap.get("sha256"), str) and snap.get("sha256") != seal(snap):
        errs.append("sha256 与内容不符，丢弃")
    cur = snap.get("cursor") or {}
    if cur.get("incremental") and cur.get("from_seq", 0) >= cur.get("to_seq", 0):
        errs.append("增量快照游标断裂")
    return errs


def main():
    tmp = tempfile.mkdtemp(prefix="snapshot-test-")
    fails = []

    def check(name, ok, detail=""):
        print(("  ✓ " if ok else "  ✗ ") + name + (("  · " + detail) if detail else ""))
        if not ok:
            fails.append(name)

    print("快照契约自校验（AD-013）\n")
    check("契约文件存在且 JSON 合法", bool(SCHEMA.get("properties")),
          f"required {len(SCHEMA.get('required', []))} 字段")

    snap = build_snapshot()
    from store import dump_json
    dump_json(os.path.join(tmp, "snapshot.json"), snap, indent=1)
    check("从真实 data/ 现算出合法快照（契约可实现）", not validate(snap, SCHEMA),
          "day=%s · %s 人" % (snap["day"], snap["counts"]["people"]))

    snap2 = build_snapshot()
    check("同输入重算逐字节一致（可复算）", seal(snap) == seal(snap2),
          seal(snap)[:16])

    tampered = dict(snap)
    tampered["day"] = snap["day"] + 1
    check("篡改内容后 sha256 不符被拒", any("sha256" in e for e in validate(tampered, SCHEMA)))

    badver = dict(snap)
    badver["schema_version"] = 99
    check("版本不匹配被拒渲染",
          any("schema_version" in e for e in validate(badver, SCHEMA, supported_version=1)))

    broken = json.loads(json.dumps(snap))
    broken["cursor"] = {"from_seq": 500, "to_seq": 300, "incremental": True}
    broken["sha256"] = seal(broken)
    check("增量游标断裂被拒", any("游标" in e for e in validate(broken, SCHEMA)))

    extra = json.loads(json.dumps(snap))
    extra["hack"] = "x"
    extra["sha256"] = seal(extra)
    check("多出字段被拒（additionalProperties:false）",
          any("多出字段" in e for e in validate(extra, SCHEMA)))

    missing = {k: v for k, v in snap.items() if k != "counts"}
    missing["sha256"] = seal(missing)
    check("缺必填字段被拒", any("缺必填" in e for e in validate(missing, SCHEMA)))

    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
    print("\n快照自校验：" + ("全部通过（%d 项）" % 7 if not fails else "失败：" + "、".join(fails)))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
