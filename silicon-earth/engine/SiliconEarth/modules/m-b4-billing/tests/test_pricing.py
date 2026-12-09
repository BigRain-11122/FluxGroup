# -*- coding: utf-8 -*-
"""定价分界验收（FREE-vs-CHARGED v0.1）：看免费、动收费，写成机器可查的一条线

  A 规则可读：pricing.json 三段齐全，边界原句逐字对上
  B free 清单逐个遍历：全部判 free、价=0、有 reason（不是抽样）
  C charged 清单逐个遍历：全部判 charged、价>0、unit=world-credit、计价方式合法
  D mechanical 是判据的机械表达：与 free/charged 双向一致（动作集与 kind 都对）
  E 未登记动作：kind=unknown、默认 free、打标、传什么怪值都不崩
  F check_ledger：正常账本 0 违例；空账本 0 违例；人为塞一条 free 成交 → 必须报违例；
    塞 unknown 成交不误报；amount=0 的 free 条目不算误收
  G 三条红线：DOMAINS.md 原句在、pricing 的禁止项覆盖三类、charged 里没有红线类收费
  H 确定性与价目对齐：两次读同一文件一致；buy_goods 示例价=seed 里的真实单价
  I CLI：audit rc=0；check 干净 rc=0 / 有违例 rc=1
rc=0 全过 / 1 失败。
"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
MOD = os.path.join(ROOT, "modules", "m-b4-billing")
PRICING = os.path.join(MOD, "data", "pricing.json")
SEED = os.path.join(MOD, "data", "seed.json")
DOMAINS = os.path.join(ROOT, "DOMAINS.md")
SAMPLE = os.path.join(MOD, "samples", "orders", "o0001-resident-buy.json")
ok = True


def check(cond, msg):
    global ok
    print(("PASS  " if cond else "FAIL  ") + msg)
    ok = ok and cond


def jload(p):
    with open(p, encoding="utf-8-sig") as f:
        return json.load(f)


def load_mod(name, filename):
    """从模块 src 里按文件名加载（不靠 sys.path，避免和别的模块重名）。"""
    spec = importlib.util.spec_from_file_location(name, os.path.join(MOD, "src", filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


pricing = load_mod("b4_pricing", "pricing.py")
ledger = load_mod("b4_ledger", "ledger.py")
rules = pricing.load_rules()

# ---------------------------------------------------------------- A 规则可读
check(isinstance(rules.get("free"), dict) and len(rules["free"]) >= 5,
      "pricing.json 可解析：free %d 条" % len(rules.get("free") or {}))
check(isinstance(rules.get("charged"), dict) and len(rules["charged"]) >= 4,
      "pricing.json 可解析：charged %d 条" % len(rules.get("charged") or {}))
check(rules["boundary_rule"]["sentence"] == "看别人的世界免费；让世界为你保存/生成/持续占用资源才收费",
      "边界原句逐字对上：%s" % rules["boundary_rule"]["sentence"])
audit_problems = pricing.audit_rules(rules)
check(audit_problems == [], "规则自检 audit_rules 0 问题（%d 处）" % len(audit_problems))

# ---------------------------------------------------------------- B free 逐个遍历
free_fail = []
for name, spec in rules["free"].items():
    v = pricing.classify(name, rules)
    good = v["kind"] == "free" and v["price"] == 0 and bool(v["why"]) and bool((spec or {}).get("reason"))
    check(good, "free 动作 %-18s → kind=%s price=%s" % (name, v["kind"], v["price"]))
    if not good:
        free_fail.append(name)
check(not free_fail, "free 清单 %d 条全部判 free（未过：%s）" % (len(rules["free"]), free_fail or "无"))

# ---------------------------------------------------------------- C charged 逐个遍历
for name, spec in rules["charged"].items():
    v = pricing.classify(name, rules)
    good = (v["kind"] == "charged" and int(v["price"]) > 0
            and spec.get("unit") == "world-credit"
            and spec.get("pricing") in ("fixed", "per_unit", "per_day")
            and int(spec.get("example_price") or 0) == v["price"])
    check(good, "charged 动作 %-16s → price=%d %s（%s）"
          % (name, v["price"], v.get("unit"), spec.get("pricing")))

bad_zero = [n for n, s in rules["charged"].items() if int((s or {}).get("example_price") or 0) <= 0]
check(not bad_zero, "charged 动作全部带价且价>0（0 价项：%s）" % (bad_zero or "无"))

# ---------------------------------------------------------------- D mechanical 双向一致
mech = rules["boundary_rule"].get("mechanical") or {}
check(set(mech) == set(rules["free"]) | set(rules["charged"]),
      "mechanical 与 free/charged 动作集一致（%d 条）" % len(mech))
mismatch = [n for n, k in mech.items() if pricing.classify(n, rules)["kind"] != k]
check(not mismatch, "mechanical 每条都与分类结果一致（不一致：%s）" % (mismatch or "无"))
check(all(mech.get(n) == "free" for n in rules["free"]) and all(mech.get(n) == "charged" for n in rules["charged"]),
      "mechanical 把 free/charged 两类都标对（不是只写自然语言）")

# ---------------------------------------------------------------- E 未登记动作
uv = pricing.classify("teleport_to_moon", rules)
check(uv["kind"] == "unknown" and uv["price"] == 0 and uv["chargeable"] is False
      and uv.get("flagged") is True and uv.get("default") == "free",
      "未登记动作 → unknown · 默认 free · 打标（kind=%s/default=%s/flagged=%s）"
      % (uv["kind"], uv.get("default"), uv.get("flagged")))

weird_ok = True
for weird in (None, "", 42, {"a": 1}, ["x"]):
    try:
        v = pricing.classify(weird, rules)
        weird_ok = weird_ok and v["kind"] == "unknown"
    except Exception as exc:                                    # noqa: BLE001
        weird_ok = False
        print("      classify(%r) 崩了：%s" % (weird, exc))
check(weird_ok, "怪值（None/空串/数字/字典/列表）一律 unknown，不抛异常")

# ---------------------------------------------------------------- F check_ledger
seed = jload(SEED)
state = ledger.init_state(seed, 1)
order = jload(SAMPLE)
state, settle = ledger.place_order(state, order, seed)
check(settle["status"] == "fulfilled" and len(state["entries"]) == 1,
      "正常账本样本：%s 成交（total=%d，明细 %d 条）"
      % (settle["order_id"], settle["total"], len(state["entries"])))
check(pricing.check_ledger(state, rules) == [], "正常账本 0 违例（买货按 buy_goods 收费，不误报）")
check(pricing.check_ledger(ledger.init_state(seed, 1), rules) == [], "空账本 0 违例")

bad = json.loads(json.dumps(state))
bad["entries"].append({"id": "L9001", "day": 1, "order_id": "O9001", "shop_id": "S01", "sku": "wrench",
                       "qty": 1, "unit_price": 12, "amount": 12, "actor_kind": "resident",
                       "actor_id": "P0101", "action": "view_memory_chain"})
viol = pricing.check_ledger(bad, rules)
check(len(viol) == 1 and viol[0]["action"] == "view_memory_chain" and viol[0]["entry_id"] == "L9001"
      and viol[0]["amount"] == 12,
      "人为塞一条 free 动作成交（看记忆链 12 credit）→ 必须报 1 条违例")

unknown = json.loads(json.dumps(state))
unknown["entries"].append({"id": "L9002", "day": 1, "order_id": "O9002", "shop_id": "S01",
                           "qty": 1, "unit_price": 5, "amount": 5, "action": "mystery_ritual"})
check(pricing.check_ledger(unknown, rules) == [],
      "unknown 动作成交不报违例（宁可少收，不可误收；但 classify 会打标）")

zero = json.loads(json.dumps(state))
zero["entries"].append({"id": "L9003", "day": 1, "order_id": "O9003", "shop_id": "S01",
                        "qty": 0, "unit_price": 0, "amount": 0, "action": "view_resident"})
check(pricing.check_ledger(zero, rules) == [], "free 动作 amount=0 不算误收（没扣钱就不报）")

# ---------------------------------------------------------------- G 三条红线
domains = open(DOMAINS, encoding="utf-8-sig").read()
check(all(x in domains for x in ("禁炒地", "禁包装溢价叙事", "共治权永不出售")),
      "DOMAINS.md §四 三条红线原句都在")
check(all(k in (rules.get("red_lines") or {})
          for k in ("no_land_sale", "no_packaging_premium", "no_governance_sale")),
      "pricing.json red_lines 覆盖三条红线（%d 条）" % len(rules.get("red_lines") or {}))

forbidden = rules.get("forbidden_actions") or {}
check({"sell_land", "sell_governance", "sell_progress"} <= set(forbidden),
      "禁止项显式含卖地/卖共治权/卖关卡三类")
check(not (set(forbidden) & set(rules["charged"])), "禁止项没有一条出现在 charged 里")

banned_words = ("炒地", "卖地", "共治", "关卡", "溢价", "治理权")
leaks = []
for name, spec in rules["charged"].items():
    text = json.dumps({k: (spec or {}).get(k) for k in ("label", "why", "example")}, ensure_ascii=False)
    hit = [w for w in banned_words if w in text]
    if hit:
        leaks.append("%s:%s" % (name, "/".join(hit)))
check(not leaks, "charged 条目没有红线类收费话术（串味：%s）" % (leaks or "无"))

# ---------------------------------------------------------------- H 确定性 / 价目对齐
a = json.dumps(pricing.load_rules(), ensure_ascii=False, sort_keys=True)
b = json.dumps(pricing.load_rules(), ensure_ascii=False, sort_keys=True)
check(a == b, "两次读同一 pricing.json 结果一致（确定性）")
check(pricing.classify("view_resident", pricing.load_rules())
      == pricing.classify("view_resident", pricing.load_rules()), "同一动作两次判定一致")

check(int(rules["charged"]["buy_goods"]["example_price"]) == int(seed["prices"]["wrench"]["unit_price"]),
      "buy_goods 示例价与 seed 真实单价对齐（wrench=%d）" % seed["prices"]["wrench"]["unit_price"])

# ---------------------------------------------------------------- I CLI
tmp = tempfile.mkdtemp(prefix="pricing-")
clean_path = os.path.join(tmp, "clean.json")
bad_path = os.path.join(tmp, "bad.json")
json.dump(state, open(clean_path, "w", encoding="utf-8"), ensure_ascii=False)
json.dump(bad, open(bad_path, "w", encoding="utf-8"), ensure_ascii=False)
CLI = os.path.join(MOD, "src", "pricing.py")


def run(*args):
    p = subprocess.run([sys.executable, CLI] + list(args), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


rc, out = run("audit")
check(rc == 0 and "自检通过" in out, "CLI audit rc=0（%s）" % out.strip().splitlines()[-1][:50])
rc, out = run("check", "--state", clean_path)
check(rc == 0 and "无误收" in out, "CLI check 正常账本 rc=0")
rc, out = run("check", "--state", bad_path)
check(rc == 1 and "view_memory_chain" in out, "CLI check 有违例 rc=1（抓出看记忆链被收费）")
rc, out = run("classify", "walk_street")
try:
    v = json.loads(out.strip().splitlines()[-1])
except Exception:                                               # noqa: BLE001
    v = {}
check(rc == 0 and v.get("kind") == "free", "CLI classify walk_street → free")

for p in (clean_path, bad_path):
    try:
        os.remove(p)
    except OSError:
        pass
os.rmdir(tmp)

print("\n结论：" + ("全部通过" if ok else "有失败"))
sys.exit(0 if ok else 1)
