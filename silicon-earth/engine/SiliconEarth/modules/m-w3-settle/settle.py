# -*- coding: utf-8 -*-
"""
m-w3-settle · 状态结算 v0.3

v0.2 按运维席意见修：①原子写（tmp+fsync+replace），不再直接截断重写；
②逐行容错，遇到坏行只计数不整跑崩；③记录 day，便于 validate 判断新鲜度。
v0.3（2026-12-03，D15 世界平衡）：每条事件后，positivity 向该区结构基线回落 DECAY。
基线=势力格局给区的结构性等级；日常事件只是 nudges，停止干活就回落——
"好事会淡、烂事也会缓"。修掉 v0.2 的单调爬到 100（六区全 growing、没有可失去的东西）。
仍是事件流的确定性折叠：删 state.json 重跑逐字节一致（T4）。

运行：python settle.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
DATA = os.path.join(HERE, "data")
REGIONS = os.path.join(ROOT, "modules", "m-w1-regions", "data", "regions.json")
EVENTS = os.path.join(ROOT, "modules", "m-w2-clock", "data", "events.jsonl")
TIME = os.path.join(ROOT, "modules", "m-w2-clock", "data", "time.json")
SCHEMA = os.path.join(ROOT, "CONTRACTS", "world.schema.json")
BASE = os.path.join(DATA, "baseline.json")
STATE = os.path.join(DATA, "state.json")
# 每条事件后保留的"偏离基线"比例：0.95 = 日常事件的影响每条衰减 5%，
# 稳态偏移 ≈ 事件均值 / 0.05（住人区约 +10，烂地≈0），九区状态因此分化而不是全部贴 100。
DECAY = 0.95


def read_json(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def write_atomic(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def band_of(positivity, bands):
    for name, (lo, hi) in bands.items():
        if lo <= positivity <= hi:
            return name
    return "waiting"


def fold_state(regions, base, events_path):
    """事件流的确定性折叠（唯一实现）。settle 写盘与 tools/check_state 重算比对都调用它，
    公式只存在这一份——改公式不会出现"门禁用旧公式把新结算判成手改"。"""
    pos = {r["id"]: float(base.get(r["id"], 50)) for r in regions}
    counts = {r["id"]: 0 for r in regions}
    bad = 0
    if os.path.exists(events_path):
        with open(events_path, encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    ev = json.loads(line)
                except Exception:
                    bad += 1
                    continue
                if not isinstance(ev, dict) or "region_id" not in ev:
                    bad += 1
                    continue
                rid = ev.get("region_id")
                if rid not in pos:
                    continue
                counts[rid] += 1
                w = ev.get("weights", {})
                b = base.get(rid, 50)
                pos[rid] = b + (pos[rid] - b) * DECAY + int(w.get("positive", 0)) - int(w.get("cost", 0))
    return pos, counts, bad


def clamp(v):
    return max(0, min(100, int(round(v))))


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    regions = read_json(REGIONS)["regions"]
    base = read_json(BASE, {"baseline": {}})["baseline"]
    bands = {k: v for k, v in read_json(SCHEMA)["state_bands"].items() if k != "note"}
    day = read_json(TIME, {"day": 0})["day"]

    pos, counts, bad = fold_state(regions, base, EVENTS)

    out = []
    for r in regions:
        p = clamp(pos[r["id"]])
        out.append({"id": r["id"], "name": r["name"], "positivity": p,
                    "state": band_of(p, bands), "events": counts[r["id"]]})

    write_atomic(STATE, {"version": "1.1", "day": day, "regions": out})
    print(f"第 {day} 天 · 结算 {len(out)} 块区域" + (f" · 跳过坏行 {bad}" if bad else ""))
    for x in out:
        print(f"  {x['name']:<6} positivity={x['positivity']:>3} · {x['state']:<10} · 事件 {x['events']}")


if __name__ == "__main__":
    sys.exit(main() or 0)
