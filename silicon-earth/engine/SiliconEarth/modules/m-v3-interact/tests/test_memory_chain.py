# -*- coding: utf-8 -*-
"""B2 verify · 记忆链：一个人被点开时，看到的是"他自己"的那条链，不是全知视图。

验的东西（12 项）：
  1 真实 P0101 能出链：跨度=三天 → 只露近三天，visible + hidden_count = 他名下记忆总数
  2 换一天（跨到跨度之外）：visible 归零、hidden 仍是全部——看不见 ≠ 删了
  3 造一个"记不住"的人：visible 为空但 hidden_count > 0
  4 lost + unrecognized 必须出现在 loss 段（且在 visible 里）
  5 跨度之外的 lost 不进 loss 段（不列他看不见的内容）
  6 bonds 的 trust 与 m-p1-resident 的 social.trust 逐条一致（直接调它，不另发明公式）
  7 today 与 `agent_core.py next` 同一天同一人结论一致（跑真 CLI 对比）
  8 未知 id → chain() 返回 None；CLI rc=1 且给出原因
  9 只读：跑前后 people/memory/bonds 的 sha256 不变（真实数据 + 临时副本各一遍）
 10 确定性：同输入两次 --json 逐字节一致；chain() 不修改入参
 11 visible 按 day 升序，条目字段就是 day/kind/text/event_id
 12 人读输出五段齐全，每段 ≤6 行

rc=0 全过 / 1 失败。跑法：python modules/m-v3-interact/tests/test_memory_chain.py
所有写动作只发生在 tempfile 目录；真实数据只读。
"""
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(MOD, "..", ".."))
CLI = os.path.join(MOD, "src", "memory_chain.py")
AGENT_CORE = os.path.join(ROOT, "modules", "m-p1-resident", "src", "cognition", "agent_core.py")
DATA = os.path.join(ROOT, "modules", "m-p1-resident", "data")
ok = True


def check(cond, msg):
    global ok
    print(("PASS  " if cond else "FAIL  ") + msg)
    ok = ok and bool(cond)


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, rel))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run(args, cwd=ROOT):
    p = subprocess.run([sys.executable, "-X", "utf8"] + args, cwd=cwd,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, p.stdout or "", p.stderr or ""


mc = load("memory_chain", os.path.join("modules", "m-v3-interact", "src", "memory_chain.py"))
social = load("social", os.path.join("modules", "m-p1-resident", "src", "cognition", "social.py"))


def synth(people, memories, bonds):
    """自洽的最小世界：不带九区/事件/意图，decide 走个人条件（够验口径，不靠真数据）。"""
    return {"people": people, "memory": memories, "bonds": bonds,
            "regions": {}, "events": [], "intents": [],
            "profiles": {"profiles": {}, "default": {}}}


def person(pid, span="三年", needs=None, unfinished="把这件事做完", rid="R01"):
    return {"id": pid, "called": "测试" + pid, "region_id": rid, "power": "协议方", "org": "测试组织",
            "role": "测试 · 值守", "memory_span": span, "unfinished": unfinished,
            "needs": needs or ["算力"]}


def mem(mid, pid, day, kind="kept", text=None, event_id=None, unrec=None):
    return {"id": mid, "person_id": pid, "day": day, "kind": kind,
            "text": text or ("第 %d 天的事。" % day), "event_id": event_id, "unrecognized": unrec}


def main():
    real = mc.load_data()
    real_total = sum(1 for m in real["memory"] if m.get("person_id") == "P0101")

    # ---------------------------------------------------------------- 1 真实 P0101（第 51 天，跨度三天）
    print("\n— 1 真实 P0101 能出链 —")
    out = mc.chain("P0101", 51, data=real)
    check(out is not None and out["person"]["id"] == "P0101", "P0101 有链（person.id=P0101）")
    vis, hid = out["visible"], out["hidden_count"]
    check(len(vis) + hid == real_total == 2, "visible(%d)+hidden(%d)=%d=他名下记忆总数" % (len(vis), hid, real_total))
    check([m["day"] for m in vis] == [50] and hid == 1, "跨度=三天：只露第 50 天那条（hidden=1）")

    # ---------------------------------------------------------------- 2 跨到跨度之外
    print("\n— 2 跨度之外：看不见 ≠ 删了 —")
    out830 = mc.chain("P0101", 830, data=real)
    check(out830["visible"] == [] and out830["hidden_count"] == real_total,
          "第 830 天：visible=0、hidden_count=%d（一条没删）" % real_total)

    # ---------------------------------------------------------------- 3 记不住的人
    print("\n— 3 记不住的人 —")
    d = synth([person("X1", span="记不住")],
              [mem("MX1", "X1", 100, text="很久以前的事，早忘了。")], [])
    o = mc.chain("X1", 830, data=d)
    check(o["visible"] == [] and o["hidden_count"] == 1, "记不住：visible 为空、hidden_count=1")
    check(o["today"]["action"] == "write_down", "记不住的人今天先写下来（decide 的 span:记不住 分支）")

    # ---------------------------------------------------------------- 4 lost + unrecognized
    print("\n— 4 认不出的 —")
    d = synth([person("X2", span="三年")],
              [mem("MX2", "X2", 820, kind="lost", text="那一段被断电截断了。", event_id="E0820", unrec="P9999"),
               mem("MX3", "X2", 821)], [])
    o = mc.chain("X2", 830, data=d)
    check(len(o["loss"]) == 1 and o["loss"][0]["event_id"] == "E0820"
          and o["loss"][0]["text"] == "那一段被断电截断了。", "lost+unrecognized 进 loss 段（E0820）")
    check(any(m["kind"] == "lost" and m["event_id"] == "E0820" for m in o["visible"]),
          "这条 lost 同时在 visible 里（loss 是它的单列视图）")

    # ---------------------------------------------------------------- 5 跨度外的 lost 不进 loss
    print("\n— 5 跨度外的 lost 不列内容 —")
    d = synth([person("X3", span="三天")],
              [mem("MX4", "X3", 800, kind="lost", text="看不见的那一段。", event_id="E0800", unrec="P8888")], [])
    o = mc.chain("X3", 830, data=d)
    check(o["loss"] == [] and o["hidden_count"] == 1, "跨度外的 lost 只在 hidden_count 里，不进 loss 段")

    # ---------------------------------------------------------------- 6 bonds.trust 与 social.trust 一致
    print("\n— 6 关系 trust 口径 —")
    o = mc.chain("P0101", 830, data=real)
    check(len(o["bonds"]) == 1 and o["bonds"][0]["with"] == "P0102", "P0101 只有一条关系（P0102）")
    pair = [b for b in real["bonds"] if "P0101" in (b.get("a"), b.get("b"))
            and "P0102" in (b.get("a"), b.get("b"))]
    check(o["bonds"][0]["trust"] == social.trust(pair, "P0101"),
          "P0102 的 trust 与 social.trust(%d 条) 完全相等：%r" % (len(pair), o["bonds"][0]["trust"]))
    check(o["bonds"][0]["helped"] == sum(int(b.get("helped") or 0) for b in pair)
          and o["bonds"][0]["taught"] == sum(int(b.get("taught") or 0) for b in pair),
          "帮/教计数与 bonds.json 合计一致（0/1）")

    d = synth([person("X4"), person("X5")],
              [], [{"a": "X4", "b": "X5", "helped": 2, "taught": 0, "breached": 0, "last_day": 40},
                   {"a": "X5", "b": "X4", "helped": 1, "taught": 0, "breached": 0, "last_day": 45}])
    o = mc.chain("X4", 830, data=d)
    both = d["bonds"]
    check(o["bonds"][0]["helped"] == 3 and o["bonds"][0]["last_day"] == 45
          and o["bonds"][0]["trust"] == social.trust(both, "X4"),
          "双向多条合成一行（帮 3 · 最近 45 天），trust 仍走 social.trust")

    # ---------------------------------------------------------------- 7 today 与 agent_core next 一致
    print("\n— 7 today 与 agent_core.py next 一致 —")
    for day in (830, 51):
        rc, so, se = run([AGENT_CORE, "next", "P0101", "--day", str(day)])
        m = re.search(r"→\s*(\w+)", so)
        want = m.group(1) if m else None
        got = mc.chain("P0101", day, data=real)["today"]["action"]
        check(rc == 0 and want == got, "第 %d 天：chain=%s / agent_core next=%s" % (day, got, want))
    today = mc.chain("P0101", 830, data=real)["today"]
    check(today["action"] == "unfinished" and bool(today["text"]), "第 830 天 P0101 最该做：unfinished（有文案）")

    # ---------------------------------------------------------------- 8 未知 id
    print("\n— 8 未知 id —")
    check(mc.chain("P999999", 830, data=real) is None, "chain('P999999') → None（不抛栈）")
    rc, so, se = run([CLI, "--person", "P999999", "--day", "830"])
    check(rc == 1 and "没有这个人" in (so + se), "CLI rc=1 且给出原因（%s）" % (so + se).strip().splitlines()[:1])

    # ---------------------------------------------------------------- 9 只读（真实 + 临时副本）
    print("\n— 9 只读：sha256 不变 —")
    paths = [os.path.join(DATA, n) for n in ("people.json", "memory.json", "bonds.json")]
    before = [sha(p) for p in paths]
    mc.chain("P0101", 51, data=real)
    run([CLI, "--person", "P0101", "--day", "51", "--json"])
    run([CLI, "--person", "P0101"])
    check([sha(p) for p in paths] == before, "真实 people/memory/bonds 跑完 sha256 不变")

    tmp = tempfile.mkdtemp(prefix="memory-chain-")
    try:
        for p in paths:
            shutil.copy2(p, os.path.join(tmp, os.path.basename(p)))
        tpaths = [os.path.join(tmp, os.path.basename(p)) for p in paths]
        tbefore = [sha(p) for p in tpaths]
        rc, so, se = run([CLI, "--person", "P0101", "--day", "51", "--json", "--data-dir", tmp])
        tok = json.loads(so) if so.strip() else None
        check(rc == 0 and tok and tok["visible"][0]["day"] == 50,
              "临时副本里跑 CLI 同样出链（--data-dir）")
        check([sha(p) for p in tpaths] == tbefore, "临时副本跑完 sha256 不变（只在副本里读）")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # ---------------------------------------------------------------- 10 确定性 + 不改入参
    print("\n— 10 确定性 —")
    r1 = run([CLI, "--person", "P0101", "--day", "51", "--json"])
    r2 = run([CLI, "--person", "P0101", "--day", "51", "--json"])
    check(r1[0] == 0 and r1[1] == r2[1], "两次 --json 逐字节一致（%d 字节）" % len(r1[1]))
    snap = json.dumps(real, ensure_ascii=False, sort_keys=True)
    mc.chain("P0101", 51, data=real)
    check(json.dumps(real, ensure_ascii=False, sort_keys=True) == snap, "chain() 不修改入参 data")

    # ---------------------------------------------------------------- 11 visible 形态与排序
    print("\n— 11 visible 按天升序 —")
    d = synth([person("X6", span="全部")],
              [mem("MA", "X6", 12), mem("MB", "X6", 3, kind="given"), mem("MC", "X6", 12, kind="kept")], [])
    o = mc.chain("X6", 800, data=d)
    days = [m["day"] for m in o["visible"]]
    check(days == sorted(days) == [3, 12, 12], "按 day 升序（3,12,12）")
    check(all(set(m) == {"day", "kind", "text", "event_id"} for m in o["visible"]),
          "条目字段就是 day/kind/text/event_id")

    # ---------------------------------------------------------------- 12 人读输出五段 ≤6 行
    print("\n— 12 人读输出 —")
    rc, so, se = run([CLI, "--person", "P0101", "--day", "51"])
    blocks = [b for b in so.strip().split("\n\n") if b.strip()]
    sizes = [len(b.splitlines()) for b in blocks]
    heads = [b.splitlines()[0] for b in blocks]
    check(rc == 0 and len(blocks) == 5, "五段齐全（%d 段）" % len(blocks))
    check(max(sizes) <= 6, "每段 ≤6 行：%s" % sizes)
    check(any("记忆链" in h for h in heads) and any("认不出的" in h for h in heads)
          and any(h.startswith("关系") for h in heads) and any("今天最该做" in h for h in heads),
          "段名：身份 / 记忆链 / 认不出的 / 关系 / 今天最该做")

    print("\n" + ("✓ 全部通过" if ok else "✗ 有失败项"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
