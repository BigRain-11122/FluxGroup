# -*- coding: utf-8 -*-
"""m-w4-history · 纪年自检（逐项 PASS/FAIL，末尾结论，rc 0/1）

  空事件流           → 0 个年代，CLI rc=0
  真实事件流         → ≥2 个年代，每个年代边界都能指到真实 event_id
  年代分区           不重叠、首尾相接、覆盖全部天数
  确定性             同一份事件流两次运行逐字节一致（含打乱输入顺序）
  命名               无阿拉伯数字、无国家/地名、≤10 字、全中文
  CLI                --json 可解析，字段齐全
  段数上限           段数 = min(3, 天数)，单日只出 1 段

用法：python modules/m-w4-history/tests/test_history.py
"""
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(MODULE, "..", ".."))
sys.path.insert(0, MODULE)

import history  # noqa: E402

CLI = os.path.join(MODULE, "cli.py")
DIGITS = set("0123456789")


def ev(i, day, region, etype, text, positive=1, causes=None):
    return {"id": "E%04d" % i, "day": day, "region_id": region, "type": etype, "text": text,
            "actors": ["P0001"], "causes": list(causes or []),
            "weights": {"positive": positive, "cost": 0}}


def real_events():
    return history.load_events()  # 真实事件流优先，缺失退回模块内快照


def run_cli(*args, cwd=ROOT):
    return subprocess.run([sys.executable, "-B", CLI, *args], cwd=cwd,
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)


class HistoryTest(unittest.TestCase):
    # 1
    def test_empty_stream(self):
        r = history.compute([])
        self.assertEqual(r["eras"], [])
        self.assertEqual(r["era_count"], 0)
        self.assertEqual(r["event_count"], 0)
        self.assertIsNone(r["span"])
        # CLI 对空文件：rc=0、0 个年代
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "empty.jsonl")
            open(p, "w", encoding="utf-8").close()
            out = subprocess.run([sys.executable, "-B", CLI, "eras", "--json", "--events", p],
                                 capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(out.stdout)["era_count"], 0)

    # 2
    def test_real_events_have_eras_and_real_boundaries(self):
        events = real_events()
        self.assertGreaterEqual(len(events), 100, "应当读到真实事件流")
        r = history.compute(events)
        self.assertGreaterEqual(r["era_count"], 2, "真实事件流应分出 ≥2 个年代")
        ids = {e["id"] for e in events}
        by_id = {e["id"]: e for e in events}
        for era in r["eras"]:
            self.assertIn(era["reason_event_id"], ids, "年代边界必须指向真实事件")
            day = by_id[era["reason_event_id"]]["day"]
            self.assertLessEqual(era["start_day"], day, "代表事件应落在年代区间内")
            self.assertLessEqual(day, era["end_day"], "代表事件应落在年代区间内")

    # 3
    def test_eras_tile_all_days(self):
        r = history.compute(real_events())
        eras = r["eras"]
        self.assertEqual(eras[0]["start_day"], r["span"][0])
        self.assertEqual(eras[-1]["end_day"], r["span"][1])
        for a, b in zip(eras, eras[1:]):
            self.assertEqual(a["end_day"] + 1, b["start_day"], "年代必须首尾相接、不重叠")
            self.assertLess(a["start_day"], b["start_day"])
        for era in eras:
            self.assertLessEqual(era["start_day"], era["end_day"], "年代不能是空区间")

    # 4
    def test_deterministic_bytes(self):
        events = real_events()
        a = history.dumps(history.compute(events))
        b = history.dumps(history.compute(events))
        self.assertEqual(a, b, "同一份事件流两次结果必须逐字节一致")
        shuffled = list(events)
        random.Random(2026).shuffle(shuffled)
        self.assertEqual(a, history.dumps(history.compute(shuffled)), "输入顺序不该影响结果")
        # 两个独立进程跑 CLI，stdout 逐字节一致
        p1 = run_cli("eras", "--json")
        p2 = run_cli("eras", "--json")
        self.assertEqual(p1.returncode, 0, p1.stderr)
        self.assertEqual(p1.stdout, p2.stdout, "CLI 两次运行应逐字节一致")

    # 5
    def test_names_are_clean(self):
        r = history.compute(real_events())
        forbidden_places = set(history.load_region_names()) | set(history.REAL_PLACES)
        for era in r["eras"]:
            name = era["name"]
            self.assertTrue(name, "年代名不能为空")
            self.assertLessEqual(len(name), history.NAME_MAX, "年代名 ≤%d 字" % history.NAME_MAX)
            self.assertFalse(DIGITS & set(name), "年代名不能含阿拉伯数字：%r" % name)
            self.assertTrue(all("\u4e00" <= ch <= "\u9fff" for ch in name), "年代名必须全中文：%r" % name)
            for bad in forbidden_places:
                self.assertNotIn(bad, name, "年代名不能含地名 %r：%r" % (bad, name))

    # 6
    def test_cli_json_parses(self):
        p = run_cli("eras", "--json")
        self.assertEqual(p.returncode, 0, p.stderr)
        data = json.loads(p.stdout)
        self.assertIn("eras", data)
        self.assertEqual(data["era_count"], len(data["eras"]))
        self.assertEqual(sorted(data.keys()),
                         ["era_count", "eras", "event_count", "span"])
        for era in data["eras"]:
            self.assertEqual(sorted(era.keys()),
                             ["end_day", "era_id", "name", "reason_event_id", "start_day"])
            self.assertTrue(era["era_id"].startswith("era-"))

    # 7
    def test_era_ids_unique_and_ordered(self):
        r = history.compute(real_events())
        ids = [era["era_id"] for era in r["eras"]]
        self.assertEqual(len(ids), len(set(ids)), "era_id 不能重复")
        self.assertEqual(ids, ["era-%02d" % (i + 1) for i in range(len(ids))], "era_id 应顺序编号")

    # 8
    def test_segment_cap_and_sparse(self):
        # 单日：只出 1 段，且起止同一天
        one = [ev(1, 5, "R01", "build", "有人建了座电站。")]
        r1 = history.compute(one)
        self.assertEqual(r1["era_count"], 1)
        self.assertEqual((r1["eras"][0]["start_day"], r1["eras"][0]["end_day"]), (5, 5))
        # 两天：2 段；段数不超过 MAX_ERAS
        two = [ev(1, 3, "R01", "build", "有人建了座电站。"),
               ev(2, 9, "R02", "help", "有人帮了个忙。")]
        r2 = history.compute(two)
        self.assertEqual(r2["era_count"], 2)
        self.assertLessEqual(r2["era_count"], history.MAX_ERAS)
        # 很多天：封顶 MAX_ERAS 段
        many = [ev(i, i * 2, "R0%d" % (i % 9 + 1), "help", "第%d天有人帮了个忙。" % i) for i in range(1, 40)]
        r3 = history.compute(many)
        self.assertEqual(r3["era_count"], history.MAX_ERAS)

    # 9
    def test_name_extraction_rules(self):
        places = history.load_region_names()
        # 去地名 + 去数字 + 只留汉字 + 取首分句
        self.assertEqual(history.extract_name("封锁区 断了3 天电，剩下不管。", places), "断了天电")
        self.assertEqual(history.extract_name("8bit 乐师 那几天过不去，是 天天来。", places), "乐师那几天过不去")
        # 纯地名/纯数字 → None（调用方退回类型短名）
        self.assertIsNone(history.extract_name("封锁区 8 8 8", places))
        # 兜底：text 提不出名字时，用类型短名，仍是中文、无数字
        r = history.compute([ev(1, 1, "R01", "blackout", "封锁区")])
        self.assertEqual(r["eras"][0]["name"], history.TYPE_PHRASE["blackout"])

    # 10
    def test_impact_prefers_positive_and_long_chain(self):
        # 两条同天事件：A 有正权重且被 B 因果引用（链长 1）；C 无正权重。
        events = [
            ev(1, 1, "R01", "build", "有人建了座电站。", positive=1),
            ev(2, 1, "R01", "help", "有人帮了个忙。", positive=0, causes=["E0001"]),
            ev(3, 1, "R02", "help", "有人帮了个忙。", positive=0),
        ]
        r = history.compute(events)
        self.assertEqual(r["eras"][0]["reason_event_id"], "E0001", "应选正权重且后果链长的那条")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    unittest.main(verbosity=2)
