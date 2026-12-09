# -*- coding: utf-8 -*-
"""W1 世界内核端到端测试：帮/问/记四条腿 + 幂等 + 确定性 + 崩溃重放。

全部在 tempfile 隔离世界里跑子进程，绝不写真实 data/。
跑法：python modules/m-p1-resident/tests/test_world_core.py
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(MODULE))
TOOLS = os.path.join(ROOT, "tools")
CLOCK = os.path.join(ROOT, "modules", "m-w2-clock")
SETTLE = os.path.join(ROOT, "modules", "m-w3-settle")
PY = sys.executable
ACTIONS = {
    "help": ("help", 2, "帮过我"),
    "ask": ("teach", 1, "问过我"),
    "mark": ("build", 1, "记了下来"),
}


def sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def dump(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def run(argv, env):
    p = subprocess.run([PY] + argv, env=env, cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def events(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def make_world(tmp, day=10):
    paths = {
        "events": os.path.join(tmp, "clock", "events.jsonl"),
        "time": os.path.join(tmp, "clock", "time.json"),
        "lock": os.path.join(tmp, "clock", "engine.lock"),
        "people": os.path.join(tmp, "resident", "people.json"),
        "seed": os.path.join(tmp, "resident", "seed.json"),
        "memory": os.path.join(tmp, "resident", "memory.json"),
        "bonds": os.path.join(tmp, "resident", "bonds.json"),
        "regions": os.path.join(tmp, "regions.json"),
        "rules": os.path.join(tmp, "rules.json"),
        "state": os.path.join(tmp, "settle", "state.json"),
        "baseline": os.path.join(tmp, "settle", "baseline.json"),
        "page": os.path.join(tmp, "entry.html"),
    }
    people = [{"id": "P%04d" % i, "called": "人%d" % i,
               "region_id": "R%02d" % ((i - 1) % 3 + 1), "role": "守望",
               "unfinished": "未了。", "memory_span": "全部"} for i in range(1, 7)]
    regions = [{"id": "R%02d" % i, "name": "区%d" % i,
                "kind": "home" if i % 2 else "badland", "population": 2, "note": ""}
               for i in range(1, 4)]
    evs = [{"id": "E%04d" % d, "day": d, "region_id": "R01", "type": "help",
            "text": "旧事件 %d" % d, "actors": ["P0001", "P0002"],
            "causes": [], "weights": {"positive": 1, "cost": 0}} for d in range(1, day + 1)]
    dump(paths["people"], {"people": people})
    dump(paths["regions"], {"regions": regions})
    dump(paths["rules"], {"rules": []})
    dump(paths["seed"], {"memories": []})
    dump(paths["baseline"], {"baseline": {"R01": 50, "R02": 50, "R03": 50}})
    dump(paths["time"], {"version": "1.1", "day": day, "seq": day})
    with open(paths["events"], "w", encoding="utf-8") as f:
        for e in evs:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    with open(paths["page"], "w", encoding="utf-8") as f:
        f.write("<html><body></body></html>")
    env = os.environ.copy()
    env.update({k: v for k, v in {
        "SILICON_EVENTS": paths["events"], "SILICON_TIME": paths["time"],
        "SILICON_LOCK": paths["lock"], "SILICON_PEOPLE": paths["people"],
        "SILICON_SEED": paths["seed"], "SILICON_MEMORY": paths["memory"],
        "SILICON_BONDS": paths["bonds"], "SILICON_REGIONS": paths["regions"],
        "SILICON_RULES": paths["rules"], "SILICON_STATE": paths["state"],
        "SILICON_BASE": paths["baseline"], "SILICON_ENTRY_PAGE": paths["page"],
        "SILICON_SCHEMA": os.path.join(ROOT, "CONTRACTS", "world.schema.json"),
    }.items()})
    return paths, env


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ok, fails = 0, []

    def check(name, cond, detail=""):
        nonlocal ok
        if cond:
            ok += 1
            print("  ✓ " + name + (("  · " + detail) if detail else ""))
        else:
            fails.append(name)
            print("  ✗ " + name + (("  · " + detail) if detail else ""))

    act_py = os.path.join(TOOLS, "act.py")
    cli_py = os.path.join(MODULE, "cli.py")
    settle_py = os.path.join(SETTLE, "settle.py")
    engine_py = os.path.join(CLOCK, "engine.py")

    for action, (etype, weight, phrase) in ACTIONS.items():
        print("\n== 玩家动作 %s ==" % action)
        tmp = tempfile.mkdtemp(prefix="w1-act-%s-" % action)
        try:
            p, env = make_world(tmp)
            rc, out = run([act_py, "--act", action, "--person", "P0001"], env)
            check("%s 写入成功" % action, rc == 0, out.strip().splitlines()[-1] if out.strip() else "")
            evs = events(p["events"])
            ev = evs[-1]
            check("%s 事件形状" % action,
                  len(evs) == 11 and ev["type"] == etype and ev["by"] == "player"
                  and ev["actors"] == ["P0001"] and ev["weights"]["positive"] == weight
                  and ev["day"] == 10 and ev["region_id"] == "R01",
                  "%s %s +%d" % (ev["id"], ev["type"], ev["weights"]["positive"]))
            check("%s 不伪造户籍" % action,
                  all(x.get("id") != "player" for x in json.load(open(p["people"], encoding="utf-8"))["people"]))
            rc, out = run([cli_py, "derive"], env)
            mem = [m for m in json.load(open(p["memory"], encoding="utf-8"))["memories"]
                   if m.get("event_id") == ev["id"]]
            check("%s 某人记忆" % action, rc == 0 and len(mem) == 1
                  and mem[0]["person_id"] == "P0001" and mem[0]["kind"] == "kept"
                  and phrase in mem[0]["text"], out.strip().splitlines()[-1] if out.strip() else "")
            rc, out = run([settle_py], env)
            st = json.load(open(p["state"], encoding="utf-8"))
            r1 = next(r for r in st["regions"] if r["id"] == "R01")
            check("%s 区域数值" % action, rc == 0 and st["day"] == 10
                  and r1["events"] == 11 and r1["positivity"] == 60 + weight,
                  "events=%d positivity=%d" % (r1["events"], r1["positivity"]))
            with open(p["page"], "a", encoding="utf-8") as f:
                f.write("<p>%s</p>" % ev["text"])
            rc, out = run([act_py, "--verify", ev["id"]], env)
            check("%s verify 四条腿" % action, rc == 0 and "PASS" in out,
                  out.strip().splitlines()[-1] if out.strip() else "")
            rc, out = run([act_py, "--act", action, "--person", "P0001"], env)
            check("%s 重复调用幂等" % action, rc == 0 and "幂等跳过" in out
                  and len(events(p["events"])) == 11)
        finally:
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)

    print("\n== 确定性：两次回放逐字节一致 ==")
    hashes = []
    for k in range(2):
        tmp = tempfile.mkdtemp(prefix="w1-determinism-%d-" % k)
        try:
            p, env = make_world(tmp)
            for argv in ([engine_py, "1"], [settle_py], [cli_py, "derive"]):
                rc, out = run(argv, env)
                check("回放 %d %s rc=0" % (k, os.path.basename(argv[0])), rc == 0, out.strip().splitlines()[-1] if out.strip() else "")
            hashes.append(tuple(sha(p[x]) for x in ("events", "time", "state", "memory", "bonds")))
        finally:
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)
    if len(hashes) == 2:
        check("事件/时钟/结算/记忆/关系五文件逐字节一致", hashes[0] == hashes[1],
              " ".join(h[:12] for h in hashes[0]))

    print("\n== 崩溃重放：同一天不得写第二遍 ==")
    tmp = tempfile.mkdtemp(prefix="w1-replay-")
    try:
        p, env = make_world(tmp)
        dup = {"id": "E0011", "day": 11, "region_id": "R01", "type": "help",
               "text": "崩溃前已写", "actors": ["P0001", "P0002"],
               "causes": [], "weights": {"positive": 1, "cost": 0}}
        with open(p["events"], "a", encoding="utf-8") as f:
            f.write(json.dumps(dup, ensure_ascii=False) + "\n")
        before = sha(p["events"])
        dump(p["time"], {"version": "1.1", "day": 11, "seq": 11})  # 时钟已写、事件也在
        rc, out = run([engine_py, "1"], env)
        days0 = [e["day"] for e in events(p["events"])]
        check("时钟在 11 且事件有 11：不重复写第 11 天", days0.count(11) == 1,
              "rc=%d · day11=%d 条" % (rc, days0.count(11)))
        dump(p["time"], {"version": "1.1", "day": 10, "seq": 11})  # 崩溃在 time.json 之前
        rc, out = run([engine_py, "1"], env)
        days = [e["day"] for e in events(p["events"])]
        check("时钟停留在 10：重放不重复写第 11 天", days.count(11) == 1,
              "rc=%d · day11=%d 条" % (rc, days.count(11)))
        ids = [e["id"] for e in events(p["events"])]
        check("事件 id 不重复", len(ids) == len(set(ids)))
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)

    print("\n世界内核：通过 %d · 失败 %d" % (ok, len(fails)))
    if fails:
        print("失败项：" + "、".join(fails))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
