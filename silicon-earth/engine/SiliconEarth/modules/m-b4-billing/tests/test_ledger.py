# -*- coding: utf-8 -*-
"""ORDER-SETTLE v0.1 验收：世界内订单结算的四条不变量（契约=CONTRACTS/order.schema.json draft）

在临时副本里跑真实 CLI（不碰仓里的 data/ledger-state.json）：
  A 顺序样本：成交/缺货/越权/余额不足/幂等重放/跨日/夹带价格，逐条断言结果码与账实
  B 幂等跨进程：同一 request_id 由两个独立进程提交，库存与钱包只动一次
  C 负控：手改账本（库存转负、钱包加钱、拒绝单凭空生出明细）→ verify 必须红
  D 契约对齐：样本订单与结算只含契约定义的字段；契约文件本身可解析且声明 draft
rc=0 全过 / 1 失败。
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
MOD = os.path.join(ROOT, "modules", "m-b4-billing")
SCHEMA = os.path.join(ROOT, "CONTRACTS", "order.schema.json")
ok = True


def check(cond, msg):
    global ok
    print(("PASS  " if cond else "FAIL  ") + msg)
    ok = ok and cond


def jload(p):
    with open(p, encoding="utf-8-sig") as f:
        return json.load(f)


def fresh(tmp):
    dst = os.path.join(tmp, "m-b4-billing")
    shutil.copytree(MOD, dst, ignore=shutil.ignore_patterns("__pycache__", "ledger-state.json", "billing.lock", "*.tmp"))
    shutil.copy(SCHEMA, os.path.join(tmp, "order.schema.json"))
    return dst


def run(mod, *args):
    p = subprocess.run([sys.executable, "billing.py"] + list(args), cwd=mod, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def order(mod, name):
    rc, out = run(mod, "order", "--file", os.path.join("samples", "orders", name))
    line = [x for x in out.strip().splitlines() if x.strip().startswith("{")]
    return rc, (json.loads(line[-1]) if line else None), out.strip()


def state(mod):
    return jload(os.path.join(mod, "data", "ledger-state.json"))


tmp = tempfile.mkdtemp(prefix="billing-")
mod = fresh(tmp)
rc, out = run(mod, "init", "--day", "1")
check(rc == 0, "账本初始化 rc=0（" + out.strip()[:60] + "）")
s0 = state(mod)
check(s0["day"] == 1 and s0["wallets"]["P0101"] == 100 and s0["shops"]["S01"]["stock"]["wrench"] == 3, "期初：日=1 · 钱包 100 · wrench 库存 3")

# A 顺序样本
rc, r1, raw = order(mod, "o0001-resident-buy.json")
check(rc == 0 and r1 and r1["status"] == "fulfilled" and r1["total"] == 24, "居民下单成交：wrench×2=24（" + raw[:60] + "）")
s = state(mod)
check(s["shops"]["S01"]["stock"]["wrench"] == 1 and s["wallets"]["P0101"] == 76, "成交后库存 1 / 钱包 76")
check(s["shops"]["S01"]["balance"] == 24 and len(s["entries"]) == 1, "店铺收入 24 · 明细 1 条")

rc, r2, _ = order(mod, "o0002-player-authorized.json")
check(rc == 0 and r2 and r2["status"] == "fulfilled" and r2["total"] == 15, "真人带授权成交：lamp-bulb×3=15")

rc, r3, _ = order(mod, "o0003-out-of-stock.json")
check(rc == 3 and r3 and r3["status"] == "refused" and r3["reason"]["code"] == "OUT_OF_STOCK", "缺货拒绝且不部分成交（OUT_OF_STOCK）")
s = state(mod)
check(s["shops"]["S01"]["stock"]["cable-10m"] == 0 and s["wallets"]["P0101"] == 76, "拒绝不动库存与钱包")

rc, r4, _ = order(mod, "o0004-unauthorized.json")
check(rc == 3 and r4 and r4["reason"]["code"] == "UNAUTHORIZED", "未授权真人拒绝（UNAUTHORIZED）")

rc, r5, _ = order(mod, "o0005-no-funds.json")
check(rc == 3 and r5 and r5["reason"]["code"] == "INSUFFICIENT_FUNDS", "余额不足拒绝（INSUFFICIENT_FUNDS：工具箱 60 > 余额 50）")
check(state(mod)["wallets"]["P0102"] == 50 and state(mod)["shops"]["S02"]["stock"]["toolbox"] == 5, "余额不足不动库存与钱包")

before = len(state(mod)["entries"])
rc, r9, _ = order(mod, "o0009-replay-same-request.json")
check(rc == 0 and r9 and r9.get("replay") is True and r9["order_id"] == "O0001" and r9["total"] == 24,
      "同 request_id 重放 → 返回首次结果（O0001，replay=true）")
check(len(state(mod)["entries"]) == before and "O0009" not in state(mod)["orders"], "重放不新增明细、不产生新单（夹带的 lamp-bulb×5 不生效）")

rc, r10, _ = order(mod, "o0010-cross-day.json")
check(rc == 3 and r10 and r10["reason"]["code"] == "DAY_MISMATCH", "跨日单拒绝（DAY_MISMATCH）")

rc, r11, _ = order(mod, "o0011-smuggled-price.json")
check(rc == 3 and r11 and r11["reason"]["code"] == "BAD_ORDER" and "total" in r11["reason"]["message"], "订单夹带价格字段 → BAD_ORDER（不给篡改留口）")

rc, r3b, _ = order(mod, "o0003-out-of-stock.json")
check(rc == 3 and r3b and r3b["status"] == "refused" and r3b.get("replay") is True,
      "重放一条被拒的单 → 仍是同一条拒绝（replay=true，不许重试成成交）")

rc, out = run(mod, "verify")
check(rc == 0, "四条不变量机检全过（" + out.strip()[:70] + "）")

# B 幂等跨进程（独立进程各跑一次）
tmp2 = tempfile.mkdtemp(prefix="billing2-")
mod2 = fresh(tmp2)
run(mod2, "init", "--day", "1")
o = os.path.join(mod2, "samples", "orders", "o0001-resident-buy.json")
r_a = subprocess.run([sys.executable, "billing.py", "order", "--file", o], cwd=mod2, capture_output=True,
                     text=True, encoding="utf-8", errors="replace")
r_b = subprocess.run([sys.executable, "billing.py", "order", "--file", o], cwd=mod2, capture_output=True,
                     text=True, encoding="utf-8", errors="replace")
s2 = state(mod2)
check(s2["shops"]["S01"]["stock"]["wrench"] == 1 and s2["wallets"]["P0101"] == 76 and len(s2["entries"]) == 1,
      "两个独立进程提同一 request_id → 库存/钱包/明细都只动一次")
check('"replay": true' in (r_b.stdout or ""), "第二次进程输出 replay=true")

# C 负控：篡改账本必须被抓
bad = json.loads(json.dumps(s2))
bad["shops"]["S01"]["stock"]["cable-10m"] = -1
bad["wallets"]["P0101"] = bad["wallets"]["P0101"] + 10
bad["entries"].append({"id": "L9999", "day": 1, "order_id": "O0099", "shop_id": "S01", "sku": "wrench",
                       "qty": 1, "unit_price": 12, "amount": 12, "actor_kind": "resident", "actor_id": "P0101"})
with open(os.path.join(mod2, "data", "ledger-state.json"), "w", encoding="utf-8") as f:
    json.dump(bad, f, ensure_ascii=False, indent=2)
rc, out = run(mod2, "verify")
check(rc == 1 and "库存为负" in out and "钱包" in out and "不存在" in out, "负控：库存转负 / 钱包加钱 / 明细指向不存在的单 —— verify 全抓住")

# D 契约对齐
schema = jload(SCHEMA)
check(schema.get("status") == "draft" and {"actor", "order", "settlement"} <= set(schema["definitions"]), "契约文件可解析且声明 draft（actor/order/settlement 三段）")
allowed = set(schema["definitions"]["order"]["properties"])
bad_extra, negctl_ok = [], False
for name in sorted(os.listdir(os.path.join(MOD, "samples", "orders"))):
    if not name.endswith(".json"):
        continue
    d = jload(os.path.join(MOD, "samples", "orders", name))
    if name == "o0011-smuggled-price.json":
        negctl_ok = bool(set(d) - allowed)   # 负控样本：故意越界，用来验"夹带价格会被拒"
        continue
    if set(d) - allowed:
        bad_extra.append(name)
check(not bad_extra, "样本订单只含契约定义字段（越界文件：%s）" % (bad_extra or "无"))
check(negctl_ok, "负控样本 o0011 确实越界（含契约外字段 total）")
settle_keys = set(schema["definitions"]["settlement"]["properties"])
s3 = state(mod)
bad2 = [s["order_id"] for s in s3["orders"].values() if set(s) - settle_keys]
check(not bad2, "结算记录只含契约定义字段（越界单：%s）" % (bad2 or "无"))

shutil.rmtree(tmp, ignore_errors=True)
shutil.rmtree(tmp2, ignore_errors=True)
print("\n结论：" + ("全部通过" if ok else "有失败"))
sys.exit(0 if ok else 1)
