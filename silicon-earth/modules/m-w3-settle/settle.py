# -*- coding: utf-8 -*-
"""
m-w3-settle · 状态结算 v0.3

v0.2 按运维席意见修：①原子写（tmp+fsync+replace），不再直接截断重写；
②逐行容错，遇到坏行只计数不整跑崩；③记录 day，便于 validate 判断新鲜度。

v0.3（W1 世界内核）：①每个数据路径可用 SILICON_* 环境变量注入临时目录；
②核心算法抽成纯函数 compute()，同输入必同输出，输出字节格式不变。
玩家三动作（help/ask/mark）只通过事件的 weights 与事件数影响这里，
不另开后门：verify 就是用「区事件数 + positivity」核这一条腿。

运行：python settle.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))


def _env_path(key, default):
    """W1 隔离测试用；不设环境变量时仍是生产路径。"""
    return os.environ.get(key) or default


DATA = _env_path("SILICON_SETTLE_DATA", os.path.join(HERE, "data"))
REGIONS = _env_path("SILICON_REGIONS", os.path.join(ROOT, "modules", "m-w1-regions", "data", "regions.json"))
EVENTS = _env_path("SILICON_EVENTS", os.path.join(ROOT, "modules", "m-w2-clock", "data", "events.jsonl"))
TIME = _env_path("SILICON_TIME", os.path.join(ROOT, "modules", "m-w2-clock", "data", "time.json"))
SCHEMA = _env_path("SILICON_SCHEMA", os.path.join(ROOT, "CONTRACTS", "world.schema.json"))
BASE = _env_path("SILICON_BASE", os.path.join(DATA, "baseline.json"))
STATE = _env_path("SILICON_STATE", os.path.join(DATA, "state.json"))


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


def compute(regions, base, bands, events):
    """纯函数：区域定义 + 基线 + 状态带 + 事件序列 → (区域结算列表, 坏行数)。

    不读文件、不写文件、不取时间；确定性测试直接喂同一组输入即可逐字节对账。
    """
    pos = {r["id"]: int(base.get(r["id"], 50)) for r in regions}
    counts = {r["id"]: 0 for r in regions}
    bad = 0

    for ev in events:
        if not isinstance(ev, dict) or "region_id" not in ev:
            bad += 1
            continue
        rid = ev.get("region_id")
        if rid not in pos:
            continue
        counts[rid] += 1
        w = ev.get("weights", {})
        pos[rid] += int(w.get("positive", 0)) - int(w.get("cost", 0))

    out = []
    for r in regions:
        p = max(0, min(100, pos[r["id"]]))
        out.append({"id": r["id"], "name": r["name"], "positivity": p,
                    "state": band_of(p, bands), "events": counts[r["id"]]})
    return out, bad


def read_events(path=EVENTS):
    """逐行容错读事件；坏行以 None 占位交给 compute 计数，保持 v0.2 语义。"""
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except Exception:
                rows.append(None)
    return rows


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    regions = read_json(REGIONS)["regions"]
    base = read_json(BASE, {"baseline": {}})["baseline"]
    bands = {k: v for k, v in read_json(SCHEMA)["state_bands"].items() if k != "note"}
    day = read_json(TIME, {"day": 0})["day"]

    out, bad = compute(regions, base, bands, read_events())
    write_atomic(STATE, {"version": "1.1", "day": day, "regions": out})
    print(f"第 {day} 天 · 结算 {len(out)} 块区域" + (f" · 跳过坏行 {bad}" if bad else ""))
    for x in out:
        print(f"  {x['name']:<6} positivity={x['positivity']:>3} · {x['state']:<10} · 事件 {x['events']}")
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
