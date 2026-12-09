# -*- coding: utf-8 -*-
"""B26 第 2 步验收：订单唯一入口（居民决定 / 真人操作 → 同一个 place → 同一本账）

在临时副本里跑（不碰仓里的 data/ledger-state.json），每项断言都落在账实上：
  A 居民 from_intent 成功下单：扣库存、加店铺收入、减钱包；同一 request_id 不二次扣
  B 居民没钱 / 没货：返回 None + 理由串（不抛异常、不落账）
  C 真人无授权：UNAUTHORIZED 且账本一个字节不动
  D 真人带授权：成交，且与居民走同一个 place()（monkeypatch 断言调用）
  E 跨日单：DAY_MISMATCH
  F 订单不写 events.jsonl（文件字节数前后不变）
  G 跑完 ledger.verify_state 四条不变量全过
rc=0 全过 / 1 失败。
"""
import hashlib
import importlib.util
import json
import os
import shutil
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
MOD = os.path.join(ROOT, "modules", "m-b4-billing")
EVENTS = os.path.join(ROOT, "modules", "m-w2-clock", "data", "events.jsonl")
ok = True


def check(cond, msg):
    global ok
    print(("PASS  " if cond else "FAIL  ") + msg)
    ok = ok and cond


def fresh(tmp):
    dst = os.path.join(tmp, "m-b4-billing")
    shutil.copytree(MOD, dst, ignore=shutil.ignore_patterns("__pycache__", "ledger-state.json", "billing.lock", "*.tmp"))
    return dst


def load_entry(moddir):
    """从副本里导入 entry（连带它 import 的 ledger 也是副本那一个，路径不串仓）。"""
    src = os.path.join(moddir, "src")
    if src not in sys.path:
        sys.path.insert(0, src)
    for name in ("ledger", "b4_entry"):
        sys.modules.pop(name, None)
    spec = importlib.util.spec_from_file_location("b4_entry", os.path.join(src, "entry.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def init(mod, day=1):
    e = load_entry(mod)
    e.ledger.dump(e.ledger.STATE, e.ledger.init_state(e.ledger.load(e.ledger.SEED), day))
    return e


def state(e):
    return e.ledger.load(e.ledger.STATE)


def digest(p):
    if not os.path.exists(p):
        return "absent"
    with open(p, "rb") as f:
        b = f.read()
    return hashlib.sha256(b).hexdigest() + ":%d" % len(b)


def snapshot(p):
    return digest(p)


# ---------------------------------------------------------------- 0 环境
repo_state = os.path.join(MOD, "data", "ledger-state.json")
real_before = snapshot(repo_state)
events_before = snapshot(EVENTS)

tmp = tempfile.mkdtemp(prefix="b4entry-")
mod = fresh(tmp)
e = init(mod)
s = state(e)
check(s["day"] == 1 and s["wallets"]["P0101"] == 100 and s["shops"]["S01"]["stock"]["lamp-bulb"] == 10,
      "副本账本：第 1 天 · P0101 钱包 100 · S01 灯泡 10（真实账本未参与）")

# ---------------------------------------------------------------- A 居民决定 → 下单
person = {"id": "P0101", "called": "定规矩的", "role": "写协议，也负责解释协议",
          "intent": "recharge", "unfinished": "想把自己写的第一版协议收回来"}
rid1 = "req-resident-recharge-0001"
order = e.from_intent(person, "S01", 1, rid1)
check(order is not None and order["id"] == "O0001" and order["actor"] == {"kind": "resident", "id": "P0101"},
      "居民 from_intent 下单成功：单号续号 O0001，身份 resident:P0101")
r1 = order["settlement"]
check(r1["status"] == "fulfilled" and r1["total"] == 10 and r1["currency"] == "world-credit",
      "结算 JSON：fulfilled · total=10 world-credit（意图=换点算力 → lamp-bulb×2）")
check([x["sku"] for x in order["lines"]] == ["lamp-bulb"] and order["lines"][0]["qty"] in (1, 2),
      "采购明细取自意图（lamp-bulb，数量 1–2）")
s = state(e)
check(s["wallets"]["P0101"] == 90 and s["shops"]["S01"]["stock"]["lamp-bulb"] == 8
      and s["shops"]["S01"]["balance"] == 10 and len(s["entries"]) == 1,
      "成交后：钱包 100→90 · 灯泡库存 10→8 · 店铺收入 10 · 明细 1 条")

# 同一 request_id 再来：不二次扣、不产生第二张单
before_entries, before_orders = len(s["entries"]), len(s["orders"])
order2 = e.from_intent(person, "S01", 1, rid1)
s = state(e)
check(order2 is not None and order2["settlement"].get("replay") is True and order2["id"] == "O0001",
      "同一 request_id 重放 → 返回首次结果（O0001，replay=true）")
check(len(s["entries"]) == before_entries and len(s["orders"]) == before_orders
      and s["wallets"]["P0101"] == 90 and s["shops"]["S01"]["stock"]["lamp-bulb"] == 8,
      "重放不二次扣：明细/订单数不变，钱包与库存都不动")

# ---------------------------------------------------------------- B 没钱 / 没货 → 不下单，有理由
s = state(e)
n_entries, n_orders = len(s["entries"]), len(s["orders"])
skip = e.from_intent({"id": "P0109", "intent": "找点活干"}, "S02", 1, "req-resident-broke-0001")
check(skip is None and e.from_intent.last_reason and "买不起" in e.from_intent.last_reason,
      "居民没钱（钱包 0）→ None + 理由串（%r），不抛异常" % (e.from_intent.last_reason or "")[:48])
s = state(e)
check(len(s["entries"]) == n_entries and len(s["orders"]) == n_orders and "P0109" not in s["wallets"],
      "没钱跳过不落账：无新单、无明细、不凭空开钱包")

s["shops"]["S02"]["stock"]["toolbox"] = 0
e.ledger.dump(e.ledger.STATE, s)
n_entries = len(state(e)["entries"])
skip2 = e.from_intent({"id": "P0102", "intent": "找点活干"}, "S02", 1, "req-resident-empty-0001")
check(skip2 is None and "没有他要的东西" in (e.from_intent.last_reason or ""),
      "本店无货（toolbox 库存 0）→ None + 理由串（%r）" % (e.from_intent.last_reason or "")[:48])
check(len(state(e)["entries"]) == n_entries, "无货跳过不落账：明细数不变")
check(e.from_intent({"id": "P0101", "intent": "recharge"}, "S99", 1, "req-resident-noshop-01") is None
      and "没有这家店" in (e.from_intent.last_reason or ""),
      "店铺不存在 → None + 理由串（不抛异常）")

# ---------------------------------------------------------------- C 真人无授权 → 拒绝，账本不动
before = snapshot(e.ledger.STATE)
noauth = e.from_player("player-01", "S01", [{"sku": "wrench", "qty": 1}], "req-player-noauth-0001", 1, None)
check(noauth["status"] == "refused" and noauth["reason"]["code"] == "UNAUTHORIZED" and noauth["total"] == 0,
      "真人无授权 → refused / UNAUTHORIZED")
check(snapshot(e.ledger.STATE) == before, "无授权不落账：ledger-state.json 字节级未变")

# ---------------------------------------------------------------- D 真人带授权 → 与居民同一 place
auth = {"kind": "delegate", "ref": "chat-2026-12-05-01"}
settle = e.from_player("player-01", "S01", [{"sku": "wrench", "qty": 1}], "req-player-auth-0001", 1, auth)
s = state(e)
check(settle["status"] == "fulfilled" and settle["total"] == 12 and settle["actor"] == {"kind": "player", "id": "player-01"},
      "真人带授权成交：wrench×1=12（player-01）")
check(s["wallets"]["player-01"] == 88 and s["shops"]["S01"]["stock"]["wrench"] == 2,
      "真人成交同样扣钱包与库存（88 / wrench 2）")

# monkeypatch：两个入口必须都调 entry.place（同一条结算路径）
real_place = e.place
calls = []


def spy(actor, shop_id, lines, request_id, day, authorization=None):
    calls.append((actor.get("kind") if isinstance(actor, dict) else actor,
                  authorization.get("kind") if isinstance(authorization, dict) else authorization))
    return real_place(actor, shop_id, lines, request_id, day, authorization)


e.place = spy
e.from_intent({"id": "P0101", "intent": "换点算力"}, "S01", 1, "req-spy-resident-0001")
e.from_player("player-01", "S01", [{"sku": "lamp-bulb", "qty": 1}], "req-spy-player-0001", 1, auth)
e.place = real_place
check([c[0] for c in calls] == ["resident", "player"] and calls[0][1] is None and calls[1][1] == "delegate",
      "居民与真人走同一个 place()（monkeypatch 记录：resident / player 各一次）")

# ---------------------------------------------------------------- E 跨日单
s = state(e)
wallet_before = s["wallets"]["P0101"]
cross = e.place({"kind": "resident", "id": "P0101"}, "S01", [{"sku": "wrench", "qty": 1}],
                "req-crossday-0001", 2)
check(cross["status"] == "refused" and cross["reason"]["code"] == "DAY_MISMATCH",
      "跨日单（day=2 vs 账本日 1）→ DAY_MISMATCH")
check(state(e)["wallets"]["P0101"] == wallet_before, "跨日被拒不扣钱")

# ---------------------------------------------------------------- F/G 事件流 + 不变量
check(snapshot(EVENTS) == events_before,
      "订单不写 events.jsonl（世界事件流 %s 前后一致）" % ("absent" if events_before == "absent" else events_before.split(":")[1] + "B"))
check(not os.path.exists(os.path.join(mod, "data", "events.jsonl")), "副本里没有生成 events.jsonl")

problems = e.ledger.verify_state(state(e))
check(problems == [] and e.verify() == [], "verify_state 四条不变量全过（%d 处问题）" % len(problems))

s = state(e)
ids = [int(o[1:]) for o in s["orders"] if o.startswith("O")]
check(len(ids) == len(set(ids)) and max(ids) >= 5 and all(i >= 1 for i in ids),
      "单号连续不重复（O0001–O%04d）" % max(ids))

# 结算只含契约字段（不夹带价格、不夹带内部字段）
schema = json.load(open(os.path.join(ROOT, "CONTRACTS", "order.schema.json"), encoding="utf-8-sig"))
allowed = set(schema["definitions"]["settlement"]["properties"])
bad = [k for k in state(e)["orders"].values() if set(k) - allowed]
check(not bad, "结算记录只含契约定义字段（越界 %d 条）" % len(bad))

# ---------------------------------------------------------------- 真实账本未被动过
check(snapshot(repo_state) == real_before, "仓里的 data/ledger-state.json 未被测试写过（%s）" % real_before.split(":")[0][:8])

shutil.rmtree(tmp, ignore_errors=True)
print("\n结论：" + ("全部通过" if ok else "有失败"))
sys.exit(0 if ok else 1)
