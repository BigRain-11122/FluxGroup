# -*- coding: utf-8 -*-
"""
m-w3-settle · 算力供给 v1.0（GEOPOLITICS 跃迁二「算力即石油」· S3 step 1）

一个纯函数 supply(day, regions_state, events)：由能量洲（R04）的 positivity、各区自身状态、
近 7 天的断电事件，算出每区当天的算力配额（0.5–1.0）与价格（1.0–3.0）。
不读盘、不随机、不改入参——同输入同输出；删掉 supply.json 重跑逐字节一致。

为什么是"会丢"：电站不行时先少给（配额↓），再变贵（价格↑）；价格 ≥ 2.0 打 blackmarket
信号。黑市不单独建模，从价格里自己长出来（"先做会丢，经济自然长出"，REFERENCES #10）。

每区公式：
  1 基础 1.0；能量洲 positivity 每低于 70 一分扣 0.01（68→0.98）。电是大家的，所有区都吃这一刀。
  2 本区状态再乘：repairing ×0.95 / waiting ×0.9 / dispersing ×0.8 / stalled ×0.7。
  3 近 7 天（day−6 … day，含当天）能量洲有 blackout 的，每多一天再 ×0.93；本区有 blackout 的
    再 ×0.97（同一天多条只算一天；R04 自己断电两条都吃）。
  4 钳到 [0.5, 1.0] 保留 4 位；价格 = 1 + (1 − 配额) × 4，钳到 [1, 3]。

入参形状：
  regions_state  state.json 整包（{"regions": [...]}），或它的 regions 列表，或 {区id: {...}}
  events         events.jsonl 的对象列表，只用 day / region_id / type 三个字段

why 码：energy_pos=67（能量洲低于 70）· state=repairing（本区状态折扣）· r04_blackout_days=2 ·
        local_blackout_days=1 · blackmarket（价格 ≥ 2.0）· full（没被打折）· energy_unknown（状态里没有 R04）

运行：python modules/m-w3-settle/supply.py   → 写 data/supply.json（派生物，不进 git）并打印一表
测试：python modules/m-w3-settle/tests/test_supply.py（rc 0/1）
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
DATA = os.path.join(HERE, "data")
STATE = os.path.join(DATA, "state.json")
OUT = os.path.join(DATA, "supply.json")
EVENTS = os.path.join(ROOT, "modules", "m-w2-clock", "data", "events.jsonl")
TIME = os.path.join(ROOT, "modules", "m-w2-clock", "data", "time.json")

ENERGY_REGION = "R04"        # 能量洲：电从这里出，它不行所有人都少电
ENERGY_FULL = 70             # 能量洲 positivity 到这条线就不扣
POINT = 0.01                 # 每低一分扣多少配额
WINDOW = 7                   # "近 7 天" = day−6 … day（含当天）
ENERGY_DAY_MULT = 0.93       # 近 7 天能量洲每多一个断电日
LOCAL_BLACKOUT_MULT = 0.97   # 近 7 天本区断过电（只乘一次）
STATE_MULT = {"repairing": 0.95, "waiting": 0.9, "dispersing": 0.8, "stalled": 0.7}
BLACKOUT_TYPE = "blackout"
Q_MIN, Q_MAX = 0.5, 1.0
P_MIN, P_MAX = 1.0, 3.0
PRICE_GAIN = 4.0             # 价格 = 1 + (1 − 配额) × 4
BLACKMARKET_AT = 2.0         # 价格到这条线 = 黑市信号


def _num(v):
    """转 float；转不了（None / 乱码 / NaN）返回 None。"""
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if x == x else None


def _int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _rows(regions_state):
    """三种形状统一成 [(id, positivity, state)]，保持输入顺序；没有 id 的行跳过。"""
    if isinstance(regions_state, dict) and "regions" in regions_state:
        regions_state = regions_state["regions"]
    if isinstance(regions_state, dict):
        pairs = [(rid, r) for rid, r in regions_state.items() if isinstance(r, dict)]
    else:
        pairs = [(r.get("id"), r) for r in (regions_state or []) if isinstance(r, dict)]
    out = []
    for rid, r in pairs:
        if rid is None:
            continue
        out.append((str(rid), _num(r.get("positivity")), r.get("state")))
    return out


def blackout_days(day, events):
    """近 WINDOW 天里：能量洲断电的日子集合，以及每区各自断电的日子集合。
    只算天数——同一天多条 blackout 算一天；窗外（含未来）的事件不算。"""
    lo = day - WINDOW + 1
    energy, local = set(), {}
    for ev in events or []:
        if not isinstance(ev, dict):
            continue
        if str(ev.get("type") or "").strip().lower() != BLACKOUT_TYPE:
            continue
        d = _int(ev.get("day"))
        if d is None or d < lo or d > day:
            continue
        rid = ev.get("region_id")
        if rid is None:
            continue
        rid = str(rid)
        local.setdefault(rid, set()).add(d)
        if rid == ENERGY_REGION:
            energy.add(d)
    return energy, local


def supply(day, regions_state, events):
    """纯函数：算每区当天的算力配额与价格（公式见模块 docstring）。

    返回 {"day", "quota": {区: 0.5–1.0}, "price": {区: 1.0–3.0}, "why": {区: [码...]}}，
    区的顺序与输入一致。
    """
    day = int(day)
    rows = _rows(regions_state)
    energy_pos = next((p for rid, p, _ in rows if rid == ENERGY_REGION), None)
    energy_days, local_days = blackout_days(day, events)

    deficit = 0.0
    if energy_pos is not None:
        deficit = max(0.0, ENERGY_FULL - min(100.0, max(0.0, energy_pos)))
    base = 1.0 - POINT * deficit
    n_energy = len(energy_days)

    quota, price, why = {}, {}, {}
    for rid, _pos, state in rows:
        q, codes = base, []
        if energy_pos is None:
            codes.append("energy_unknown")
        elif deficit > 0:
            codes.append("energy_pos=%g" % energy_pos)
        mult = STATE_MULT.get(state) if isinstance(state, str) else None
        if mult is not None:
            q *= mult
            codes.append("state=%s" % state)
        if n_energy:
            q *= ENERGY_DAY_MULT ** n_energy
            codes.append("r04_blackout_days=%d" % n_energy)
        n_local = len(local_days.get(rid, ()))
        if n_local:
            q *= LOCAL_BLACKOUT_MULT
            codes.append("local_blackout_days=%d" % n_local)
        q = round(min(Q_MAX, max(Q_MIN, q)), 4)
        p = round(min(P_MAX, max(P_MIN, 1.0 + (1.0 - q) * PRICE_GAIN)), 4)
        if p >= BLACKMARKET_AT:
            codes.append("blackmarket")
        quota[rid] = q
        price[rid] = p
        why[rid] = codes or ["full"]
    return {"day": day, "quota": quota, "price": price, "why": why}


def read_json(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def load_events(path):
    """逐行容错：坏行只计数，不让整跑崩（同 settle）。"""
    out, bad = [], 0
    if os.path.exists(path):
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    ev = json.loads(line)
                except Exception:
                    bad += 1
                    continue
                if isinstance(ev, dict):
                    out.append(ev)
                else:
                    bad += 1
    return out, bad


def write_atomic(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _pad(s, width):
    """按显示宽度补空格（中日韩字符算 2 格），表格对齐用。"""
    w = sum(2 if ord(ch) > 0x2E7F else 1 for ch in s)
    return s + " " * max(0, width - w)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    state = read_json(STATE)
    if not isinstance(state, dict) or not state.get("regions"):
        print("✗ 缺 state.json：先跑 python modules/m-w3-settle/settle.py")
        return 1
    events, bad = load_events(EVENTS)
    clock = read_json(TIME) or {}
    day = clock.get("day")
    if day is None:
        day = state.get("day", 0)
    if state.get("day") != day:
        print(f"⚠ state.json 是第 {state.get('day')} 天的，时钟已到第 {day} 天："
              f"先重跑 settle.py，下面的配额用的是旧状态")

    result = supply(day, state, events)
    write_atomic(OUT, result)

    info = {str(r.get("id")): r for r in state["regions"] if isinstance(r, dict)}
    energy = info.get(ENERGY_REGION, {})
    energy_days, _ = blackout_days(day, events)
    tail = f" · 跳过坏行 {bad}" if bad else ""
    print(f"第 {day} 天 · 算力供给 {len(result['quota'])} 块区域 · "
          f"能量洲 positivity={energy.get('positivity')} state={energy.get('state')} · "
          f"近 {WINDOW} 天能量洲断电 {len(energy_days)} 天{tail}")
    print("  " + _pad("区", 6) + _pad("名称", 8) + _pad("状态", 11)
          + _pad("配额", 8) + _pad("价格", 8) + "为什么")
    for rid in result["quota"]:
        r = info.get(rid, {})
        print("  " + _pad(rid, 6) + _pad(str(r.get("name", "")), 8)
              + _pad(str(r.get("state", "")), 11)
              + _pad("%.4f" % result["quota"][rid], 8)
              + _pad("%.4f" % result["price"][rid], 8)
              + " ".join(result["why"][rid]))
    print("已写 " + os.path.relpath(OUT, ROOT).replace(os.sep, "/"))
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
