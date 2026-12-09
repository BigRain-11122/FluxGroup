# -*- coding: utf-8 -*-
"""S5 第一步验收 · 机会与回执的只读导出（m-f2-service）。

判据：
  1. 契约：day / generated_at / regions / receipts 四键；九区每区不断档；每条机会八字段齐、id 稳定且唯一
  2. 确定性：同一天同输入两次导出，除 generated_at 外逐字节相同
  3. 回执：只收今天（day == 今天）的行，字段裁到契约；文件不在 = 空列表；坏行跳过
  4. 只读：导出前后世界数据文件逐字节不变、data/ 目录不多出文件
  5. 闸：不合格视图（少区/空区/id 重复/缺字段）必须拒绝，不写半份
  6. CLI：python .../opportunities_view.py --out <临时路径> rc=0，落盘 JSON 可解析

rc=0 全过 / 1 失败。
"""
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SERVICE = os.path.abspath(os.path.join(HERE, ".."))
SE = os.path.abspath(os.path.join(SERVICE, "..", ".."))
SCRIPT = os.path.join(SERVICE, "src", "opportunities_view.py")
DATA = os.path.join(SE, "modules", "m-p1-resident", "data")
WATCHED = [
    os.path.join(DATA, "people.json"),
    os.path.join(DATA, "memory.json"),
    os.path.join(DATA, "bonds.json"),
    os.path.join(SE, "modules", "m-w2-clock", "data", "time.json"),
    os.path.join(SE, "modules", "m-w3-settle", "data", "state.json"),
]
ok = True


def check(cond, msg):
    global ok
    print(("PASS  " if cond else "FAIL  ") + msg)
    ok = ok and bool(cond)


def digest(path):
    if not os.path.exists(path):
        return None
    sha = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            sha.update(chunk)
    return sha.hexdigest()


spec = importlib.util.spec_from_file_location("opportunities_view", SCRIPT)
ov = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ov)

FIELDS = ("id", "kind", "person_id", "called", "what", "why", "effort", "consequence")
RECEIPT_FIELDS = ("request_id", "opportunity_id", "status", "person_id", "event_id")

# ───────────── 1 契约 ─────────────
before = {path: digest(path) for path in WATCHED}
listing_before = sorted(os.listdir(DATA)) if os.path.isdir(DATA) else []
op_module = ov.load_opportunities()
day = int(op_module.core.load(op_module.core.TIME, {"day": 0})["day"])
view = ov.build_view(day=day, generated_at="2026-12-04 00:00:00")

check(set(view) == {"day", "generated_at", "regions", "receipts"}, "契约四键齐全（%s）" % sorted(view))
check(view["day"] == day, "day 取世界时钟（%d）" % day)
check(isinstance(view["regions"], dict) and len(view["regions"]) == 9, "九区齐全（%s）" % sorted(view["regions"]))
counts = {rid: len(block["opportunities"]) for rid, block in view["regions"].items()}
check(all(n >= 1 for n in counts.values()), "每区至少一条机会（%s）" % counts)
total = sum(counts.values())
check(total >= 27, "机会总数 ≥ 27（%d）" % total)

flat = [x for block in view["regions"].values() for x in block["opportunities"]]
check(all(tuple(sorted(x)) == tuple(sorted(FIELDS)) for x in flat), "每条机会字段与契约一致")
check(all(x["why"] and all(isinstance(w, str) for w in x["why"]) for x in flat), "why 为非空理由码列表")
check(all(str(x["what"]).strip() and str(x["effort"]).strip() and str(x["consequence"]).strip() for x in flat),
      "what / effort / consequence 都非空")
ids = [x["id"] for x in flat]
check(all(i.startswith("opp-") and len(i) == 14 for i in ids), "机会 id 形如 opp-xxxxxxxxxx")
check(len(set(ids)) == len(ids), "机会 id 全局唯一（%d 条）" % len(ids))
check(all(x["kind"] for x in flat), "每条机会都有 kind（%s）" % sorted({x["kind"] for x in flat}))

# ───────────── 2 确定性 ─────────────
again = ov.build_view(day=day, generated_at="2026-12-04 00:00:00")
check(json.dumps(view, ensure_ascii=False, sort_keys=True) == json.dumps(again, ensure_ascii=False, sort_keys=True),
      "确定性：同输入两次逐字节相同")
stamped = ov.build_view(day=day, generated_at="2026-12-04 23:59:59")
check(json.dumps({k: v for k, v in stamped.items() if k != "generated_at"}, sort_keys=True, ensure_ascii=False)
      == json.dumps({k: v for k, v in view.items() if k != "generated_at"}, sort_keys=True, ensure_ascii=False),
      "确定性：只有 generated_at 可变")

# ───────────── 3 回执汇总 ─────────────
with tempfile.TemporaryDirectory() as tmp:
    receipts_path = os.path.join(tmp, "player-receipts.jsonl")
    rows = [
        {"request_id": "req-2", "opportunity_id": "opp-2", "day": day, "status": "accepted", "person_id": "P1", "event_id": "E2", "ts": "x"},
        {"request_id": "req-1", "opportunity_id": "opp-1", "day": day, "status": "rejected", "person_id": "P2", "reason": "invalid"},
        {"request_id": "req-9", "opportunity_id": "opp-9", "day": day - 1, "status": "accepted", "person_id": "P3", "event_id": "E9"},
        {"request_id": "req-3", "opportunity_id": "opp-3", "day": str(day), "status": "dry-run", "person_id": None, "event_id": None},
        "not an object",
    ]
    with open(receipts_path, "w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write((row if isinstance(row, str) else json.dumps(row, ensure_ascii=False)) + "\n")
        stream.write("{broken json\n")

    with_receipts = ov.build_view(day=day, receipts_path=receipts_path, generated_at="2026-12-04 00:00:00")
    got = with_receipts["receipts"]
    check([r["request_id"] for r in got] == ["req-1", "req-2", "req-3"], "只收今天、坏行跳过、按 request_id 排序（%s）"
          % [r["request_id"] for r in got])
    check(all(tuple(sorted(r)) == tuple(sorted(RECEIPT_FIELDS)) for r in got), "回执字段裁到契约（多余字段不导出）")
    check(got[0]["event_id"] is None and got[1]["event_id"] == "E2", "accepted 带 event_id，rejected 为空")

    missing = ov.build_view(day=day, receipts_path=os.path.join(tmp, "nope.jsonl"), generated_at="2026-12-04 00:00:00")
    check(missing["receipts"] == [], "回执文件不在 = 空列表（不是错误）")

    # ───────────── 5 闸：不合格视图必须拒绝 ─────────────
    kinds = op_module.KINDS

    def rejects(mutate, label):
        broken = json.loads(json.dumps(view))
        mutate(broken)
        try:
            ov.validate(broken, kinds)
        except ValueError:
            check(True, "闸拒绝：" + label)
        else:
            check(False, "闸放过：" + label)

    rejects(lambda v: v["regions"].pop("R09"), "少一个区")
    rejects(lambda v: v["regions"]["R01"].update({"opportunities": []}), "某区断档")
    rejects(lambda v: v["regions"]["R01"]["opportunities"].append(dict(v["regions"]["R01"]["opportunities"][0])), "id 重复")
    rejects(lambda v: v["regions"]["R01"]["opportunities"][0].pop("consequence"), "缺字段")
    rejects(lambda v: v["regions"]["R01"]["opportunities"][0].update({"kind": "minigame"}), "未知机会类型")
    rejects(lambda v: v.update({"receipts": [{"request_id": "r"}]}), "回执缺字段")

# ───────────── 4 只读 ─────────────
after = {path: digest(path) for path in WATCHED}
check(before == after, "导出前后世界数据逐字节不变")
listing_after = sorted(os.listdir(DATA)) if os.path.isdir(DATA) else []
check(listing_before == listing_after, "data/ 目录没有多出文件")

# ───────────── 6 CLI ─────────────
with tempfile.TemporaryDirectory() as tmp:
    out = os.path.join(tmp, "nested", "opportunities-view.json")
    proc = subprocess.run([sys.executable, SCRIPT, "--out", out], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    check(proc.returncode == 0, "CLI rc=0（stderr：%s）" % (proc.stderr or "").strip()[:160])
    check("OPPORTUNITIES OK" in (proc.stdout or ""), "CLI 打印 OPPORTUNITIES OK 摘要")
    check(os.path.exists(out), "CLI 落盘：%s" % out)
    if os.path.exists(out):
        raw = open(out, "rb").read()
        check(not raw.startswith(b"\xef\xbb\xbf"), "落盘无 BOM")
        written = json.loads(raw.decode("utf-8"))
        check(set(written) == {"day", "generated_at", "regions", "receipts"}, "落盘 JSON 四键齐全")
        check(sum(len(b["opportunities"]) for b in written["regions"].values()) == total,
              "落盘条数与内存一致（%d）" % total)
        check(not raw.endswith(b"\n\n") and raw.endswith(b"\n"), "落盘以单个换行结尾")

print("\n结果：" + ("全过" if ok else "有失败"))
sys.exit(0 if ok else 1)
