# -*- coding: utf-8 -*-
"""
m-w3-settle · 街区发展阶梯 v2.0（B44 裁决 · 零和化）

D15 让 positivity 向结构基线回落——"好事会淡、烂事也会缓"，但基线本身是势力格局给死的，
世界跑多久，区的结构等级都不动。阶梯补上另一半：一个区**连续 90 天**净贡献够高、又没怎么出事，
说明结构真的变了，基线整个上移；连续够低、或出事够多，基线下移。移的是"回落的位置"，
不是当天的读数——把一个区撑起来、撑够久，这个区就真的变了。

v1.0 的问题（D15 复发）：每区各自判定升降，事件流本身净偏正（正 +571 / 代价 −288），
36 次迁移全上漂、六区全 growing。**升迁不是白来的**——一个区变好，必须由另一个区变坏来付账。

零和规则（每区，从事件流逐日回放；窗 = 最近 90 天 day−89 … day，含当天）：
  窗内净贡献 = Σ(positive − cost)；坏事数 = 窗内 type 为 blackout / breach 的事件条数（按条不按天）。
  升迁候选：净贡献 ≥ +8 且 坏事 ≤ 2
  付款区：  净贡献 ≤ −6 的区（可多个），按净贡献从低到高（最差优先）排队
  降迁候选：净贡献 ≤ −6 或 坏事 ≥ 5
  ① 每个升迁必须认领一个付款区：升迁 +3、付款区 −3，成对记一条 trace。没有能动的付款区
     （净贡献都不 ≤ −6，或都在保底 20 上）→ 这次升迁**推迟不迁**，记 why="no_payer"。
     同一次推迟只在"连续候选"的第一天记一行，不会天天刷屏。
  ② 付款区这一笔 −3 同时也兑现了它自己的降迁（一次变动只算一次，不重复付）。
     没被认领的降迁候选仍单独 −3——结构位可以整体变差，但不能整体变好。
  ③ 其余不变：±3、钳 20–95、每区每 30 天最多迁一次（防抖）、历史不满一窗（90 天）不评估、
     已在顶/底、数值不动的那次不算迁移，也不占防抖；起点被手调到界外的，只许往界内走。

**零和不变式**：成对迁移一升一降，基线总和严格不变；纯降迁让总和减少（世界变差），
永远不会增加。真实回放（第 818 天）只有 1 对 + 1 笔纯降，总和 495 → 492。

阈值按事件密度标定（集成席裁决 2026-12-04，原阈值与原因见 MODULE.md「街区发展阶梯」）：
真实世界约 1 条事件/天/世界，摊到每区每 90 天窗只有 ≈10 条，初稿的 +25 / −20 / ≥8 永远够不到；
事件密度上升时要复核这四个数。

ladder(events, baseline, day) 是纯函数：不读盘、不随机、不改入参——同输入同输出。
它不看"今天够不够"，而是把事件流从第一天回放到今天，算出每一步迁移发生在哪一天。

写回与幂等：baseline.json 的 baseline 是"当前基线"（settle 读它）；_meta.seed 是"回放起点"。
首次运行（没有 _meta）以盘上 baseline 为起点；之后每次都从 _meta.seed 整段重放，
所以写回之后再跑、跑一百次，baseline 与 trace 都逐字节相同——迁移只由事件流决定，
不会因为"盘上已经加过一次"而再加一次。写回只动"阶梯管着的区"（回放里有迁移的区），
别的区的值原样保留；所以手调基线：没迁移过的区直接改 baseline，迁移过的区要改 _meta.seed
（只改 baseline 会在下次运行时被算回去）。

运行：python modules/m-w3-settle/ladder.py [--dry-run]
      → 写 data/baseline.json（改值 + _meta）与 data/baseline-migration.jsonl（trace，不进 git）
测试：python modules/m-w3-settle/tests/test_ladder.py（rc 0/1）
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
DATA = os.path.join(HERE, "data")
BASE = os.path.join(DATA, "baseline.json")
TRACE = os.path.join(DATA, "baseline-migration.jsonl")
REGIONS = os.path.join(ROOT, "modules", "m-w1-regions", "data", "regions.json")
EVENTS = os.path.join(ROOT, "modules", "m-w2-clock", "data", "events.jsonl")
TIME = os.path.join(ROOT, "modules", "m-w2-clock", "data", "time.json")

WINDOW = 90            # 滑窗长度（天）：day−89 … day，含当天
STEP = 3               # 每次迁移的幅度
# 四个阈值按事件密度标定（集成席裁决 2026-12-04，原因见 MODULE.md）：真实世界约 1 条事件/天/世界，
# 摊到每区每 90 天窗只有 ≈10 条；初稿 25 / −20 / 2 / 8 是按合成事件流（每区每天都有事）拍的，
# 在真实世界里永远够不到。事件密度上升时要复核，否则会退化成每 30 天迁一次。
UP_NET = +8            # 窗内净贡献 ≥ +8 …
BAD_MAX_UP = 2         # … 且 blackout+breach ≤ 2 条 → 升迁候选（要认领付款区）
DOWN_NET = -6          # 窗内净贡献 ≤ −6 → 降迁候选，也是付款区的门槛 …
BAD_MIN_DOWN = 5       # … 或 blackout+breach ≥ 5 条 → 降迁候选
DEBOUNCE = 30          # 每区每 30 天最多迁移一次
LEVEL_MIN, LEVEL_MAX = 20, 95
BAD_TYPES = ("blackout", "breach")
MAX_SPAN = 10 ** 7     # 回放天数上限：超过说明 day 传错了，宁可报错也不挂着转

TRACE_KEYS = ["day", "up", "down", "up_net", "down_net", "why"]


def _int(v):
    """转 int；转不了（None / 乱码 / NaN / bool）返回 None。"""
    if isinstance(v, bool):
        return None
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _level(v, where):
    n = _int(v)
    if n is None:
        raise ValueError("基线不是整数：%s=%r" % (where, v))
    return n


def _origin(baseline):
    """回放起点 {区: 基线}，保持键序。

    接受 {区: 基线}，或 baseline.json 整包：有 _meta.seed 就以它为起点（写回后再跑结果不变），
    没有 _meta（首次）就以 baseline 为起点。整包里有、起点里没有的区（后来新增的），以盘上现值为起点。
    有 _meta 却没有可用 seed 的，直接报错——起点不明就重放，等于把过去的迁移再加一遍。
    （main 写回时，没迁移过的区的 seed 会刷新成盘上现值，所以手调这些区不需要动 _meta。）
    """
    if isinstance(baseline, dict) and isinstance(baseline.get("baseline"), dict):
        cur = baseline["baseline"]
        meta = baseline.get("_meta")
        if meta is None or meta == {}:
            seed = {}
        elif isinstance(meta, dict) and isinstance(meta.get("seed"), dict):
            seed = meta["seed"]
        else:
            raise ValueError("baseline.json 有 _meta 但没有 _meta.seed：回放起点不明，拒绝重放")
        return {str(rid): _level(seed[rid] if rid in seed else cur[rid], rid) for rid in cur}
    if baseline is None:
        return {}
    if not isinstance(baseline, dict):
        raise ValueError("baseline 应是 {区: 基线} 或 baseline.json 整包，不是 %s" % type(baseline).__name__)
    return {str(rid): _level(v, rid) for rid, v in baseline.items()}


def _parse(ev, known, day):
    """一条事件 → (day, 区, 净贡献, 是否坏事)；用不了的返回 None
    （非字典 / 缺 day / 缺区 / 未知区 / 今天之后的事件）。weights 缺字段按 0 算。"""
    if not isinstance(ev, dict):
        return None
    d = _int(ev.get("day"))
    rid = ev.get("region_id")
    if d is None or rid is None or d > day:
        return None
    rid = str(rid)
    if rid not in known:
        return None
    w = ev.get("weights")
    w = w if isinstance(w, dict) else {}
    net = (_int(w.get("positive", 0)) or 0) - (_int(w.get("cost", 0)) or 0)
    bad = 1 if str(ev.get("type") or "").strip().lower() in BAD_TYPES else 0
    return d, rid, net, bad


def _tally(events, known, day):
    """可用事件按天分桶：{天: [(区, 净贡献, 是否坏事), ...]}。"""
    by_day = {}
    for ev in events or []:
        hit = _parse(ev, known, day)
        if hit is None:
            continue
        by_day.setdefault(hit[0], []).append(hit[1:])
    return by_day


def _move(level, delta):
    """走一步并钳到 [LEVEL_MIN, LEVEL_MAX]；只许朝 delta 的方向走——
    起点本来就在界外（手调出去的）时，不许被钳制"弹"回界内。"""
    if delta > 0:
        return max(level, min(level + delta, LEVEL_MAX))
    return min(level, max(level + delta, LEVEL_MIN))


def _can(level, delta):
    """这一区还走不走得动 delta 方向（至少 1 点）？已在界上走不动就不算迁移。"""
    return _move(level, delta) != level


def _full(level, delta):
    """这一区还走不走得动**满满一步** delta？成对迁移两边都必须走满 ±STEP，
    否则基线总和会被钳制吃掉——零和就破了。"""
    return _move(level, delta) == level + delta


def _why_up(n, b):
    return "net>=+%d; net=%+d; bad=%d" % (UP_NET, n, b)


def _why_down(n, b):
    if n <= DOWN_NET:
        return "net<=%d; net=%+d; bad=%d" % (DOWN_NET, n, b)
    return "bad>=%d; net=%+d; bad=%d" % (BAD_MIN_DOWN, n, b)


def ladder(events, baseline, day):
    """纯函数：逐日回放事件流，算出每区的结构基线新值与每一步迁移（规则见模块 docstring）。

    events    events.jsonl 的对象列表，只用 day / region_id / type / weights
    baseline  {区: 基线} 或 baseline.json 整包——含义是回放起点（见 _origin）
    day       今天（世界时钟）；之后的事件不算
    返回 {"day", "levels": {区: 基线新值}, "migrations": [{day, up, down, up_net, down_net, why}]}，
    levels 保持 baseline 的键序，migrations 按天、再按"先升迁（区序）后纯降（区序）"排好。
    up / down 是区 id；纯降迁 up=None，推迟的升迁 down=None（why="no_payer"）。
    """
    day = _int(day)
    if day is None:
        raise ValueError("day 不是整数：%r" % (day,))
    levels = _origin(baseline)
    order = list(levels)
    net = dict.fromkeys(order, 0)
    bad = dict.fromkeys(order, 0)
    by_day = _tally(events, set(order), day)
    migrations = []
    if not by_day:
        return {"day": day, "levels": levels, "migrations": migrations}
    first = min(by_day)
    if day - first > MAX_SPAN:
        raise ValueError("回放跨 %d 天，超过上限 %d：day=%r 是不是传错了" % (day - first, MAX_SPAN, day))

    last = {}          # {区: 上次迁移日}——防抖
    deferred = set()   # 已经记过 no_payer 的区（连续候选只在第一天记一行）
    for d in range(first, day + 1):
        for rid, n, b in by_day.get(d - WINDOW, ()):      # 滑出窗
            net[rid] -= n
            bad[rid] -= b
        for rid, n, b in by_day.get(d, ()):               # 滑入窗
            net[rid] += n
            bad[rid] += b
        if d - first < WINDOW - 1:
            continue                                      # 历史不满一窗：不评估

        ups, downs = [], []
        for rid in order:
            prev = last.get(rid)
            if prev is not None and d - prev < DEBOUNCE:
                continue                                  # 防抖：30 天内不再迁
            n, b = net[rid], bad[rid]
            if n >= UP_NET and b <= BAD_MAX_UP:
                ups.append(rid)
            elif n <= DOWN_NET or b >= BAD_MIN_DOWN:
                downs.append(rid)

        # 付款区：净贡献 ≤ −6 且还降得动满满一步；最差（净贡献最低）优先，同分按区序。
        pool = sorted((r for r in downs if net[r] <= DOWN_NET and _full(levels[r], -STEP)),
                      key=lambda r: (net[r], order.index(r)))

        paid = set()                                      # 这一笔 −3 已经兑现过降迁的区
        for rid in ups:
            if not _full(levels[rid], STEP):              # 已在顶/界外上不去：不算迁移，也不占防抖
                deferred.discard(rid)
                continue
            payer = pool.pop(0) if pool else None
            if payer is None:                             # 没人付账 → 推迟不迁
                if rid not in deferred:
                    migrations.append({"day": d, "up": rid, "down": None, "up_net": net[rid],
                                       "down_net": None, "why": "no_payer"})
                    deferred.add(rid)
                continue
            deferred.discard(rid)
            up_from, down_from = levels[rid], levels[payer]
            migrations.append({"day": d, "up": rid, "down": payer, "up_net": net[rid],
                               "down_net": net[payer], "why": _why_up(net[rid], bad[rid])})
            levels[rid] = _move(up_from, STEP)
            levels[payer] = _move(down_from, -STEP)
            last[rid] = last[payer] = d
            paid.add(payer)

        for rid in downs:                                 # 没被认领的降迁：单独降
            if rid in paid or not _can(levels[rid], -STEP):
                continue
            n, b = net[rid], bad[rid]
            migrations.append({"day": d, "up": None, "down": rid, "up_net": None,
                               "down_net": n, "why": _why_down(n, b)})
            levels[rid] = _move(levels[rid], -STEP)
            last[rid] = d
    return {"day": day, "levels": levels, "migrations": migrations}


def read_json(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def load_events(path):
    """逐行容错：坏行只计数，不让整跑崩（同 settle / supply）。"""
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


def write_lines_atomic(path, lines):
    """一行一个 JSON，整份重写（回放是幂等的，trace 不追加——追加会把同一步记两遍）。"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        for line in lines:
            f.write(line + "\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _pad(s, width):
    """按显示宽度补空格（中日韩字符算 2 格），表格对齐用。"""
    w = sum(2 if ord(ch) > 0x2E7F else 1 for ch in s)
    return s + " " * max(0, width - w)


def _names():
    names = {}
    try:
        with open(REGIONS, encoding="utf-8") as f:
            for r in json.load(f)["regions"]:
                names[str(r.get("id"))] = str(r.get("name", ""))
    except Exception:
        pass
    return names


def _rel(p):
    try:
        return os.path.relpath(p, ROOT).replace(os.sep, "/")
    except ValueError:
        return p


def _split(mig):
    """trace 拆成三堆：成对迁移 / 纯降 / 推迟（no_payer）。"""
    pairs = [m for m in mig if m["up"] and m["down"]]
    downs = [m for m in mig if not m["up"]]
    deferred = [m for m in mig if m["up"] and not m["down"]]
    return pairs, downs, deferred


def main(argv=None, base=BASE, trace=TRACE, events_path=EVENTS, time_path=TIME):
    """读世界 → 回放 → 写回 baseline.json 与 trace。路径参数默认指向本模块，测试可以指到临时世界。"""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    argv = list(sys.argv[1:] if argv is None else argv)
    dry = "--dry-run" in argv
    if [a for a in argv if a != "--dry-run"]:
        print("用法：python modules/m-w3-settle/ladder.py [--dry-run]")
        return 1

    doc = read_json(base)
    if not isinstance(doc, dict) or not isinstance(doc.get("baseline"), dict) or not doc["baseline"]:
        print("✗ " + _rel(base) + " 缺失或没有 baseline：先跑 python tools/setup.py")
        return 1
    events, bad_lines = load_events(events_path)
    clock = read_json(time_path)
    day = _int(clock.get("day")) if isinstance(clock, dict) else None
    if day is None:                                       # 没有时钟：以最后一条事件为准
        day = max((_int(e.get("day")) or 0 for e in events if isinstance(e, dict)), default=0)
    try:
        result = ladder(events, doc, day)
        origin = _origin(doc)
        cur = {rid: _level(v, rid) for rid, v in doc["baseline"].items()}
    except ValueError as e:
        print("✗ " + str(e))
        return 1
    levels, mig = result["levels"], result["migrations"]
    pairs, down_only, deferred = _split(mig)

    by_day = _tally(events, set(cur), day)
    first = min(by_day) if by_day else None
    wnet, wbad = dict.fromkeys(cur, 0), dict.fromkeys(cur, 0)
    for d, rows in by_day.items():
        if d > day - WINDOW:
            for rid, n, b in rows:
                wnet[rid] += n
                wbad[rid] += b
    names, per, moved = _names(), {}, set()
    for m in mig:
        for rid in (m["up"], m["down"]):
            if rid:
                per.setdefault(rid, []).append(m)
        if m["up"] and m["down"]:
            moved.update((m["up"], m["down"]))
        elif m["down"]:
            moved.add(m["down"])

    span = "回放 %d→%d 天" % (first, day) if first is not None else "没有可用事件"
    print("第 %d 天 · 街区发展阶梯（零和）· %s · 事件 %d 条%s · 迁移 %d 次%s"
          % (day, span, len(events), "（跳过坏行 %d）" % bad_lines if bad_lines else "",
             len(mig), "（预演，不写盘）" if dry else ""))
    print("  成对 %d · 纯降 %d · 推迟 %d · 基线总和 %d → %d（%+d）"
          % (len(pairs), len(down_only), len(deferred), sum(cur.values()), sum(levels.values()),
             sum(levels.values()) - sum(cur.values())))
    print("  " + _pad("区", 6) + _pad("名称", 10) + _pad("基线", 12) + _pad("近 90 天", 18) + "阶梯")
    for rid in cur:
        ms = per.get(rid, [])
        ups = [m for m in ms if m["up"] == rid and m["down"]]
        dns = [m for m in ms if m["down"] == rid]
        bits = []
        if ups:
            bits.append("升 %d 次" % len(ups))
        if dns:
            bits.append("付/降 %d 次" % len(dns))
        if any(m["why"] == "no_payer" and m["up"] == rid for m in ms):
            bits.append("有推迟")
        tail = " · ".join(bits) if bits else "不动"
        print("  " + _pad(rid, 6) + _pad(names.get(rid, ""), 10)
              + _pad("%d → %d" % (cur[rid], levels[rid]), 12)
              + _pad("净 %+d / 坏事 %d" % (wnet[rid], wbad[rid]), 18) + tail)
    shown = dict(cur)                                     # 逐条推进的显示值（同一区可能迁多次）
    for m in mig:
        if m["up"] and m["down"]:
            up_to, down_to = _move(shown[m["up"]], STEP), _move(shown[m["down"]], -STEP)
            print("  第 %3d 天  %s %s %d → %d  ← 付款 %s %s %d → %d（net=+%d / %+d）"
                  % (m["day"], m["up"], names.get(m["up"], ""), shown[m["up"]], up_to,
                     m["down"], names.get(m["down"], ""), shown[m["down"]], down_to,
                     m["up_net"], m["down_net"]))
            shown[m["up"]], shown[m["down"]] = up_to, down_to
        elif m["up"]:
            print("  第 %3d 天  %s %s 推迟不迁（no_payer · net=%+d）"
                  % (m["day"], m["up"], names.get(m["up"], ""), m["up_net"]))
        else:
            down_to = _move(shown[m["down"]], -STEP)
            print("  第 %3d 天  %s %s %d → %d  纯降（%s）"
                  % (m["day"], m["down"], names.get(m["down"], ""), shown[m["down"]],
                     down_to, m["why"]))
            shown[m["down"]] = down_to

    # 写回：保留原键，只改"阶梯管着的区"（这次回放里**真的动过**的区）的数值，再附 _meta。
    # 没迁移过的区盘上现值原样保留（手调有效），并把它的起点刷新成盘上现值——
    # 阶梯没碰过它，盘上是多少，它的"迁移前"就是多少。
    out = dict(doc)
    owned = [rid for rid in cur if rid in moved]
    new_base = dict(doc["baseline"])
    changed = []
    for rid in owned:
        if levels[rid] != cur[rid]:
            new_base[rid] = levels[rid]
            changed.append(rid)
    out["baseline"] = new_base
    meta = dict(doc["_meta"]) if isinstance(doc.get("_meta"), dict) else {}
    meta["last_ladder_day"] = day
    meta["seed"] = {rid: (origin[rid] if rid in moved else cur[rid]) for rid in cur}
    out["_meta"] = meta

    if dry:
        print("预演：没有写盘" + ("；正式跑会改 " + " ".join(changed) if changed else "，正式跑也不改数值"))
        return 0
    write_atomic(base, out)
    write_lines_atomic(trace, [json.dumps(m, ensure_ascii=False) for m in mig])
    print("已写 " + _rel(base) + "（改 %d 块区%s · _meta.last_ladder_day=%d）"
          % (len(changed), "：" + " ".join(changed) if changed else "", day))
    print("已写 " + _rel(trace) + "（%d 行）" % len(mig))
    if changed:
        print("⚠ 基线变了：重跑 python modules/m-w3-settle/settle.py（或等下一轮 tools/advance.py），state.json 才会跟上")
    return 0


if __name__ == "__main__":
    sys.exit(main())
