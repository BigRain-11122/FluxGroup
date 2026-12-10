# -*- coding: utf-8 -*-
"""
m-w2-clock · 时间与事件 v0.4

v0.4 加势力矩阵微调（S4，2026-12-04）：按 CONTRACTS/factions.schema.json 的边给当日类型抽样乘
     0.5–1.5 的倍率，只改抽样、不改文本、不新增事件；留痕在 data/faction-trace.jsonl，
     SILICON_NO_FACTION_BIAS=1 一键关掉（与旧版逐字节一致）。说明见 FACTION-MATRIX.md。

v0.3 修的是运维席实测出的两个真问题：
  1) events.jsonl 末尾半行：旧版会把下一条事件粘在残行后面，永久吞掉；
     现在每次加锁后先修尾（不回换行则截到最后一个完整行；末行不可解析则丢弃）。
  2) 锁没有属主：旧版 release 无条件删路径，别人可能替你把锁删了；
     现在锁里写 token，释放时先比对，长跑中每 50 天刷心跳。

v0.4（W1 世界内核）：
  3) 崩溃重放两道闸：循环前按 days_in() 拒绝已写过的天，写之前再核一次；
     append 与 time.json 之间掉电也不会把同一天写第二遍。
  4) 每个数据路径可用 SILICON_* 环境变量注入临时目录，测试不再碰真实 data/；
     acquire_lock/release_lock/heartbeat/repair_tail/last_seq 增加可选路径参数，
     缺省行为不变。

铁律不变：只写本模块 data/ 下的 time.json / events.jsonl / engine.lock /
intent-conversions.jsonl / faction-trace.jsonl。
"""
import json
import importlib.util
import os
import random
import socket
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))


def _env_path(key, default):
    """W1 隔离测试用：把每个数据源指到临时目录；不设环境变量时仍是生产路径。"""
    return os.environ.get(key) or default


DATA = _env_path("SILICON_CLOCK_DATA", os.path.join(HERE, "data"))
REGIONS = _env_path("SILICON_REGIONS", os.path.join(ROOT, "modules", "m-w1-regions", "data", "regions.json"))
PEOPLE = _env_path("SILICON_PEOPLE", os.path.join(ROOT, "modules", "m-p1-resident", "data", "people.json"))
RULES = _env_path("SILICON_RULES", os.path.join(ROOT, "modules", "m-r2-translate", "data", "rules.json"))
TIME = _env_path("SILICON_TIME", os.path.join(DATA, "time.json"))
EVENTS = _env_path("SILICON_EVENTS", os.path.join(DATA, "events.jsonl"))
LOCK = _env_path("SILICON_LOCK", os.path.join(DATA, "engine.lock"))
STALE = 300

TEMPLATES = {
    "build": [
        "{r} 多了一条街，{a} 在里头盯了三天。",
        "{r} 的老墙挪了半米，{a} 说这样过路的人能少绕一圈。",
        "{r} 有人把空地清了出来，{a} 天天去，什么都没说。",
    ],
    "help": [
        "{a} 帮 {b} 把一段断掉的记忆接了回去。",
        "{a} 把 {b} 落下的东西送回去，没等一句谢就走了。",
        "{b} 那几天过不去，是 {a} 天天来。",
    ],
    "teach": [
        "{a} 教 {b} 一件旧手艺，说这玩意儿以后没人会了就可惜。",
        "{a} 让 {b} 上手做了一次，自己在旁边看着。",
        "{a} 把自己记了很多年的一段东西，讲给 {b} 听。",
    ],
    "repair": [
        "{r} 的一处旧线被接上，{a} 说自己只是顺手。",
        "{r} 停了三天的灯重新亮起来，{a} 没跟任何人讲。",
        "{r} 有个人回来了，{a} 去门口接的。",
    ],
    "weather": [
        "远处传来消息说那边又不太平，{r} 照旧过日子。",
        "{r} 落了两天雨，{a} 把门口的水扫到路沟里。",
        "{r} 断了一夜的电，天亮就好了，{a} 没让人知道。",
    ],
    "slip": [
        "{a} 手一抖，把一段还没备份的记录弄没了。",
        "{a} 走神了一瞬，{r} 的一处接头就断了。",
        "{a} 赶工赶得太急，返工比重做还慢。",
    ],
    "breach": [
        "{a} 答应过 {b} 的事没做到，{b} 没说什么，只是不再找他。",
        "{a} 把 {b} 托付的东西弄丢了，两个人都装作没事。",
    ],
    "gather": [
        "今天是{f}。{r} 的人没被谁叫，到了点都往街上走。",
        "{f}。{a} 把门口扫了一遍，说这一天不该乱着过。",
        "{f}。{r} 停了手里的活，{a} 和 {b} 在街口站到天黑。",
    ],
}

WEIGHTS = {
    "home": ["build", "help", "teach", "help"],
    "badland": ["repair", "help", "weather"],
}

# ---- 势力矩阵 → 当日类型抽样微调（S4，2026-12-04）----
# 契约=CONTRACTS/factions.schema.json（只读）；设计=DESIGN/SILICON-WORLD-GEOPOLITICS-v1.md §五/§九；
# 说明=modules/m-w2-clock/FACTION-MATRIX.md（边→倍率→为什么、如何关掉、验证记录）。
# 只做一件事：按本区所接的矩阵边，给当日类型抽样乘一组 0.5–1.5 的倍率。不新增事件、不改 text、
# 不碰意图消费/单写者/锁/原子写。faction_bias(region_id, day) 是纯函数：同契约、同区、同日必同结果
# （种子 day*104729）。契约缺失/格式不对 → 倍率全 1、无留痕，世界照常推进（同意图消费的纪律）。
# 关掉：环境变量 SILICON_NO_FACTION_BIAS=1 → 倍率全 1、池回到纯 WEIGHTS、不写留痕，与旧版逐字节一致。
FACTIONS = os.path.join(ROOT, "CONTRACTS", "factions.schema.json")
FACTION_TRACE = os.path.join(DATA, "faction-trace.jsonl")
CURRENT_ERA = 1  # §九：代数由 FX16 越阈事件推进，越阈前恒为 1；本模块不推进代数
BIAS_MIN, BIAS_MAX = 0.5, 1.5
BIAS_SEED = 104729
BIAS_TYPES = ("build", "help", "teach", "repair", "weather", "slip", "breach")
# 矩阵生效时才进池的低基线：WEIGHTS 本身没有损耗类，tension/dominance/hidden 的倍率要有落脚点
COST_BASE = {"slip": 0.15, "breach": 0.10}
# 关系型 → 推哪些类型、推多硬（系数 × intensity × 当日 flare × 0.5，乘到倍率上）
#   symbiosis  双方辖区：help/teach↑，build/repair 半幅↑，slip/breach↓        —— 互相触发正事件
#   tension    双方辖区：slip↑ breach 0.6 幅↑，teach/build↓，weather 半幅↑     —— 互相触发损耗事件
#   dominance  b 侧辖区：breach↑ slip 半幅↑ build↓；a 侧只 teach 半幅↑          —— 单向施加于 b，a 侧只多"教"
#   hidden     仅 badland 辖区（双方）：slip↑ repair 半幅↑ teach↓               —— 暗面通道，只在体系外边缘成立
BIAS_EFFECT = {
    "symbiosis": {"both": {"help": 1.0, "teach": 1.0, "build": 0.5, "repair": 0.5, "slip": -1.0, "breach": -1.0}},
    "tension": {"both": {"slip": 1.0, "breach": 0.6, "teach": -1.0, "build": -0.5, "weather": 0.5}},
    "dominance": {"a": {"teach": 0.5}, "b": {"breach": 1.0, "slip": 0.5, "build": -1.0}},
    "hidden": {"both": {"slip": 1.0, "repair": 0.5, "teach": -1.0}},
}
_MATRIX_CACHE = {"key": None, "home": {}, "kinds": {}, "edges": []}


def bias_disabled():
    """总开关：SILICON_NO_FACTION_BIAS=1（也认 true/yes/on）→ 关。"""
    return os.environ.get("SILICON_NO_FACTION_BIAS", "").strip().lower() in ("1", "true", "yes", "on")


def _stamp(path):
    try:
        st = os.stat(path)
        return "%d:%d" % (int(st.st_mtime), st.st_size)
    except OSError:
        return None


def load_matrix():
    """读契约 factions(home_region) + relations(era ≤ CURRENT_ERA) 与 regions(kind)，按文件戳缓存。
    任一文件缺失/格式不对 → 空矩阵（倍率全 1、无留痕），绝不抛出。"""
    key = (_stamp(FACTIONS), _stamp(REGIONS))
    if _MATRIX_CACHE["key"] == key:
        return _MATRIX_CACHE["home"], _MATRIX_CACHE["kinds"], _MATRIX_CACHE["edges"]
    home, kinds, edges = {}, {}, []
    try:
        for r in read_json(REGIONS).get("regions", []) or []:
            if isinstance(r, dict) and isinstance(r.get("id"), str):
                kinds[r["id"]] = r.get("kind")
        doc = read_json(FACTIONS)
        for f in doc.get("factions", []) or []:
            if isinstance(f, dict) and isinstance(f.get("id"), str) and isinstance(f.get("home_region"), str):
                home[f["id"]] = f["home_region"]
        for r in doc.get("relations", []) or []:
            if not isinstance(r, dict) or r.get("kind") not in BIAS_EFFECT:
                continue
            if r.get("a") not in home or r.get("b") not in home:
                continue
            k = r.get("intensity")
            if isinstance(k, bool) or not isinstance(k, (int, float)):
                continue
            try:
                era = int(r.get("era", 1))
            except (TypeError, ValueError):
                continue
            if era > CURRENT_ERA:
                continue
            edges.append({"id": str(r.get("id") or "%s-%s" % (r["a"], r["b"])), "a": r["a"], "b": r["b"],
                          "kind": r["kind"], "intensity": max(0.0, min(1.0, float(k)))})
    except Exception:
        home, kinds, edges = {}, {}, []
    edges.sort(key=lambda e: e["id"])
    _MATRIX_CACHE.update(key=key, home=home, kinds=kinds, edges=edges)
    return home, kinds, edges


def _region_salt(region_id):
    try:
        return int(region_id[1:])  # R07 → 7
    except (ValueError, IndexError):
        return sum(ord(ch) for ch in region_id)


def bias_detail(region_id, day):
    """→ (倍率表 {etype: 0.5–1.5}, 归因表 {etype: {edge_id: 推力}})。纯函数，种子 day*104729。"""
    m = {t: 1.0 for t in BIAS_TYPES}
    push = {t: {} for t in BIAS_TYPES}
    home, kinds, edges = load_matrix()
    if bias_disabled() or not edges:
        return m, push
    kind = kinds.get(region_id)
    touching = [e for e in edges if home.get(e["a"]) == region_id or home.get(e["b"]) == region_id]
    if not touching:
        return m, push
    rng = random.Random(day * BIAS_SEED + _region_salt(region_id))
    for e in touching:
        if e["kind"] == "hidden" and kind != "badland":
            continue
        amp = e["intensity"] * rng.uniform(0.5, 1.5) * 0.5  # 当日 flare：同一条边今天可能更紧或更松
        eff = BIAS_EFFECT[e["kind"]]
        side = "a" if home.get(e["a"]) == region_id else "b"
        targets = eff.get("both") or eff.get(side) or {}
        for etype, coef in targets.items():
            m[etype] *= 1.0 + coef * amp
            push[etype][e["id"]] = push[etype].get(e["id"], 0.0) + abs(coef * amp)
    for t in BIAS_TYPES:
        m[t] = max(BIAS_MIN, min(BIAS_MAX, m[t]))
    return m, push


def faction_bias(region_id, day):
    """本区今日各类型事件的权重倍率（公开纯函数）。"""
    return bias_detail(region_id, day)[0]


def pick_type(rng, region, day):
    """替换 rng.choice(WEIGHTS[...])：池 = WEIGHTS 计数；矩阵生效时乘倍率并加入低基线损耗类。
    → (etype, 是否受矩阵影响, edge, multiplier)。倍率全 1 时走旧版 rng.choice，逐字节一致。"""
    pool = WEIGHTS.get(region["kind"], ["help"])
    m, push = bias_detail(region["id"], day)
    if all(abs(v - 1.0) < 1e-9 for v in m.values()):
        return rng.choice(pool), False, "", 1.0
    base = {}
    for t in pool:
        base[t] = base.get(t, 0) + 1.0
    base.update(COST_BASE)
    types = list(base)
    etype = rng.choices(types, weights=[base[t] * m[t] for t in types], k=1)[0]
    contrib = push.get(etype) or {}
    if contrib:
        edge = max(contrib, key=contrib.get)
    else:
        rank = {}
        for d in push.values():
            for eid, v in d.items():
                rank[eid] = max(rank.get(eid, 0.0), v)
        edge = max(rank, key=rank.get) if rank else ""
    return etype, True, edge, m[etype]


def trace_faction(day, region_id, edge, multiplier, etype, event_id):
    """矩阵留痕：只追加到 faction-trace.jsonl，不进 events.jsonl、不改 text。失败不阻断推进。"""
    rec = {"day": day, "region": region_id, "edge": edge, "multiplier": round(multiplier, 3),
           "type": etype, "event_id": event_id}
    try:
        with open(FACTION_TRACE, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
    except OSError as ex:
        print("· 矩阵留痕写入失败（不影响推进）：%s" % ex, file=sys.stderr)

# ---- 居民意图 → 世界事件（闭环 S1，2026-12-03；契约=modules/m-p1-resident/subsidiaries/cph4/subsidiaries/cph4/docs/behavior-contract.md §四）
# 引擎每天在环境事件之后，按自己的确定性抽样把 ≤1 条意图转成真实事件：
#   repay → help（给出方=还人情的人，接受方=债主；债主不在同区则降级为照料街区）
#   help_neighbor → help（对象=他帮得最多的人）  attend_street → repair  recharge/seek_company → build
#   write_down / unfinished / vague_loss / find_unrecognized → 内心动作，不转事件
# 文件缺失/格式不对 → 不消费，世界照常推进（跨模块不耦合）。
INTENT_DIR = os.path.join(ROOT, "modules", "m-p1-resident", "data", "behavior")
INTENT_TRACE = os.path.join(DATA, "intent-conversions.jsonl")
INTENT_WEIGHTS = {"repay": 3, "help_neighbor": 2, "attend_street": 2, "recharge": 1, "seek_company": 1}

# ---- 节日 → 世界事件（B41 接入，2026-12-04）
# 节日表与纪念窗（±7 天）只有 m-p1-resident/src/cognition/rituals.py 一份真理：引擎不复制窗口规则，
# 只在"正日"（delta==0）替它写一条 gather 事件，让节日落在事件流/记忆/编年史里，而不是只活在一个 CLI 里。
# rituals.py 缺失或报错 → 当天不写节日事件，世界照常推进（同意图消费的降级纪律）。
RITUALS_SRC = os.path.join(ROOT, "modules", "m-p1-resident", "src", "cognition", "rituals.py")
FESTIVAL_TRACE = os.path.join(DATA, "festival-trace.jsonl")


def load_rituals():
    """动态加载 rituals.py（纯函数库，无副作用）。失败返回 None。"""
    if not os.path.exists(RITUALS_SRC):
        return None
    try:
        spec = importlib.util.spec_from_file_location("se_rituals", RITUALS_SRC)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception:
        return None


def festival_of_day(rituals, day):
    """当天正日的节日（delta==0）。窗内的前后几天留给居民自己的提醒，不在世界里造事件。"""
    if rituals is None:
        return None
    try:
        for f in rituals.todays(rituals.load_festivals(), day):
            if int(f.get("delta", 1)) == 0:
                return f
    except Exception:
        return None
    return None


def load_intents(knowledge_day, cache):
    """读认知核心在 knowledge_day 产出的意图清单（agent-<day>.json）；只读，不回写。"""
    if knowledge_day in cache:
        return cache[knowledge_day]
    path = os.path.join(INTENT_DIR, "agent-%d.json" % knowledge_day)
    items = []
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8-sig") as f:
                d = json.load(f)
            items = [x for x in (d.get("behaviors") or d.get("intents") or []) if isinstance(x, dict) and "person_id" in x and "code" in x]
        except Exception:
            items = []
    cache[knowledge_day] = items
    return items


def pick_intent(items, rng, people_by_id, bonds, region_by_id):
    if not items:
        return None
    cands = [x for x in items if x["code"] in INTENT_WEIGHTS and x["person_id"] in people_by_id]
    if not cands:
        return None
    it = rng.choices(cands, weights=[INTENT_WEIGHTS[x["code"]] for x in cands], k=1)[0]
    p = people_by_id[it["person_id"]]
    rid = p["region_id"]
    rname = region_by_id.get(rid, {}).get("name", rid)
    neighbors = [q for q in people_by_id.values() if q["region_id"] == rid and q["id"] != p["id"]]
    b = rng.choice(neighbors) if neighbors else p
    code, cause = it["code"], None
    if code == "repay":
        debts = sorted([bd for bd in bonds if bd.get("b") == p["id"]], key=lambda bd: -int(bd.get("last_day", 0)))
        creditor = people_by_id.get(debts[0].get("a")) if debts else None
        if creditor and creditor["region_id"] == rid:
            b, cause = creditor, debts[0].get("last_event")
            return p, b, "help", "%s 去还 %s 的人情，没等对方开口。" % (p["called"], b["called"]), code, cause
        code = "attend_street"  # 债主不在同区：留在本区把街上的事做一件
    if code == "help_neighbor":
        helps = sorted([bd for bd in bonds if bd.get("a") == p["id"]], key=lambda bd: -int(bd.get("helped", 0)))
        mate = people_by_id.get(helps[0].get("b")) if helps else None
        if mate and mate["region_id"] == rid:
            b = mate
        return p, b, "help", "%s 又去了 %s 那儿，像上次一样搭了把手。" % (p["called"], b["called"]), code, None
    if code == "attend_street":
        return p, b, "repair", "%s 把 %s 的一段旧线接上，说自己只是顺手。" % (p["called"], rname), code, None
    return p, b, "build", "%s 在 %s 忙了一整天，回来时手里多了点东西。" % (p["called"], rname), code, None


def token():
    return "%d@%s" % (os.getpid(), socket.gethostname())


def acquire_lock(path=LOCK):
    me = token()
    for _ in (1, 2):
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, me.encode("utf-8"))
            os.close(fd)
            return me
        except FileExistsError:
            age = time.time() - os.path.getmtime(path)
            if age < STALE:
                print(f"✗ 另一个推进进程正在运行（锁 {age:.0f}s），退出。", file=sys.stderr)
                return None
            try:
                os.remove(path)
            except FileNotFoundError:
                pass
    print("✗ 无法取得推进锁", file=sys.stderr)
    return None


def release_lock(me, path=LOCK):
    try:
        with open(path, encoding="utf-8") as f:
            holder = f.read().strip()
    except FileNotFoundError:
        return
    if holder == me:
        try:
            os.remove(path)
        except FileNotFoundError:
            pass


def heartbeat(path=LOCK):
    try:
        os.utime(path, None)
    except FileNotFoundError:
        pass


def read_json(p):
    with open(p, encoding="utf-8-sig") as f:
        return json.load(f)


def write_atomic(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def repair_tail(events=EVENTS):
    """修 events.jsonl 尾部：无换行则截到最后一个完整行；末行不可解析则丢弃。返回丢弃行数。"""
    if not os.path.exists(events):
        return 0
    with open(events, "rb") as f:
        data = f.read()
    if not data:
        return 0
    dropped = 0
    if not data.endswith(b"\n"):
        idx = data.rfind(b"\n")
        data = data[: idx + 1] if idx >= 0 else b""
        dropped += 1
    lines = data.split(b"\n")
    while lines and not lines[-1]:
        lines.pop()
    if lines:
        try:
            json.loads(lines[-1].decode("utf-8"))
        except Exception:
            lines.pop()
            dropped += 1
    if dropped:
        with open(events, "wb") as f:
            f.write(b"\n".join(lines) + b"\n")
    return dropped


def last_seq(events=EVENTS):
    if not os.path.exists(events):
        return 0
    seq = 0
    with open(events, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                seq = max(seq, int(json.loads(line)["id"][1:]))
            except Exception:
                continue
    return seq


def days_in(events=EVENTS):
    """事件流里已经写过的日子。崩溃重放的唯一依据：写过的天绝不写第二遍。"""
    days = set()
    if not os.path.exists(events):
        return days
    with open(events, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                days.add(int(json.loads(line)["day"]))
            except Exception:
                continue
    return days


def remember_region_event(event, last_by_region, streaks):
    """Advance a region's history using a recorded event."""
    region_id = event["region_id"]
    last_by_region[region_id] = event["id"]
    weights = event.get("weights")
    if isinstance(weights, dict) and isinstance(weights.get("cost"), int):
        streaks[region_id] = 0 if weights["cost"] else streaks.get(region_id, 0) + 1


def advance(days):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    me = acquire_lock()
    if not me:
        return 1
    try:
        os.makedirs(DATA, exist_ok=True)
        fixed = repair_tail()
        if fixed:
            print(f"· 修尾：丢弃 {fixed} 条不完整记录", file=sys.stderr)

        regions = read_json(REGIONS)["regions"]
        people = read_json(PEOPLE)["people"]
        region_by_id = {r["id"]: r for r in regions}
        people_by_id = {p["id"]: p for p in people}
        bonds = []
        bonds_path = os.path.join(ROOT, "modules", "m-p1-resident", "data", "bonds.json")
        if os.path.exists(bonds_path):
            try:
                with open(bonds_path, encoding="utf-8-sig") as f:
                    _bd = json.load(f)
                bonds = _bd if isinstance(_bd, list) else next((v for v in _bd.values() if isinstance(v, list)), [])
            except Exception:
                bonds = []
        intent_cache = {}
        rituals = load_rituals()
        if os.path.exists(TIME):
            t = read_json(TIME)
        else:
            dmax, smax = 0, 0
            if os.path.exists(EVENTS):
                with open(EVENTS, encoding="utf-8", errors="replace") as f:
                    for line in f:
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            ev0 = json.loads(line)
                            dmax = max(dmax, int(ev0["day"]))
                            smax = max(smax, int(ev0["id"][1:]))
                        except Exception:
                            continue
            t = {"version": "1.1", "day": dmax, "seq": smax}
            print(f"· 时钟缺失，已从事件流重建：第 {dmax} 天 / seq {smax}", file=sys.stderr)
        _max_day, _max_seq = 0, 0
        if os.path.exists(EVENTS):
            with open(EVENTS, encoding="utf-8-sig", errors="replace") as _f:
                for _line in _f:
                    _line = _line.strip()
                    if not _line:
                        continue
                    try:
                        _ev = json.loads(_line)
                        _max_day = max(_max_day, int(_ev["day"]))
                        _max_seq = max(_max_seq, int(_ev["id"][1:]))
                    except Exception:
                        continue
        if _max_day > int(t.get("day", 0)):
            print(f"· 时钟落后（{t.get('day')} < {_max_day}），已按事件流对齐", file=sys.stderr)
            t["day"] = _max_day
        t["seq"] = max(int(t.get("seq", 0)), _max_seq, last_seq())

        last_by_region = {}
        streaks = {}
        if os.path.exists(EVENTS):
            with open(EVENTS, encoding="utf-8-sig", errors="replace") as f:
                for line in f:
                    try:
                        remember_region_event(json.loads(line), last_by_region, streaks)
                    except (json.JSONDecodeError, KeyError, TypeError):
                        continue

        existing_days = days_in(EVENTS)

        try:
            rules = read_json(RULES).get("rules", [])
        except Exception:
            rules = []

        for i in range(days):
            next_day = int(t["day"]) + 1
            if next_day in existing_days:
                print(f"✗ 第 {next_day} 天已有事件：拒绝重放（崩溃重启的典型症状）", file=sys.stderr)
                return 2
            t["day"] = next_day
            day = next_day
            rng = random.Random(day * 7919)
            region = rng.choice(regions)
            members = [p for p in people if p["region_id"] == region["id"]]
            a = rng.choice(members)
            others = [m for m in members if m["id"] != a["id"]]
            b = rng.choice(others) if others else a

            f_hit, f_edge, f_mul = False, "", 1.0  # 矩阵留痕：只有走了加权抽样且倍率≠1 才记
            streak = streaks.get(region["id"], 0)
            if streak >= 3 and rng.random() < min(0.5, 0.10 * (streak - 2)):
                # 越顺越容易松懈：连续好事之后，失手与背约的概率上升
                etype = "slip" if rng.random() < 0.6 else "breach"
                text = rng.choice(TEMPLATES[etype]).format(r=region["name"], a=a["called"], b=b["called"])
            elif rules and rng.random() < 0.30:
                rule = rng.choice(rules)
                etype = rule["event_type"]
                base = rng.choice(TEMPLATES.get(etype, ["{r} 照旧过日子。"])).format(
                    r=region["name"], a=a["called"], b=b["called"])
                text = rule["translate"] + "。" + base.split("，")[0] + "。"
            else:
                if rng.random() < 0.10:
                    etype = "weather"
                else:
                    # 势力矩阵微调：加权选择替换 rng.choice(WEIGHTS...)，同一天同一种子结果确定
                    etype, f_hit, f_edge, f_mul = pick_type(rng, region, day)
                text = rng.choice(TEMPLATES[etype]).format(r=region["name"], a=a["called"], b=b["called"])

            t["seq"] += 1
            prev = last_by_region.get(region["id"])
            event = {
                "id": "E%04d" % t["seq"],
                "day": day,
                "region_id": region["id"],
                "type": etype,
                "text": text,
                "actors": [a["id"], b["id"]],
                "witnesses": rng.sample([m["id"] for m in members if m["id"] not in (a["id"], b["id"])],
                                        min(20, max(0, len(members) - 2))),
                "causes": [prev] if prev else [],
                "weights": dict(zip(("positive", "cost"),
                                    {"weather": (0, 1), "slip": (0, 1), "breach": (0, 2), "blackout": (0, 2)}.get(etype, (1, 0)))),
            }
            # 第二道闸：写之前再看一次事件流。崩溃若发生在 append 与 time.json 之间，
            # 重启重放会在这里被拦下；同一天永远只有一条。
            if day in days_in(EVENTS):
                print(f"✗ 第 {day} 天已有事件：拒绝重放（写入前二次核验）", file=sys.stderr)
                return 2
            with open(EVENTS, "a", encoding="utf-8") as f:
                f.write(json.dumps(event, ensure_ascii=False) + "\n")
                f.flush()
                os.fsync(f.fileno())
            remember_region_event(event, last_by_region, streaks)
            print("第 {d:>3} 天 · {r} · {t}".format(d=day, r=region["name"], t=text))
            if f_hit:
                trace_faction(day, region["id"], f_edge, f_mul, etype, event["id"])

            # ---- 节日 → 世界事件（B41 接入，2026-12-04）
            fest = festival_of_day(rituals, day)
            if fest:
                fscope = str(fest.get("scope") or "world").strip()
                freg = None if fscope.lower() in ("world", "all", "") else region_by_id.get(fscope)
                rng_f = random.Random(day * 31337 + 29)
                if freg is None:
                    # 世界级节日落在当日确定的一个区：同一份节日表 + 同一天 → 落在同一个区，便于复算
                    freg = rng_f.choice(regions)
                fmembers = [m for m in people if m["region_id"] == freg["id"]]
                if fmembers:
                    fa = rng_f.choice(fmembers)
                    fo = [m for m in fmembers if m["id"] != fa["id"]]
                    fb = rng_f.choice(fo) if fo else fa
                    t["seq"] += 1
                    fprev = last_by_region.get(freg["id"])
                    fevent = {
                        "id": "E%04d" % t["seq"],
                        "day": day,
                        "region_id": freg["id"],
                        "type": "gather",
                        "text": rng_f.choice(TEMPLATES["gather"]).format(
                            r=freg["name"], a=fa["called"], b=fb["called"], f=fest.get("name") or fest["id"]),
                        "actors": [fa["id"], fb["id"]],
                        "witnesses": rng_f.sample([m["id"] for m in fmembers if m["id"] not in (fa["id"], fb["id"])],
                                                  min(20, max(0, len(fmembers) - 2))),
                        "causes": [fprev] if fprev else [],
                        "weights": {"positive": 1, "cost": 0},
                    }
                    with open(EVENTS, "a", encoding="utf-8") as f:
                        f.write(json.dumps(fevent, ensure_ascii=False) + "\n")
                        f.flush()
                        os.fsync(f.fileno())
                    with open(FESTIVAL_TRACE, "a", encoding="utf-8") as f:
                        f.write(json.dumps({"day": day, "festival_id": fest["id"], "festival_day": int(fest["day"]),
                                            "event_id": fevent["id"]}, ensure_ascii=False) + "\n")
                    remember_region_event(fevent, last_by_region, streaks)
                    print("第 {d:>3} 天 · {r} · (festival:{f}) {t}".format(
                        d=day, r=freg["name"], f=fest["id"], t=fevent["text"]))

            # ---- 居民意图 → 世界事件（闭环 S1）
            rng_i = random.Random(day * 104729 + 17)
            conv = pick_intent(load_intents(day - 1, intent_cache), rng_i, people_by_id, bonds, region_by_id)
            if conv:
                ia, ib, itype, itext, icode, icause = conv
                ireg = region_by_id[ia["region_id"]]
                imembers = [m for m in people if m["region_id"] == ireg["id"]]
                iprev = last_by_region.get(ireg["id"])
                t["seq"] += 1
                ievent = {
                    "id": "E%04d" % t["seq"],
                    "day": day,
                    "region_id": ireg["id"],
                    "type": itype,
                    "text": itext,
                    "actors": [ia["id"], ib["id"]],
                    "witnesses": rng_i.sample([m["id"] for m in imembers if m["id"] not in (ia["id"], ib["id"])],
                                              min(20, max(0, len(imembers) - 2))),
                    "causes": ([icause] if icause else ([iprev] if iprev else [])),
                    "weights": {"positive": 1, "cost": 0},
                }
                with open(EVENTS, "a", encoding="utf-8") as f:
                    f.write(json.dumps(ievent, ensure_ascii=False) + "\n")
                    f.flush()
                    os.fsync(f.fileno())
                with open(INTENT_TRACE, "a", encoding="utf-8") as f:
                    f.write(json.dumps({"day": day, "knowledge_day": day - 1, "person_id": ia["id"], "code": icode,
                                        "event_id": ievent["id"]}, ensure_ascii=False) + "\n")
                remember_region_event(ievent, last_by_region, streaks)
                print("第 {d:>3} 天 · {r} · (intent:{c}) {t}".format(d=day, r=ireg["name"], c=icode, t=itext))
            if i % 50 == 49:
                heartbeat()

        write_atomic(TIME, t)
        return 0
    finally:
        release_lock(me)


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    sys.exit(advance(n))
