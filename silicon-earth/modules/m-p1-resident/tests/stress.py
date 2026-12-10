# -*- coding: utf-8 -*-
"""高强度压测：随机世界 × 多轮 × 对抗负控 × 并发只读 × 真实数据全量推演。

跑法：
  python modules/m-p1-resident/tests/stress.py                  # 默认 5 轮
  python modules/m-p1-resident/tests/stress.py --rounds 20
  python modules/m-p1-resident/tests/stress.py --people 1000 --days 1000 --rounds 3

判定：任何一项失败即 rc=1。真实数据只读，不写 data/。
"""
import argparse
import copy
import json
import os
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import agent  # noqa: E402
import bonds as bonds_mod  # noqa: E402
import memory  # noqa: E402
import paths  # noqa: E402
from harness import (Suite, cleanup, expected_bonds, expected_memories,  # noqa: E402
                     fresh_dir, make_world, sha, validate_world)

CODES = {r["code"] for r in agent.RULES}


def tuple_mem(rows):
    return [(m["person_id"], m["kind"], m["text"], m.get("unrecognized"), m.get("event_id"))
            for m in rows]


def corrupt(kind, people, memories, bonds):
    p, m, b = copy.deepcopy(people), copy.deepcopy(memories), copy.deepcopy(bonds)
    if kind == "dup_memory":
        m.append(dict(m[0]))
    elif kind == "bad_person":
        m[0]["person_id"] = "P9999"
    elif kind == "lost_no_unrec":
        m.append({"id": "M9998", "person_id": p[0]["id"], "day": 1, "kind": "lost",
                  "text": "x", "event_id": "E0001", "unrecognized": None})
    elif kind == "self_unrec":
        m.append({"id": "M9997", "person_id": p[0]["id"], "day": 1, "kind": "lost",
                  "text": "x", "event_id": "E0001", "unrecognized": p[0]["id"]})
    elif kind == "bond_self":
        b.append({"a": p[0]["id"], "b": p[0]["id"], "helped": 1, "taught": 0,
                  "breached": 0, "last_day": 1, "last_event": "E0001"})
    elif kind == "bond_bad_fk":
        # a 指向不存在的人（外键裸奔的典型症状）
        b.append({"a": "P9999", "b": p[0]["id"], "helped": 1, "taught": 0,
                  "breached": 0, "last_day": 1, "last_event": None})
    elif kind == "bond_dup_pair":
        # 同一对关系出现两条（派生逻辑出错或被手改的典型症状）
        if b:
            b.append(dict(b[0]))
    elif kind == "bond_negative":
        # 计数为负数
        b.append({"a": p[0]["id"], "b": p[1]["id"], "helped": -1, "taught": 0,
                  "breached": 0, "last_day": 1, "last_event": None})
    elif kind == "dup_person":
        p.append(dict(p[0]))
    return p, m, b


NEGATIVE_CASES = {
    "dup_memory": "id 重复",
    "bad_person": "person_id 不存在",
    "lost_no_unrec": "lost 缺 unrecognized",
    "self_unrec": "unrecognized 是自己",
    "bond_self": "自指",
    "bond_bad_fk": "a 不存在",
    "bond_dup_pair": "(a,b) 重复",
    "bond_negative": "为负数",
    "dup_person": "id 重复",
}


def sweep(people, memories, bonds):
    ctx = agent.build_context(memories, bonds)
    out = {}
    for p in people:
        out[p["id"]] = agent.next_action(p, memories, bonds, people, ctx)
    return out


def parallel_sweep(people, memories, bonds, threads):
    ctx = agent.build_context(memories, bonds)
    chunks = [people[i::threads] for i in range(threads)]

    def run(chunk):
        return {p["id"]: agent.next_action(p, memories, bonds, people, ctx) for p in chunk}

    with ThreadPoolExecutor(max_workers=threads) as ex:
        parts = list(ex.map(run, chunks))
    out = {}
    for part in parts:
        out.update(part)
    return out


def _write_report(path, payload):
    """原子写 worker 报告（供编排器聚合）。仅在给了 --report 时调用。"""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=5)
    ap.add_argument("--people", type=int, default=200)
    ap.add_argument("--days", type=int, default=300)
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--real-sweeps", type=int, default=2)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--minutes", type=float, default=None,
                    help="时间预算：跑满分钟数即停（rounds 变成上限）。夜间长压用。")
    ap.add_argument("--report", default=None,
                    help="每轮结束原子写一份 JSON 报告（编排器聚合用）")
    args = ap.parse_args()

    s = Suite("高强度压测")
    print("轮数上限 %d · 时间预算 %s · 每轮 %d 人 / %d 天 · 并发 %d · 真实全量 %d 遍"
          % (args.rounds, ("%.1f 分钟" % args.minutes) if args.minutes else "无",
             args.people, args.days, args.threads, args.real_sweeps))
    t_all = time.time()
    budget_end = (time.time() + args.minutes * 60) if args.minutes else None
    stopped_by_budget = False

    r = 0
    while True:
        r += 1
        t0 = time.time()
        tmp = fresh_dir("resident-stress-")
        try:
            w = make_world(tmp, n_people=args.people, days=args.days,
                           seed=args.seed * 1000 + r, bad_lines=r % 3)
            memory.derive(events_path=w["events_path"], seed_path=w["seed_path"],
                          out_path=w["memory_path"])
            bonds_mod.derive(events_path=w["events_path"], out_path=w["bonds_path"])

            mem = json.load(open(w["memory_path"], encoding="utf-8"))["memories"]
            bnd = json.load(open(w["bonds_path"], encoding="utf-8"))["bonds"]
            exp_m = expected_memories(w["events"], w["seed"])
            exp_b = expected_bonds(w["events"])

            s.check("第 %d 轮 记忆对账" % r, tuple_mem(mem) == exp_m,
                    "%d 条" % len(mem))
            s.check("第 %d 轮 关系对账" % r,
                    len(bnd) == len(exp_b)
                    and {(b["a"], b["b"]): (b["helped"], b["taught"], b["breached"]) for b in bnd}
                    == {k: (v["helped"], v["taught"], v["breached"]) for k, v in exp_b.items()},
                    "%d 对" % len(bnd))

            # 幂等
            h1, h2 = sha(w["memory_path"]), sha(w["bonds_path"])
            memory.derive(events_path=w["events_path"], seed_path=w["seed_path"],
                          out_path=w["memory_path"])
            bonds_mod.derive(events_path=w["events_path"], out_path=w["bonds_path"])
            s.check("第 %d 轮 派生幂等" % r,
                    sha(w["memory_path"]) == h1 and sha(w["bonds_path"]) == h2)

            # 干净世界必须过不变量
            base_problems = validate_world(w["people"], mem, bnd)
            s.check("第 %d 轮 干净世界无不变量问题" % r, not base_problems,
                    "、".join(base_problems[:3]))

            # 负控：六种坏数据必须被抓
            for kind, token in NEGATIVE_CASES.items():
                cp, cm, cb = corrupt(kind, w["people"], mem, bnd)
                probs = validate_world(cp, cm, cb)
                s.check("第 %d 轮 负控-%s 被抓" % (r, kind),
                        any(token in x for x in probs), "、".join(probs[:2]))

            # 全量推演：合法性 + 确定性 + 并发一致
            d1 = sweep(w["people"], mem, bnd)
            d2 = sweep(w["people"], mem, bnd)
            dp = parallel_sweep(w["people"], mem, bnd, args.threads)
            s.check("第 %d 轮 推演全合法" % r,
                    all(v["code"] in CODES and v["text"].strip() for v in d1.values()))
            s.check("第 %d 轮 推演确定性" % r, d1 == d2)
            s.check("第 %d 轮 并发只读一致（%d 线程）" % (r, args.threads), d1 == dp)

            dist = {}
            for v in d1.values():
                dist[v["code"]] = dist.get(v["code"], 0) + 1
            print("    · 第 %d 轮 %.1fs · 记忆 %d · 关系 %d · 分布 %s"
                  % (r, time.time() - t0, len(mem), len(bnd),
                     json.dumps(dict(sorted(dist.items())), ensure_ascii=False)))
        finally:
            cleanup(tmp)

        if args.report:
            _write_report(args.report, {
                "seed": args.seed, "rounds_done": r, "ok": s.ok,
                "fails": list(s.fails), "minutes_elapsed":
                    round((time.time() - t_all) / 60.0, 2)})
        if r >= args.rounds:
            break
        if budget_end and time.time() >= budget_end:
            stopped_by_budget = True
            print("    · 时间预算用尽，在第 %d 轮后停止" % r)
            break

    # 真实数据全量推演（只读、同一份内存快照比多次）
    try:
        people, memories, bonds, _ = agent.load_all()
        t0 = time.time()
        runs = [sweep(people, memories, bonds) for _ in range(max(1, args.real_sweeps))]
        dt = time.time() - t0
        s.check("真实数据 %d 人 全量推演合法" % len(people),
                all(v["code"] in CODES for v in runs[0].values()))
        s.check("真实数据多次推演完全一致", all(r == runs[0] for r in runs))
        s.check("真实数据并发只读一致",
                parallel_sweep(people, memories, bonds, args.threads) == runs[0])
        dist = {}
        for v in runs[0].values():
            dist[v["code"]] = dist.get(v["code"], 0) + 1
        print("    · 真实数据 %d 人 × %d 遍 %.1fs（%.1f ms/遍）· 分布 %s"
              % (len(people), len(runs), dt, dt * 1000 / len(runs),
                 json.dumps(dict(sorted(dist.items())), ensure_ascii=False)))
        if not dist.get("unfinished"):
            print("    · 提示：真实数据里 unfinished 兜底 0 人（12661 人 needs 全部恰好 2 项）"
                  "——规则结构可达，数据不可达；解法见 subsidiaries/cph4/subsidiaries/cph4/docs/T8-兜底可达方案.md"
                  "（cli.py migrate-needs 预演可看效果，写盘须人工批准），"
                  "进度在 subsidiaries/cph4/subsidiaries/cph4/docs/AUTO-DRIVE.md（AD-006）")
    except Exception as e:  # noqa: BLE001
        s.check("真实数据全量推演", False, "%s: %s" % (type(e).__name__, e))

    # 真实事件派生等价：只读真实事件流，写到临时目录，与现有派生逐条比对
    try:
        tmp = fresh_dir("resident-real-")
        try:
            ev = os.path.join(tmp, "events.jsonl")
            sd = os.path.join(tmp, "seed.json")
            mem_o = os.path.join(tmp, "memory.json")
            bnd_o = os.path.join(tmp, "bonds.json")
            shutil.copyfile(paths.EVENTS, ev)
            shutil.copyfile(paths.SEED, sd)
            memory.derive(events_path=ev, seed_path=sd, out_path=mem_o)
            bonds_mod.derive(events_path=ev, out_path=bnd_o)
            cur_m = json.load(open(paths.MEMORY, encoding="utf-8"))["memories"]
            cur_b = json.load(open(paths.BONDS, encoding="utf-8"))["bonds"]
            new_m = json.load(open(mem_o, encoding="utf-8"))["memories"]
            new_b = json.load(open(bnd_o, encoding="utf-8"))["bonds"]
            s.check("真实事件派生记忆 == 现有 memory.json", cur_m == new_m, "%d 条" % len(new_m))
            s.check("真实事件派生关系 == 现有 bonds.json", cur_b == new_b, "%d 对" % len(new_b))
        finally:
            cleanup(tmp)
    except Exception as e:  # noqa: BLE001
        s.check("真实事件派生等价", False, "%s: %s" % (type(e).__name__, e))

    print("\n总耗时 %.1fs" % (time.time() - t_all))
    return s.done()


if __name__ == "__main__":
    sys.exit(main())
