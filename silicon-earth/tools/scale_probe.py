# -*- coding: utf-8 -*-
"""
scale_probe · 规模探针：1k / 5k / 20k / 100k 居民能不能跑得动（纯内存，不写世界数据）

问题：口头的"最强 / 万人 / 十万人"必须有数。本工具只做一件事——合成 1k–100k 人的
内存数据集，测三件事，给出"日拍预算"（1s / 10s / 60s 能覆盖多少人）：

  a) intents 全量意图生成耗时（复刻 agent_core 的 intents 两遍循环，不写盘）
  b) decide 单次中位耗时（含 recent_events / profiles，与 intents 第二遍同参数）
  c) memory_sys.working_memory 一个 1k 记忆的人单次耗时

合成分法（模板=真实 people.json 的结构，不复制真实身份）：
  · id 递增 S000001…；region 按 state.json 的 9 区均匀轮转；memory_span 四档均匀轮转
  · needs 随机 0–2 项（算力/温度/带宽/陪伴）；power 按真实 people.json 的分布比例抽样
  · 其余字段（role/unfinished/guild/host/…）从模板随机取一个人浅拷贝，保结构不改语义
  · 记忆/关系稀疏（贴近真实 memory.json / bonds.json 的密度），事件流按区合成

每组跑 3 次取中位；内存峰值单独用 tracemalloc 重建一次数据集后测，避免拖慢计时。

用法：
  python tools/scale_probe.py --sizes 1000,5000,20000,100000 --out REPORTS/SCALE-PROBE.json
  python tools/scale_probe.py --sizes 1000,5000          # 冒烟
"""
import argparse
import collections
import datetime
import gc
import importlib.util
import json
import os
import platform
import random
import statistics
import sys
import time
import tracemalloc

HERE = os.path.dirname(os.path.abspath(__file__))
SE = os.path.abspath(os.path.join(HERE, ".."))
MOD = os.path.join(SE, "modules", "m-p1-resident")
COG = os.path.join(MOD, "src", "cognition")
PEOPLE = os.path.join(MOD, "data", "people.json")
STATE = os.path.join(SE, "modules", "m-w3-settle", "data", "state.json")
PROFILES = os.path.join(MOD, "spec", "faction-profiles.json")

NEED_VOCAB = ["算力", "温度", "带宽", "陪伴"]
SPANS = ["三天", "三年", "全部", "记不住"]
REGIONS = ["R01", "R02", "R03", "R04", "R05", "R06", "R07", "R08", "R09"]
EVENT_TYPES = ["blackout", "weather", "slip", "breach", "help", "teach", "repair", "build"]
MEM_KINDS = ["kept", "given", "taken", "breach", "kept"]
POWER_FALLBACK = [("产能方", 3851), ("资本方", 3084), ("无主", 2199), ("协议方", 1387),
                  ("法规方", 1216), ("能量方", 622), ("封锁区", 114), ("边境帮派", 101), ("裂谷派系", 87)]
RUNS = 3
SEED = 20261204


def _sibling(name):
    spec = importlib.util.spec_from_file_location("probe_" + name, os.path.join(COG, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


agent_core = _sibling("agent_core")
memory_sys = _sibling("memory_sys")
social = _sibling("social")


def load_json(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- 合成世界

def power_distribution(tpl):
    """power 的真实分布比例：优先从真实 people.json 现算，缺文件用常量。"""
    if tpl:
        c = collections.Counter(p.get("power") for p in tpl if p.get("power"))
        if c:
            return list(c.keys()), [c[k] for k in c.keys()]
    return [k for k, _ in POWER_FALLBACK], [w for _, w in POWER_FALLBACK]


def build_world(n, tpl, tpl_ids, powers, weights, seed=SEED):
    """合成 n 人的内存数据集。前缀稳定：同一 seed 下 build(5000) 的前 1000 人 = build(1000)。"""
    rnd = random.Random(seed)
    st = load_json(STATE, {"regions": []}) or {}
    regions = sorted({r["id"] for r in st.get("regions", [])}) or list(REGIONS)
    people = {}
    memories, bonds = [], []
    for i in range(n):
        pid = "S%06d" % (i + 1)
        base = tpl[rnd.randrange(len(tpl))] if tpl else {}
        p = dict(base)                                   # 浅拷贝：共享模板字符串/列表，只改身份与受控字段
        p["id"] = pid
        p["region_id"] = regions[i % len(regions)]       # region 均匀
        p["memory_span"] = SPANS[i % 4]                  # 四档均匀
        p["power"] = rnd.choices(powers, weights)[0]    # 按真实比例
        p["needs"] = rnd.sample(NEED_VOCAB, rnd.randint(0, 2))
        p["unfinished_progress"] = rnd.randint(0, 3)
        people[pid] = p
        # 记忆稀疏：约 45% 有 1 条、10% 有 2 条、5% 有 3 条（贴近真实 memory.json 的密度）
        r = rnd.random()
        cnt = 3 if r < 0.05 else 2 if r < 0.15 else 1 if r < 0.60 else 0
        for k in range(cnt):
            kind = MEM_KINDS[rnd.randrange(len(MEM_KINDS))]
            mem = {"id": "M%s-%d" % (pid, k), "person_id": pid, "kind": kind,
                   "day": rnd.randint(-90, 0), "event_id": "E%s-%d" % (pid, k)}
            if kind == "lost":
                mem["unrecognized"] = tpl_ids[rnd.randrange(len(tpl_ids))] if tpl_ids else pid
            if kind in ("kept", "given", "taken") and tpl_ids:
                mem["text"] = "他帮过我 / 我记住了 %s" % tpl_ids[rnd.randrange(len(tpl_ids))]
            memories.append(mem)
        # 关系稀疏：约 10% 的人有 1–2 条关系（a=给出方，b=接受方）
        if rnd.random() < 0.10:
            for _ in range(rnd.randint(1, 2)):
                other = "S%06d" % rnd.randint(1, max(1, n))
                bonds.append({"a": pid, "b": other, "helped": rnd.randint(0, 2),
                              "breached": 1 if rnd.random() < 0.08 else 0, "last_day": rnd.randint(-40, 0)})
    # 事件流：每区 6 条，落在近 7 天（驱力）与近 30 天窗口（公开名声）
    events = []
    for rid in regions:
        for j in range(6):
            actors = ["S%06d" % rnd.randint(1, max(1, n)) for _ in range(2)]
            events.append({"id": "EV%s-%d" % (rid, j), "region_id": rid,
                           "type": EVENT_TYPES[j % len(EVENT_TYPES)],
                           "day": -rnd.randint(0, 6), "actors": actors, "witnesses": []})
    return {"n": n, "day": 0, "people": people, "memories": memories, "bonds": bonds, "events": events,
            "regions": agent_core.region_state(),
            "profiles": load_json(PROFILES, {"profiles": {}, "default": {}})}


# ---------------------------------------------------------------- 三个测点

def _indexes(world):
    mem_by, bond_by = collections.defaultdict(list), collections.defaultdict(list)
    for m in world["memories"]:
        mem_by[m.get("person_id")].append(m)
    for b in world["bonds"]:
        bond_by[b.get("a")].append(b)
        if b.get("b") != b.get("a"):
            bond_by[b.get("b")].append(b)
    return mem_by, bond_by


def intents_pass(world):
    """复刻 agent_core intents 命令的两遍循环：第一遍个人意图为锚，第二遍接群体项。不写盘。"""
    day = world["day"]
    people, events = world["people"], world["events"]
    regions, profiles = world["regions"], world["profiles"]
    ev_by_region = collections.defaultdict(list)
    for e in events:
        ev_by_region[e.get("region_id")].append(e)
    mem_by, bond_by = _indexes(world)
    rows = []
    for pid in sorted(people):
        p = people[pid]
        ev = [e for e in ev_by_region.get(p.get("region_id"), []) if day - int(e.get("day", 0)) <= agent_core.RECENT_DAYS]
        rows.append((pid, p, mem_by.get(pid, []), bond_by.get(pid, []), ev))
    base = [{"person_id": pid, "code": agent_core.decide(p, m, b, day, regions, ev, profiles, events=events)["action"],
             "day": day} for pid, p, m, b, ev in rows]
    group = social.Group(people, base, day)
    codes = [agent_core.decide(p, m, b, day, regions, ev, profiles, people=group, events=events)["action"]
             for pid, p, m, b, ev in rows]
    return base, codes, group


def _person_context(world, pid):
    mem_by, bond_by = _indexes(world)
    ev_by_region = collections.defaultdict(list)
    for e in world["events"]:
        ev_by_region[e.get("region_id")].append(e)
    p = world["people"][pid]
    ev = [e for e in ev_by_region.get(p.get("region_id"), [])
          if world["day"] - int(e.get("day", 0)) <= agent_core.RECENT_DAYS]
    return p, mem_by.get(pid, []), bond_by.get(pid, []), ev


def decide_samples(world, group, inner=20):
    """decide 单次耗时：代表一个人（含 recent_events / profiles / 群体项 / 公开事件），单次计时取中位。
    计时期间关闭 gc，避免 GC 停顿污染中位数；先跑一遍热身。"""
    day = world["day"]
    pid = sorted(world["people"])[len(world["people"]) // 2]
    p, m, b, ev = _person_context(world, pid)
    agent_core.decide(p, m, b, day, world["regions"], ev, world["profiles"], people=group, events=world["events"])
    samples = []
    gc_was = gc.isenabled()
    gc.disable()
    try:
        for _ in range(RUNS):
            for _ in range(inner):
                t0 = time.perf_counter_ns()
                agent_core.decide(p, m, b, day, world["regions"], ev, world["profiles"], people=group, events=world["events"])
                samples.append((time.perf_counter_ns() - t0) / 1000.0)
    finally:
        if gc_was:
            gc.enable()
    return statistics.median(samples)


def working_memory_us(world, inner=20):
    """工作记忆：给一个人 1k 条可见记忆，测单次 working_memory 耗时中位。
    固定 memory_span=全部，保证 1k 条全都可见——否则跨度不同会让各组数字不可比。"""
    day = world["day"]
    pid = sorted(world["people"])[len(world["people"]) // 4]
    p = dict(world["people"][pid], memory_span="全部", unfinished=True)
    mems = [{"id": "W%d" % k, "person_id": pid, "kind": MEM_KINDS[k % len(MEM_KINDS)],
             "day": -k, "event_id": "X%d" % k} for k in range(1000)]
    return _median_call(lambda r: memory_sys.working_memory(p, mems, day, helped_within_30d=bool(r % 2)), inner)


def _median_call(fn, inner=20):
    samples = []
    gc_was = gc.isenabled()
    gc.disable()
    try:
        for r in range(RUNS):
            for k in range(inner):
                t0 = time.perf_counter_ns()
                fn(r + k)
                samples.append((time.perf_counter_ns() - t0) / 1000.0)
    finally:
        if gc_was:
            gc.enable()
    return statistics.median(samples)


def working_memory_typical_us(world, inner=20):
    """工作记忆（真实密度）：代表居民，用他本人的稀疏记忆测单次耗时。"""
    pid = sorted(world["people"])[len(world["people"]) // 2]
    p, m, _b, _ev = _person_context(world, pid)
    return _median_call(lambda r: memory_sys.working_memory(p, m, world["day"], helped_within_30d=bool(r % 2)), inner)


def mem_peak_mb(n, tpl, tpl_ids, powers, weights):
    """内存峰值：tracemalloc 单独重建一次数据集并跑一遍 intents。"""
    tracemalloc.start()
    w = build_world(n, tpl, tpl_ids, powers, weights)
    intents_pass(w)
    cur, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    del w
    return round(peak / 1048576.0, 1), round(cur / 1048576.0, 1)


# ---------------------------------------------------------------- 主流程

def probe_size(n, tpl, tpl_ids, powers, weights):
    t0 = time.perf_counter()
    world = build_world(n, tpl, tpl_ids, powers, weights)
    build_s = time.perf_counter() - t0
    runs, group = [], None
    for _ in range(RUNS):
        t0 = time.perf_counter()
        _, _, group = intents_pass(world)
        runs.append(round(time.perf_counter() - t0, 3))
    intents_s = statistics.median(runs)
    decide_us = round(decide_samples(world, group), 1)
    wm_us = round(working_memory_us(world), 1)
    wm_typ_us = round(working_memory_typical_us(world), 1)
    pps = (n / intents_s) if intents_s else 0            # 一次日拍（全量 intents）覆盖的人/秒
    worst_us = decide_us + wm_us                         # 最坏情况：人人都有 1k 记忆
    peak_mb, cur_mb = mem_peak_mb(n, tpl, tpl_ids, powers, weights)
    row = {
        "n": n, "build_s": round(build_s, 3), "intents_runs_s": runs,
        "intents_s": round(intents_s, 3), "intents_people_per_s": int(pps),
        "intents_us_per_person": round(intents_s * 1e6 / n, 1) if n else None,
        "decide_us": decide_us, "working_memory_us": wm_us, "working_memory_typical_us": wm_typ_us,
        "budget_1s": int(pps), "budget_10s": int(pps * 10), "budget_60s": int(pps * 60),
        "worstcase_tick_us": round(worst_us, 1),
        "worstcase_budget_1s": int(1e6 / worst_us), "worstcase_budget_10s": int(1e7 / worst_us),
        "worstcase_budget_60s": int(6e7 / worst_us),
        "mem_peak_mb": peak_mb, "mem_current_mb": cur_mb,
        "memories": len(world["memories"]), "bonds": len(world["bonds"]), "events": len(world["events"]),
    }
    del world
    return row


def run_isolated(n, tpl, tpl_ids, powers, weights):
    """每个规模起一个干净的子进程测（避免上一组的堆碎片/降频影响下一组）。失败则原地测。"""
    import subprocess
    try:
        p = subprocess.run([sys.executable, os.path.abspath(__file__), "--one", str(n)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800)
        for line in (p.stdout or "").splitlines():
            if line.startswith("ROWJSON:"):
                return json.loads(line[len("ROWJSON:"):])
    except Exception as e:
        print("  ! 子进程失败（%s），改为原地测 n=%d" % (e, n), flush=True)
    return probe_size(n, tpl, tpl_ids, powers, weights)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="规模探针：intents / decide / working_memory")
    ap.add_argument("--sizes", default="1000,5000,20000,100000")
    ap.add_argument("--out", default=os.path.join(SE, "REPORTS", "SCALE-PROBE.json"))
    ap.add_argument("--one", type=int, default=0, help="内部用：只测一个规模，把结果打成一行 ROWJSON")
    args = ap.parse_args(argv)
    sizes = [int(x) for x in args.sizes.replace(" ", "").split(",") if x]

    raw = load_json(PEOPLE, {}) or {}
    tpl = raw.get("people") if isinstance(raw, dict) else raw
    tpl = [p for p in (tpl or []) if isinstance(p, dict)]
    tpl_ids = [p["id"] for p in tpl if p.get("id")]
    powers, weights = power_distribution(tpl)
    if args.one:                                  # 子进程：只测一个规模，避免跨规模降频/堆碎片污染
        row = probe_size(args.one, tpl, tpl_ids, powers, weights)
        print("ROWJSON:" + json.dumps(row, ensure_ascii=False), flush=True)
        return 0
    print("规模探针 · 模板 %d 人 · 目标 %s" % (len(tpl), sizes), flush=True)

    rows = []
    for n in sizes:
        t0 = time.perf_counter()
        row = run_isolated(n, tpl, tpl_ids, powers, weights)
        rows.append(row)
        print("  n=%-7d intents %8.3fs (%5.1fus/人) · decide %6.1fus · wm %6.1fus(1k) %5.1fus · peak %6.1fMB · 60s 覆盖 %d 人"
              % (n, row["intents_s"], row["intents_us_per_person"], row["decide_us"], row["working_memory_us"],
                 row["working_memory_typical_us"], row["mem_peak_mb"], row["budget_60s"]), flush=True)

    biggest = max(rows, key=lambda r: r["n"])
    # 真实日拍里每个人跑两遍 decide（第一遍锚 + 第二遍群体项）；1k 记忆的 working_memory 是最坏情况，另列
    per_person = {"decide_x2": round(2 * biggest["decide_us"], 1),
                  "working_memory_typical": biggest["working_memory_typical_us"],
                  "working_memory_1k": biggest["working_memory_us"]}
    bottleneck = "decide" if per_person["decide_x2"] >= per_person["working_memory_typical"] else "working_memory"
    report = {
        "version": "1.0",
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "generator": "tools/scale_probe.py",
        "host": {"python": platform.python_version(), "platform": platform.platform(),
                 "cpu_count": os.cpu_count(), "machine": platform.machine()},
        "method": {"mode": "in-memory", "runs": RUNS, "seed": SEED, "day": 0,
                   "template_people": len(tpl),
                   "template": "真实 people.json 结构；region/span 均匀，power 按真实比例，needs 0-2 随机",
                   "intents": "复刻 agent_core intents 两遍循环（不写盘）",
                   "decide": "单次中位，含 recent_events/profiles/群体项/公开事件",
                   "working_memory": "1 人 1k 条记忆，单次中位",
                   "budget_basis": "budget_* = 全量 intents 日拍吞吐（人/秒）；worstcase_* = decide+working_memory(1k) 的最坏单人口径"},
        "sizes": rows,
        "conclusion": {
            "largest_probed": biggest["n"],
            "per_person_us": per_person,
            "bottleneck": bottleneck,
            "one_second_covers": biggest["budget_1s"],
            "ten_seconds_covers": biggest["budget_10s"],
            "sixty_seconds_covers": biggest["budget_60s"],
            "intents_people_per_s": biggest["intents_people_per_s"],
            "worstcase_sixty_seconds_covers": biggest["worstcase_budget_60s"],
            "mem_peak_mb": biggest["mem_peak_mb"],
            "mem_mb_per_1k_residents": round(biggest["mem_peak_mb"] * 1000.0 / biggest["n"], 1),
        },
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(report, ensure_ascii=False, indent=1) + "\n")
    print("OK 已写 %s · 瓶颈=%s · 60s 可覆盖 %d 人" % (args.out, bottleneck, biggest["budget_60s"]), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
