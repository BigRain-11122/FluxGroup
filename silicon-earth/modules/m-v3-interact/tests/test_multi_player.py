# -*- coding: utf-8 -*-
"""B37 verify · 多真人最小闭环：两名真人同区 → A 离开 → 居民代做 → A 回来对账

验的东西（16 项）：
  1 两名真人同区 check_in：present("R01", 5) = [P0101, P0102]
  2 在场记录字段齐全（player_id / region_id / last_day / status）
  3 presence.json 原子写 + 同日幂等：两次 check_in 后逐字节一致，且不留 .tmp
  4 A check_out 后 present() 只剩 B（A 状态 away）
  5 away 的 A 能 act_for 出单，回执写了 by_resident / order_id
  6 这一单真的落在玩家账上（actor=resident/P0101；钱包 100→90；lamp-bulb 10→8）
  7 同一天重复 act_for 同一玩家 → 不二次下单（replay=true，单数/明细数/回执行数都不变）
  8 present 的 B 不能 act_for（必须 away）→ None + 理由
  9 同区没有可代做居民 → None + 理由（R03 只有玩家自己）
 10 没登记过的玩家 → None + 理由（不抛栈）
 11 receipt 逐条：day / resident / order / 金额 / 剩余库存
 12 receipt 汇总与账本一致：总支出 = entries 里该玩家 actor 的 amount 之和；钱包余额一致
 13 receipt 空区间 → 空清单（不是报错）
 14 absence 期间 events.jsonl 一个字节都没动（订单是账，不是世界事件）
 15 delegate 不改 people.json / bonds.json（sha256 前后一致）
 16 确定性：同输入两次 receipt 逐字节一致

rc=0 全过 / 1 失败。跑法：python modules/m-v3-interact/tests/test_multi_player.py
所有写动作只发生在 tempfile 目录；真实世界数据只读。
"""
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, ".."))                 # modules/m-v3-interact
ROOT = os.path.abspath(os.path.join(MOD, "..", ".."))           # silicon-earth/
BILLING = os.path.join(ROOT, "modules", "m-b4-billing")
RESIDENT_DATA = os.path.join(ROOT, "modules", "m-p1-resident", "data")
EVENTS = os.path.join(ROOT, "modules", "m-w2-clock", "data", "events.jsonl")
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


def jload(p):
    with open(p, encoding="utf-8-sig") as f:
        return json.load(f)


def jl(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f.read().splitlines() if x.strip()]


def person(pid, rid, **extra):
    p = {"id": pid, "called": "测试" + pid[len(pid) - 4:], "region_id": rid, "power": "协议方",
         "org": "测试组织", "role": "测试 · 值守", "memory_span": "三年",
         "unfinished": "把这件事做完", "needs": ["算力", "温度"]}
    p.update(extra)
    return p


def main():
    global ok
    presence_mod = load("presence", os.path.join("modules", "m-v3-interact", "src", "presence.py"))
    delegate = load("delegate", os.path.join("modules", "m-p1-resident", "src", "delegate.py"))
    receipt_mod = load("receipt", os.path.join("modules", "m-v3-interact", "src", "receipt.py"))

    tmp = tempfile.mkdtemp(prefix="multiplayer-")
    try:
        # ---- 隔离账本：m-b4-billing 的临时副本，用它的 seed 起账（第 5 天）
        bill = os.path.join(tmp, "m-b4-billing")
        shutil.copytree(BILLING, bill, ignore=shutil.ignore_patterns(
            "__pycache__", "ledger-state.json", "billing.lock", "*.tmp"))
        p = subprocess.run([sys.executable, "billing.py", "init", "--day", "5"], cwd=bill,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        check(p.returncode == 0, "账本从 seed 起账（第 5 天）：" + (p.stdout or p.stderr).strip()[:60])
        ledger_state = os.path.join(bill, "data", "ledger-state.json")

        # ---- 居民户籍（临时副本，用来证明 delegate 只读）
        people_path = os.path.join(tmp, "people.json")
        people = [
            person("P0101", "R01"),
            person("P0102", "R01", unfinished_progress=2),
            person("P0103", "R01", needs=[]),
            person("P0201", "R02"),
            person("P0301", "R03"),          # R03 只有他一个人：没有可代做的居民
        ]
        with open(people_path, "w", encoding="utf-8") as f:
            json.dump({"people": people}, f, ensure_ascii=False, indent=2)
        world = {"people": people, "memory": [], "bonds": [], "events": [], "regions": {},
                 "profiles": {"profiles": {}, "default": {}}, "intents": []}

        presence_path = os.path.join(tmp, "presence.json")
        delegations_path = os.path.join(tmp, "delegations.jsonl")
        real_people = os.path.join(RESIDENT_DATA, "people.json")
        real_bonds = os.path.join(RESIDENT_DATA, "bonds.json")
        sha_before = (sha(real_people), sha(real_bonds), sha(people_path))
        events_before = (os.path.getsize(EVENTS), sha(EVENTS))

        # ---------------------------------------------------------------- 1–3 在场登记
        print("\n— 1–3 两名真人同区 check_in —")
        presence_mod.check_in("P0101", "R01", 5, presence_path)
        presence_mod.check_in("P0102", "R01", 5, presence_path)
        got = presence_mod.present("R01", 5, presence_path)
        check(got == ["P0101", "P0102"], "同区两人都在场：present('R01',5) = %s" % got)
        rec = presence_mod.get("P0101", presence_path)
        check(rec is not None and rec["player_id"] == "P0101" and rec["region_id"] == "R01"
              and rec["last_day"] == 5 and rec["status"] == "present",
              "在场记录字段齐全：%s" % json.dumps(rec, ensure_ascii=False))
        raw1 = open(presence_path, "rb").read()
        presence_mod.check_in("P0101", "R01", 5, presence_path)
        raw2 = open(presence_path, "rb").read()
        check(raw1 == raw2 and not os.path.exists(presence_path + ".tmp"),
              "同日两次 check_in 逐字节一致（%d 字节，无 .tmp 残留）—— 原子写 + 幂等" % len(raw2))

        # ---------------------------------------------------------------- 4 A 离开
        print("\n— 4 A check_out —")
        out = presence_mod.check_out("P0101", 5, presence_path)
        got = presence_mod.present("R01", 5, presence_path)
        check(out and out["status"] == "away" and got == ["P0102"],
              "A 离场后 present() 只剩 B：%s（A=%s）" % (got, out["status"]))

        # ---------------------------------------------------------------- 5–6 居民代做
        print("\n— 5–6 away 的 A 由同区居民代做 —")
        rec1 = delegate.act_for("P0101", 5, "S01", presence_path, delegations_path,
                                billing_dir=bill, people=people, world=world)
        check(rec1 is not None and rec1["order_id"] and rec1["by_resident"] == "P0102",
              "代做出单：单号 %s · 由 %s 代做 · 动作 %s"
              % (rec1 and rec1["order_id"], rec1 and rec1["by_resident"], rec1 and rec1["action"]))
        check(rec1 and rec1["settlement"]["status"] == "fulfilled" and rec1["settlement"]["total"] == 10,
              "结算成交：lamp-bulb×2 = 10 world-credit（意图=unfinished）")
        st = jload(ledger_state)
        entries = st["entries"]
        check(len(st["orders"]) == 1 and len(entries) == 1
              and entries[0]["actor_kind"] == "resident" and entries[0]["actor_id"] == "P0101",
              "单子挂在玩家账上（actor=resident/P0101，不是代做居民 P0102）")
        check(st["wallets"]["P0101"] == 90 and st["shops"]["S01"]["stock"]["lamp-bulb"] == 8,
              "钱与货都对得上：钱包 100→%d · lamp-bulb 10→%d"
              % (st["wallets"]["P0101"], st["shops"]["S01"]["stock"]["lamp-bulb"]))
        check(len(jl(delegations_path)) == 1, "回执写了一条（delegations.jsonl 1 行）")

        # ---------------------------------------------------------------- 7 幂等
        print("\n— 7 同一天重复 act_for → 不二次下单 —")
        rec2 = delegate.act_for("P0101", 5, "S01", presence_path, delegations_path,
                                billing_dir=bill, people=people, world=world)
        st2 = jload(ledger_state)
        check(rec2 and rec2.get("replay") is True and rec2["order_id"] == rec1["order_id"],
              "第二次直接返回原回执（replay=true · %s）" % (rec2 and rec2["order_id"]))
        check(len(st2["orders"]) == 1 and len(st2["entries"]) == 1 and len(jl(delegations_path)) == 1,
              "账本单数 1 / 明细 1 / 回执 1 行——都没长")

        # ---------------------------------------------------------------- 8–10 不该代做的三种
        print("\n— 8–10 不该代做的时候 —")
        r = delegate.act_for("P0102", 5, "S01", presence_path, delegations_path,
                             billing_dir=bill, people=people, world=world)
        check(r is None and "在场" in (delegate.act_for.last_reason or ""),
              "present 的 B 不能代做：%s" % delegate.act_for.last_reason)
        presence_mod.check_in("P0301", "R03", 5, presence_path)
        presence_mod.check_out("P0301", 5, presence_path)
        r = delegate.act_for("P0301", 5, "S01", presence_path, delegations_path,
                             billing_dir=bill, people=people, world=world)
        check(r is None and "没有可代做" in (delegate.act_for.last_reason or ""),
              "同区没有可代做居民 → None：%s" % delegate.act_for.last_reason)
        r = delegate.act_for("P0999", 5, "S01", presence_path, delegations_path,
                             billing_dir=bill, people=people, world=world)
        check(r is None and "没有在场登记" in (delegate.act_for.last_reason or ""),
              "没登记过的玩家 → None：%s" % delegate.act_for.last_reason)

        # ---------------------------------------------------------------- 11–13 回来对账
        print("\n— 11–13 回来对账 —")
        rep = receipt_mod.receipt("P0101", 5, 9, delegations_path, bill)
        it = rep["items"][0] if rep["items"] else {}
        check(len(rep["items"]) == 1 and it.get("day") == 5 and it.get("resident") == "P0102"
              and it.get("order_id") == rec1["order_id"] and it.get("amount") == 10,
              "逐条：第 %s 天 · %s 代做 · %s · %s world-credit"
              % (it.get("day"), it.get("resident"), it.get("order_id"), it.get("amount")))
        check(it.get("remaining_stock", {}).get("lamp-bulb") == 8,
              "逐条带剩余库存：lamp-bulb 现存 %s" % it.get("remaining_stock", {}).get("lamp-bulb"))
        by_actor = sum(int(e["amount"]) for e in st2["entries"] if e["actor_id"] == "P0101")
        check(rep["summary"]["count"] == 1 and rep["summary"]["total_spent"] == by_actor == 10
              and rep["summary"]["wallet_balance"] == st2["wallets"]["P0101"],
              "汇总与账本一致：%d 笔 / 总支出 %d = entries 该玩家合计 %d / 钱包 %d"
              % (rep["summary"]["count"], rep["summary"]["total_spent"], by_actor,
                 rep["summary"]["wallet_balance"]))
        empty = receipt_mod.receipt("P0101", 10, 20, delegations_path, bill)
        none_rep = receipt_mod.receipt("P0201", 5, 9, delegations_path, bill)
        check(empty["items"] == [] and empty["summary"]["count"] == 0
              and none_rep["items"] == [] and none_rep["summary"]["total_spent"] == 0,
              "空区间 / 没记录的人 → 空清单（不是报错）")

        # ---------------------------------------------------------------- 14–16 边界
        print("\n— 14–16 边界 —")
        events_after = (os.path.getsize(EVENTS), sha(EVENTS))
        check(events_after == events_before,
              "absence 期间 events.jsonl 一个字节没动（%d 字节）" % events_after[0])
        sha_after = (sha(real_people), sha(real_bonds), sha(people_path))
        check(sha_after == sha_before, "delegate 只读：people.json / bonds.json sha256 前后一致")
        j1 = json.dumps(receipt_mod.receipt("P0101", 5, 9, delegations_path, bill),
                        ensure_ascii=False, sort_keys=True)
        j2 = json.dumps(receipt_mod.receipt("P0101", 5, 9, delegations_path, bill),
                        ensure_ascii=False, sort_keys=True)
        check(j1 == j2, "同输入两次 receipt 逐字节一致（%d 字节）" % len(j1))

        # 人读输出（贴进交付）
        print("\n" + "-" * 72)
        print(receipt_mod.render(rep))
        print("-" * 72)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("\n" + ("✓ 全部通过" if ok else "✗ 有失败项"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
