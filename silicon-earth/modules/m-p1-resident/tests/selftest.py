# -*- coding: utf-8 -*-
"""m-p1-resident · 自检（交付前必跑）

只读 + 幂等重算，不改任何业务语义：
  1 文件齐全（户籍/记忆/种子/关系/分区）
  2 户籍：id 唯一、格式、区域存在、分区合计对得上
  3 记忆：外键存在、lost 必带认不出谁、种子没丢
  4 关系：可重建、确定性
  5 派生幂等：连跑两次 derive，字节一致
  6 智能体：next 确定性、有话说
"""
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(MODULE, "src"))
sys.path.insert(0, HERE)   # 经 cli.py runpy 启动时 tests 目录不在 path，显式补上

import paths  # noqa: E402
from store import load_events, load_json, load_memories  # noqa: E402
from fingerprint import order_ok as _order_ok  # noqa: E402


def agent_fp_order(people_list):
    """负控用：与 fingerprint.order_ok 同一实现，确保没有两套顺序口径。"""
    return _order_ok(people_list)

FAILS = []
CHECKS = []


def check(name, ok, detail=""):
    print(("  ✓ " if ok else "  ✗ ") + name + (("  · " + detail) if detail else ""))
    CHECKS.append(name)
    if not ok:
        FAILS.append(name)
    return ok


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_cli(*args):
    p = subprocess.run([sys.executable, os.path.join(MODULE, "cli.py")] + list(args),
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print("m-p1-resident · 自检\n")

    # 1 文件
    need = [paths.PEOPLE, paths.MEMORY, paths.SEED, paths.BONDS, paths.REGIONS, paths.EVENTS]
    miss = [os.path.relpath(p, paths.ROOT) for p in need if not os.path.exists(p)]
    if not check("文件齐全", not miss, "缺 " + "、".join(miss) if miss else ""):
        print("\n未通过：先跑 python modules/m-p1-resident/cli.py merge / derive")
        return 1

    # 2 户籍
    people = (load_json(paths.PEOPLE, {}) or {}).get("people", [])
    ids = [p.get("id") for p in people]
    regions = (load_json(paths.REGIONS, {}) or {}).get("regions", [])
    rids = {r.get("id") for r in regions}
    check("户籍非空", len(people) > 0, "%d 人" % len(people))
    check("id 唯一", len(ids) == len(set(ids)), "%d 个" % len(set(ids)))
    check("id 格式", all(isinstance(i, str) and i.startswith("P") and i[1:].isdigit() for i in ids))
    check("区域外键", all(p.get("region_id") in rids for p in people))

    parts_sum = 0
    part_dir = paths.PARTS
    if os.path.isdir(part_dir):
        for name in os.listdir(part_dir):
            if name.endswith(".json"):
                parts_sum += len((load_json(os.path.join(part_dir, name), {}) or {}).get("people", []))
    check("分区合计 == people.json", parts_sum == len(people), "%d vs %d" % (parts_sum, len(people)))

    # 3 记忆
    memories = load_memories(paths.MEMORY)
    events = load_events(paths.EVENTS)
    eids = {e.get("id") for e in events}
    pid_set = set(ids)
    bad_person = [m.get("id") for m in memories if m.get("person_id") not in pid_set]
    bad_event = [m.get("id") for m in memories if m.get("event_id") and m["event_id"] not in eids]
    bad_lost = [m.get("id") for m in memories
                if m.get("kind") == "lost" and m.get("event_id") and not m.get("unrecognized")]
    bad_unrec = [m.get("id") for m in memories
                 if m.get("unrecognized") and m["unrecognized"] not in pid_set]
    check("记忆人外键", not bad_person, "坏 %d" % len(bad_person))
    check("记忆事件外键", not bad_event, "坏 %d" % len(bad_event))
    check("lost 必带认不出谁", not bad_lost, "坏 %d" % len(bad_lost))
    check("unrecognized 是真人", not bad_unrec, "坏 %d" % len(bad_unrec))

    seed = (load_json(paths.SEED, {}) or {}).get("memories", [])
    mem_by_id = {m.get("id"): m for m in memories}
    seed_lost = [m.get("id") for m in seed if m.get("id") not in mem_by_id]
    check("种子仍在记忆里", not seed_lost, "丢 %d" % len(seed_lost))

    # 3.6 实质覆盖率（D2）：在场不等于被记住，水分必须为 0
    witness = [m.get("id") for m in memories if m.get("text") == "那天我在场。"]
    check("「那天我在场」出现 0 次", not witness, "有 %d 条" % len(witness))
    real_named = {m.get("person_id") for m in memories if m.get("text") != "那天我在场。"}
    rate = len(real_named) * 100.0 / max(1, len(people))
    bootstrap = not events and (load_json(paths.TIME, {}) or {}).get("day") == 0
    if bootstrap:
        seeded_people = {m.get("person_id") for m in seed if m.get("text") != "那天我在场。"}
        check("第 0 天的实质记忆来自种子", real_named == seeded_people,
              "%d 人 · %.2f%%" % (len(real_named), rate))
    else:
        check("实质被记住覆盖率在 3%–5%", 3.0 <= rate <= 5.0,
              "%d 人 · %.2f%%" % (len(real_named), rate))

    # 3.5 记忆跨度时效（D1）：跨度必须真的在筛，且实现与独立口径一致
    import agent  # noqa: E402
    span_map = {"三天": 3, "三年": 1095, "全部": None, "记不住": 0}
    check("跨度表与实现一致", agent.SPAN_DAYS == span_map,
          " ".join("%s=%s" % (k, v) for k, v in span_map.items()))
    by_person = {}
    for m in memories:
        by_person.setdefault(m.get("person_id"), []).append(m)
    drift = 0          # 实现与独立口径不一致的人数
    hidden = 0         # 跨度之外的记忆条数
    hidden_person = 0  # 有跨度外记忆的人数
    for p in people:
        mine = by_person.get(p.get("id"), [])
        if not mine:
            continue
        ref = max(int(m.get("day") or 0) for m in mine)
        lim = span_map.get(p.get("memory_span") or "全部", None)
        expect = [m for m in mine
                  if ref - int(m.get("day") or 0) >= 0
                  and (lim is None or ref - int(m.get("day") or 0) <= lim)]
        got = agent.visible_memories(p, ref, mine)
        if len(got) != len(expect):
            drift += 1
        if len(expect) < len(mine):
            hidden += len(mine) - len(expect)
            hidden_person += 1
    check("跨度时效（实现==独立口径）", drift == 0, "不一致 %d 人" % drift)
    if bootstrap:
        sample = [{"day": 1}, {"day": 2}]
        check("第 0 天用边界样本验证跨度", agent.visible_memories(
            {"memory_span": "三天"}, 5, sample) == [sample[1]])
    else:
        check("跨度真的在筛", hidden_person > 0,
              "%d 人有跨度外记忆 · 共 %d 条（看不见，未删除）" % (hidden_person, hidden))
    check("记忆总条数不因跨度改变", len(load_memories(paths.MEMORY)) == len(memories),
          "%d 条" % len(memories))

    # 4 关系与派生的一致性（只读：在临时目录重算，绝不写真实 data/）
    import shutil  # noqa: E402
    import tempfile  # noqa: E402

    import bonds as bonds_mod  # noqa: E402
    import memory as memory_mod  # noqa: E402

    bonds = (load_json(paths.BONDS, {}) or {}).get("bonds", [])
    check("关系无自指", all(b.get("a") != b.get("b") for b in bonds))

    # 4.5 关系外键与重复对（D4：bonds 过去没有任何校验，坏数据可以一路裸奔到消费端）
    bad_a = [i for i, b in enumerate(bonds) if b.get("a") not in pid_set]
    bad_b = [i for i, b in enumerate(bonds) if b.get("b") not in pid_set]
    seen = set()
    dup_pair = [i for i, b in enumerate(bonds)
                if (b.get("a"), b.get("b")) in seen or seen.add((b.get("a"), b.get("b")))]
    neg = [i for i, b in enumerate(bonds)
           if any(isinstance(b.get(k), int) and not isinstance(b.get(k), bool) and b.get(k) < 0
                  for k in ("helped", "taught", "breached", "last_day"))]
    check("关系外键（a/b 都是真人）", not bad_a and not bad_b,
          "坏 %d" % (len(bad_a) + len(bad_b)))
    check("关系无重复对", not dup_pair, "重复 %d" % len(dup_pair))
    check("关系计数非负", not neg, "负数 %d" % len(neg))

    tmp = tempfile.mkdtemp(prefix="resident-selftest-")
    try:
        ev = os.path.join(tmp, "events.jsonl")
        sd = os.path.join(tmp, "seed.json")
        mo = os.path.join(tmp, "memory.json")
        bo = os.path.join(tmp, "bonds.json")
        shutil.copyfile(paths.EVENTS, ev)
        shutil.copyfile(paths.SEED, sd)
        memory_mod.derive(events_path=ev, seed_path=sd, out_path=mo)
        bonds_mod.derive(events_path=ev, out_path=bo)
        der_m = (load_json(mo, {}) or {}).get("memories", [])
        der_b = (load_json(bo, {}) or {}).get("bonds", [])
        check("真实 memory == 重算", der_m == memories, "%d 条" % len(der_m))
        check("真实 bonds == 重算", der_b == bonds, "%d 对" % len(der_b))
        h1, h2 = sha(mo), sha(bo)
        memory_mod.derive(events_path=ev, seed_path=sd, out_path=mo)
        bonds_mod.derive(events_path=ev, out_path=bo)
        check("derive 幂等（字节一致）", sha(mo) == h1 and sha(bo) == h2)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # 6 智能体
    p0 = people[0]
    a1 = agent.next_action(p0, memories, bonds, people)
    a2 = agent.next_action(p0, memories, bonds, people)
    check("next 确定性", a1 == a2 and bool(a1.get("text")), a1.get("code", ""))

    # 6.5 时间基准（D7）：「最近 30 天」必须锚在世界公开日，不是全局最新记忆日
    ctx_real = agent.build_context(memories, bonds)
    wt = agent.world_today()
    check("时间基准 = 世界公开日（time.json 可读时 ctx.today == 该日）",
          wt is not None and ctx_real["today"] == wt,
          "today=%s · 记忆最大日=%s" % (ctx_real["today"], ctx_real["latest_day"]))
    check("ctx.today 与 latest_day 分离（latest_day 仅观测，不驱动规则）",
          "today" in ctx_real and "latest_day" in ctx_real,
          "today=%s latest_day=%s" % (ctx_real["today"], ctx_real["latest_day"]))
    import tempfile as _tf  # noqa: E402
    _tmp2 = _tf.mkdtemp(prefix="resident-today-selftest-")
    _saved, _cached = paths.TIME, dict(agent._TODAY_CACHE)
    try:
        _tp = os.path.join(_tmp2, "time.json")
        with open(_tp, "w", encoding="utf-8") as f:
            json.dump({"version": "1.0", "day": 1000, "seq": 1}, f)
        paths.TIME = _tp
        agent._TODAY_CACHE.clear()
        check("改世界日后 ctx 跟着变（时间基准真的在读公共日历）",
              agent.build_context(memories, bonds)["today"] == 1000)
    finally:
        paths.TIME = _saved
        agent._TODAY_CACHE.clear()
        agent._TODAY_CACHE.update(_cached)
        shutil.rmtree(_tmp2, ignore_errors=True)

    rc, out = run_cli("show", p0["id"])
    check("show 可用", rc == 0 and "未了的事" in out and "记忆" in out)

    # 7 设计规格与实现不许漂移
    spec_path = os.path.join(MODULE, "spec", "agent-spec.json")
    spec = load_json(spec_path, {}) or {}
    check("设计规格存在", bool(spec.get("spec_version")), spec.get("spec_version", ""))
    spec_codes = [r.get("code") for r in (spec.get("decision", {}) or {}).get("rules", [])]
    impl_codes = [r["code"] for r in agent.RULES]
    check("规格规则 == 实现规则（含顺序）", spec_codes == impl_codes, " / ".join(impl_codes))
    schema = load_json(os.path.join(paths.ROOT, "CONTRACTS", "world.schema.json"), {}) or {}
    defs = schema.get("definitions", {})
    want_req = (defs.get("person", {}) or {}).get("required", [])
    got_req = (spec.get("entity", {}) or {}).get("required", [])
    check("规格必填字段 == 契约", set(want_req) == set(got_req), "、".join(got_req))
    want_kind = set(((defs.get("memory", {}) or {}).get("properties", {})
                     .get("kind", {}) or {}).get("enum", []))
    got_kind = set((spec.get("memory", {}) or {}).get("kinds", {}).keys())
    check("规格记忆种类 == 契约", want_kind == got_kind, "、".join(sorted(got_kind)))
    check("设计白皮书存在", os.path.exists(os.path.join(MODULE, "AGENT-DESIGN.md")))

    # 8 确定性指纹与跨进程复算（AD-014：可复算承诺的地基）
    fp_path = os.path.join(HERE, "fingerprint.py")
    fps = []
    for _ in range(2):
        r = subprocess.run([sys.executable, fp_path], capture_output=True)
        fps.append(r.stdout.decode("utf-8", errors="replace").strip())
    try:
        fp = json.loads(fps[0])
    except Exception:  # noqa: BLE001
        fp = {}
    check("世界指纹可生成（people/memory/bonds/events/rules 齐）",
          len(fp.get("world", {})) == 5 and len(fp.get("rules_hash", "")) == 64,
          "rules " + fp.get("rules_hash", "?")[:12])
    check("people.json 顺序已规范化（id 升序）", fp.get("people_order_ok") is True)
    check("全量推演跨进程逐字节一致（可复算）",
          len(fps[0]) > 0 and fps[0] == fps[1],
          "sweep " + fp.get("sweep_digest", "?")[:12])
    # 负控：证明 order_ok 不是恒真断言（乱序必须被识别）
    # 注意：people[:10]+people[10:] 等于原列表（仍升序），必须真打乱才有负控意义
    head_tail_swap = [people[-1]] + people[1:-1] + [people[0]]
    check("乱序负控生效（头尾对调后 order_ok 必须为 False）",
          agent_fp_order(head_tail_swap) is False)

    print("")
    if FAILS:
        print("未通过：%d 项 · %s" % (len(FAILS), "、".join(FAILS)))
        return 1
    print("全部通过：%d 项" % len(CHECKS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
