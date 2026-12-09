# -*- coding: utf-8 -*-
"""m-b3-archive · 年鉴一页自检（rc 0/1）

覆盖（10 项）：
  1  真实区间 812–818 出 4–8 句，每句都指得回事件号/周卡标题
  2  确定性        两次生成逐字节一致；两份卷的 .jsonl 字节也一致
  3  空区间        给明确提示（status=EMPTY），不编内容
  4  未知区间/年代 直接报错；CLI rc=1 且不吐栈
  5  禁词/地名     含"赋能""北京"的事件整条不上页，页面上不出现这些字
  6  --save-name   存成 archive 卷后 find 取回、sha256 独立重算对得上
  7  不写世界      跑前跑后 events 字节与 mtime 不变，也不建账本
  8  账本一句      有订单时出一行并指到订单号，金额/笔数对得上
  9  CLI            --json 输出结构完整，rc=0
  10 年代区间      era-01 能出页，天数范围取自纪年

用法：python modules/m-b3-archive/tests/test_yearbook.py
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(MODULE, "..", ".."))
SRC = os.path.join(MODULE, "src")
for p in (MODULE, SRC):
    if p not in sys.path:
        sys.path.insert(0, p)

import archive      # noqa: E402
import yearbook     # noqa: E402

SNAP = os.path.join(ROOT, "modules", "m-w4-history", "data", "events.snapshot.jsonl")
CHRONICLE = os.path.join(ROOT, "REPORTS", "CHRONICLE-WEEKLY.md")
YB = os.path.join(SRC, "yearbook.py")
BANNED = list(yearbook.FORBIDDEN) + list(yearbook.REAL_PLACES)


def read_jsonl(path):
    out = []
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


class YearbookTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def _page(self, period=("812", "818"), **kw):
        kw.setdefault("events_path", SNAP)
        kw.setdefault("chronicle_path", CHRONICLE)
        kw.setdefault("ledger_path", os.path.join(self.dir, "no-ledger.json"))
        return yearbook.page(period, **kw)

    # 1
    def test_real_week_lines_and_sources(self):
        page = self._page()
        self.assertEqual(page["period"], "812-818")
        self.assertGreaterEqual(len(page["lines"]), 4)
        self.assertLessEqual(len(page["lines"]), 8)
        self.assertEqual(len(page["refs"]), len(page["lines"]))

        week = [e for e in read_jsonl(SNAP) if isinstance(e.get("day"), int) and 812 <= e["day"] <= 818]
        event_ids = {e["id"] for e in week}
        self.assertEqual(page["evidence"]["events"], len(week))
        for ref in page["refs"]:
            self.assertTrue(ref.get("id"), ref)
            if ref["kind"] == "event":
                self.assertIn(ref["id"], event_ids)
            elif ref["kind"] == "chronicle":
                self.assertIn("编年史", ref["id"])
            else:
                self.assertEqual(ref["kind"], "order")
        # 每句都能落到一条来源上：事件号 / 周卡标题 / 订单号
        self.assertTrue(page["title"].startswith("第 812–818 天"))
        self.assertIn("REPORTS/CHRONICLE-WEEKLY.md", page["sources"])
        self.assertTrue(any(s.endswith(("events.jsonl", "events.snapshot.jsonl"))
                            for s in page["sources"]))

    # 2
    def test_deterministic_bytes(self):
        a = self._page()
        b = self._page()
        self.assertEqual(yearbook.dumps(a), yearbook.dumps(b))

        self._page(name="det-a", archive_data_dir=self.dir)
        self._page(name="det-b", archive_data_dir=self.dir)
        with open(os.path.join(self.dir, "det-a.jsonl"), "rb") as f:
            raw_a = f.read()
        with open(os.path.join(self.dir, "det-b.jsonl"), "rb") as f:
            raw_b = f.read()
        self.assertEqual(raw_a, raw_b)

    # 3
    def test_empty_range_gives_clear_message(self):
        page = self._page(("990", "1000"))
        self.assertEqual(page["status"], "EMPTY")
        self.assertEqual(page["lines"], [])
        self.assertIn("没有", page["message"])
        self.assertEqual(page["evidence"]["events"], 0)
        self.assertEqual(page["evidence"]["orders"], 0)

    # 4
    def test_unknown_period_and_cli_no_traceback(self):
        with self.assertRaises(yearbook.YearbookError):
            yearbook.page("era-99", events_path=SNAP, chronicle_path=CHRONICLE,
                          ledger_path=os.path.join(self.dir, "no-ledger.json"))

        def run(*args):
            return subprocess.run([sys.executable, YB, "page"] + list(args),
                                  capture_output=True, text=True, encoding="utf-8")

        p = run("--era", "era-99", "--events", SNAP)
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        self.assertIn("era-99", p.stderr)

        p = run("--from", "abc", "--to", "818", "--events", SNAP)
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertNotIn("Traceback", p.stderr)

        p = run("--from", "900", "--to", "800", "--events", SNAP)
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertNotIn("Traceback", p.stderr)

    # 5
    def test_forbidden_words_and_real_places_are_dropped(self):
        rows = [
            {"id": "E9001", "day": 900, "region_id": "R01", "type": "help",
             "text": "有人把断掉的记忆接了回去。", "weights": {"positive": 1, "cost": 0}},
            {"id": "E9002", "day": 901, "region_id": "R02", "type": "build",
             "text": "新铺子开始赋能街坊。", "weights": {"positive": 1, "cost": 0}},
            {"id": "E9003", "day": 902, "region_id": "R03", "type": "weather",
             "text": "北京来的车队停在门口。", "weights": {"positive": 0, "cost": 1}},
            {"id": "E9004", "day": 903, "region_id": "R04", "type": "repair",
             "text": "守机组把旧线换了一遍。", "weights": {"positive": 1, "cost": 0}},
            {"id": "E9005", "day": 904, "region_id": "R05", "type": "gather",
             "text": "街口聚了很多人，一起搬桌子。", "weights": {"positive": 0, "cost": 0}},
            {"id": "E9006", "day": 905, "region_id": "R06", "type": "teach",
             "text": "老师傅教了两个新人修表。", "weights": {"positive": 1, "cost": 0}},
        ]
        path = os.path.join(self.dir, "events.jsonl")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")

        page = yearbook.page(("900", "905"), events_path=path,
                             chronicle_path=os.path.join(self.dir, "no-card.md"),
                             ledger_path=os.path.join(self.dir, "no-ledger.json"))
        blob = yearbook.dumps(page)
        for word in BANNED:
            self.assertNotIn(word, blob)
        self.assertGreaterEqual(len(page["lines"]), 4)
        self.assertLessEqual(len(page["lines"]), 8)
        self.assertEqual(page["evidence"]["omitted"], 2)

    # 6
    def test_save_name_roundtrip_and_sha(self):
        page = self._page(name="yearbook-812-818", archive_data_dir=self.dir)
        got = archive.find("yearbook-812-818", data_dir=self.dir)
        self.assertEqual(got["status"], "OK")
        path = os.path.join(self.dir, "yearbook-812-818.jsonl")
        with open(path, "rb") as f:
            raw = f.read()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), got["manifest"]["sha256"])
        self.assertEqual(got["manifest"]["count"], len(page["lines"]))
        self.assertEqual(len(got["items"]), len(page["lines"]))
        for item in got["items"]:
            self.assertTrue(item["line"])
            self.assertTrue(item["ref"]["id"])
        self.assertEqual(page["saved"]["sha8"], got["manifest"]["sha256"][:8])
        self.assertEqual(got["manifest"]["created_day"], 818)

    # 7
    def test_world_is_read_only(self):
        with open(SNAP, "rb") as f:
            before = f.read()
        mtime = os.path.getmtime(SNAP)
        self._page(name="yearbook-ro", archive_data_dir=self.dir)
        with open(SNAP, "rb") as f:
            self.assertEqual(f.read(), before)
        self.assertEqual(os.path.getmtime(SNAP), mtime)
        self.assertFalse(os.path.exists(yearbook.LEDGER_STATE),
                         "年鉴不许替人起账（账本要由 m-b4-billing 自己建）")

    # 8
    def test_ledger_orders_become_a_line(self):
        state = {
            "version": "1.0", "day": 818, "currency": "world-credit",
            "opening": {"wallets": {}, "stock": {}}, "wallets": {}, "shops": {},
            "orders": {
                "O0001": {"order_id": "O0001", "status": "fulfilled", "day": 814,
                          "currency": "world-credit", "total": 24, "lines": []},
                "O0002": {"order_id": "O0002", "status": "refused", "day": 816,
                          "currency": "world-credit", "total": 0,
                          "reason": {"code": "UNAUTHORIZED"}},
            },
            "by_request": {}, "entries": [],
        }
        led = os.path.join(self.dir, "ledger-state.json")
        with open(led, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False)

        page = self._page(ledger_path=led)
        self.assertEqual(page["evidence"]["orders"], 2)
        self.assertEqual(page["evidence"]["amount"], 24)
        order_lines = [ln for ln in page["lines"] if "笔单" in ln]
        self.assertEqual(len(order_lines), 1)
        self.assertIn("共 24 世界币", order_lines[0])
        order_refs = [r for r in page["refs"] if r["kind"] == "order"]
        self.assertEqual(len(order_refs), 1)
        self.assertEqual(order_refs[0]["id"], "O0001")
        self.assertLessEqual(len(page["lines"]), 8)

    # 9
    def test_cli_json_output(self):
        p = subprocess.run([sys.executable, YB, "page", "--from", "812", "--to", "818",
                            "--json", "--events", SNAP, "--chronicle", CHRONICLE,
                            "--ledger", os.path.join(self.dir, "no-ledger.json")],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 0, p.stderr)
        data = json.loads(p.stdout)
        for key in ("period", "title", "lines", "evidence", "sources"):
            self.assertIn(key, data)
        self.assertGreaterEqual(len(data["lines"]), 4)
        self.assertLessEqual(len(data["lines"]), 8)
        self.assertEqual(len(data["refs"]), len(data["lines"]))
        self.assertEqual(set(data["evidence"]) & {"events", "orders", "amount", "sha8"},
                         {"events", "orders", "amount", "sha8"})

    # 10
    def test_era_page(self):
        page = self._page("era-01")
        self.assertEqual(page["period"], "era-01")
        self.assertEqual(page["range"][0], 1)
        self.assertGreater(page["range"][1], page["range"][0])
        self.assertGreaterEqual(len(page["lines"]), 4)
        self.assertLessEqual(len(page["lines"]), 8)
        self.assertEqual(len(page["refs"]), len(page["lines"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
