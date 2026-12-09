# -*- coding: utf-8 -*-
"""m-b1-output · 编年史卡自检（rc 0/1）

  确定性        同一份事件流，输入顺序打乱，结果逐字节一致
  合成 10 条    含 1 条 blackout：headline 含「断过电」、lines ≤8、blackout 排首位、丢的是最轻的 weather
  空事件期      → 「这一周，街上照旧」
  规则          breach → 背了约；无代价 → 最活跃区；blackout 压过 breach；窗口外的事件不算；文本清洗
  真实事件流    跑 CLI 写出 REPORTS/CHRONICLE-WEEKLY.md（进提交）

用法：python modules/m-b1-output/tests/test_chronicle.py
"""
import json
import os
import random
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(MODULE, "..", ".."))
sys.path.insert(0, MODULE)

import chronicle  # noqa: E402

EVENTS = os.path.join(ROOT, "modules", "m-w2-clock", "data", "events.jsonl")
OUT = os.path.join(ROOT, "REPORTS", "CHRONICLE-WEEKLY.md")
REL_OUT = "REPORTS/CHRONICLE-WEEKLY.md"

REGIONS = [{"id": "R0%d" % i, "name": n} for i, n in enumerate(
    ["协议洲", "产能洲", "法规洲", "能量洲", "资本洲", "新洲", "裂谷", "封锁区", "边境"], 1)]


def ev(i, day, region, etype, text=None, actors=("P01", "P02"), cost=None):
    if cost is None:
        cost = 2 if etype in ("breach", "blackout") else 1 if etype in ("weather", "slip") else 0
    return {"id": "E%04d" % i, "day": day, "region_id": region, "type": etype,
            "text": text or "%s 在 %s 做了件事。" % (etype, region),
            "actors": list(actors), "causes": [], "weights": {"positive": 0 if cost else 1, "cost": cost}}


def synthetic():
    """10 条，全落在第 4–10 天；blackout 在第 4 天排首位；第 3 条是意图事件（同一人两次的 build）。"""
    return [
        ev(1, 4, "R05", "blackout", "甲 被断电停机，乙 是最后一个见他的人。"),
        ev(2, 4, "R01", "help"),
        ev(3, 5, "R02", "build", "丙 在 产能洲 忙了一整天，回来时手里多了点东西。", actors=("P03", "P03")),
        ev(4, 6, "R03", "slip"),
        ev(5, 6, "R06", "weather"),
        ev(6, 7, "R08", "breach"),
        ev(7, 7, "R09", "weather"),
        ev(8, 8, "R04", "teach"),
        ev(9, 9, "R07", "repair"),
        ev(10, 10, "R06", "weather"),
    ]


def days_of(lines):
    return [int(x.split("·")[0][1:-1]) for x in lines]


class ChronicleTest(unittest.TestCase):
    def test_deterministic(self):
        events = synthetic()
        a = chronicle.chronicle(events, 10, 7, regions=REGIONS)
        shuffled = list(events)
        random.Random(7).shuffle(shuffled)
        b = chronicle.chronicle(shuffled, 10, 7, regions=REGIONS)
        c = chronicle.chronicle(synthetic(), 10, 7, regions=REGIONS)
        self.assertEqual(json.dumps(a, ensure_ascii=False), json.dumps(c, ensure_ascii=False))
        self.assertEqual(json.dumps(a, ensure_ascii=False), json.dumps(b, ensure_ascii=False), "输入顺序不该影响结果")
        self.assertEqual(a["card_md"], b["card_md"])

    def test_synthetic_ten_events(self):
        r = chronicle.chronicle(synthetic(), 10, 7, regions=REGIONS)
        self.assertEqual(r["period"], [4, 10])
        self.assertEqual(r["headline"], "这一周，资本洲断过电")
        self.assertIn("断过电", r["headline"])
        s = r["stats"]
        self.assertEqual(s["events"], 10)
        self.assertEqual(s["cost_events"], 6)
        self.assertEqual(s["cost_ratio"], 0.6)
        self.assertEqual(s["intents"], 1)
        self.assertEqual(s["types"], {"weather": 3, "blackout": 1, "breach": 1, "slip": 1,
                                      "repair": 1, "build": 1, "help": 1, "teach": 1})
        self.assertEqual(len(s["regions"]), 9)
        self.assertEqual(s["busiest"], "R06")
        r05 = next(x for x in s["regions"] if x["id"] == "R05")
        self.assertEqual((r05["events"], r05["cost"], r05["blackout"], r05["net"], r05["trend"]), (1, 1, 1, -1, "断过电"))

        lines = r["lines"]
        self.assertEqual(len(lines), 8)
        self.assertTrue(lines[0].startswith("第4天·资本洲·"), lines[0])
        self.assertIn("断电停机", lines[0])
        self.assertEqual(days_of(lines), sorted(days_of(lines)), "lines 按时间排")
        # 超过 8 条：丢的是最轻的两条 weather（第 7、10 天），第 7 天的 breach 留着
        self.assertNotIn("第10天", " ".join(lines))
        self.assertTrue(any(l.startswith("第7天·") and "breach" in l for l in lines))
        self.assertFalse(any(l.startswith("第7天·") and "weather" in l for l in lines))
        self.assertTrue(all(l.count("·") >= 2 for l in lines), "每条形如 第N天·区·text")

        md = r["card_md"]
        self.assertTrue(md.startswith("# 硅基地球·编年史（第 4–10 天）\n"))
        self.assertEqual(md.splitlines()[2], r["headline"])
        self.assertEqual(md.splitlines()[4], "事件 10 · 代价 6（60%）· 意图 1")
        self.assertEqual(md.splitlines()[5], "类型：weather 3 / blackout 1 / breach 1 / build 1 / help 1 / repair 1 / slip 1 / teach 1")
        self.assertEqual(md.splitlines()[6], "九区：协议洲+1 · 产能洲+1 · 法规洲-1 · 能量洲+1 · 资本洲-1 · 新洲-2 · 裂谷+1 · 封锁区-1 · 边境-1")
        self.assertTrue(md.endswith("硅基地球·第 10 天"))
        self.assertEqual(sum(1 for l in md.splitlines() if l.startswith("- ")), 8)

    def test_empty_period(self):
        r = chronicle.chronicle([], 0, 7, regions=REGIONS)
        self.assertEqual(r["period"], [0, 0])
        self.assertEqual(r["headline"], "这一周，街上照旧")
        self.assertEqual(r["lines"], [])
        self.assertEqual(r["stats"]["events"], 0)
        self.assertEqual(r["stats"]["cost_ratio"], 0.0)
        self.assertEqual(r["stats"]["types"], {})
        self.assertIsNone(r["stats"]["busiest"])
        self.assertEqual(len(r["stats"]["regions"]), 9)
        self.assertEqual({x["trend"] for x in r["stats"]["regions"]}, {"安静"})
        md = r["card_md"]
        self.assertIn("这一周，街上照旧", md)
        self.assertIn("- 这一周没有留下记录。", md)
        self.assertTrue(md.endswith("硅基地球·第 0 天"))
        # 有世界、没事件的一期同理
        r2 = chronicle.chronicle(synthetic(), 30, 7, regions=REGIONS)
        self.assertEqual(r2["period"], [24, 30])
        self.assertEqual(r2["headline"], "这一周，街上照旧")
        self.assertEqual(r2["lines"], [])

    def test_headline_and_window_rules(self):
        # breach 没 blackout 压着 → 背了约
        r = chronicle.chronicle(synthetic(), 7, 3, regions=REGIONS)
        self.assertEqual(r["period"], [5, 7])
        self.assertEqual(r["headline"], "这一周，封锁区有人背了约")
        self.assertEqual(len(r["lines"]), 5)
        # 没代价事件 → 最活跃区；平手取最早出现的
        r = chronicle.chronicle([ev(1, 1, "R02", "help"), ev(2, 2, "R02", "build"), ev(3, 2, "R06", "teach")], 3, 7, regions=REGIONS)
        self.assertEqual(r["period"], [1, 3], "day < days 时从第 1 天起")
        self.assertEqual(r["headline"], "这一周，产能洲最热闹")
        self.assertEqual(r["stats"]["cost_ratio"], 0.0)
        self.assertEqual(r["stats"]["intents"], 0)
        r = chronicle.chronicle([ev(1, 1, "R06", "help"), ev(2, 2, "R02", "build")], 2, 7, regions=REGIONS)
        self.assertEqual(r["headline"], "这一周，新洲最热闹")
        # blackout 压过 breach，取 blackout 最多的区
        r = chronicle.chronicle([ev(1, 1, "R08", "breach"), ev(2, 2, "R05", "blackout"), ev(3, 2, "R05", "blackout")], 2, 7, regions=REGIONS)
        self.assertEqual(r["headline"], "这一周，资本洲断过电")
        # 文本清洗：{r} 还原成区名、叠句号收成一个；名单外的区用 id 当名字
        r = chronicle.chronicle([ev(1, 1, "R05", "blackout", "法规区通过清账法。{r} 照旧过日子。。"),
                                 ev(2, 1, "RX", "help")], 1, 7, regions=REGIONS)
        self.assertEqual(r["lines"][0], "第1天·资本洲·法规区通过清账法。资本洲 照旧过日子。")
        self.assertEqual(r["lines"][1], "第1天·RX·help 在 RX 做了件事。")
        self.assertEqual(len(r["stats"]["regions"]), 10)

    def test_real_events_cli(self):
        events = chronicle.load_events(EVENTS)
        day = chronicle.latest_day(events)
        p = subprocess.run([sys.executable, "-B", os.path.join(MODULE, "chronicle.py"),
                            "--days", "7", "--out", REL_OUT],
                           cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertTrue(os.path.exists(OUT), "没写出 " + REL_OUT)
        with open(OUT, encoding="utf-8") as f:
            md = f.read()
        expected = chronicle.chronicle(events, day, 7)
        self.assertEqual(md.rstrip("\n"), expected["card_md"])
        self.assertEqual(p.stdout.replace("\r\n", "\n").rstrip("\n"), expected["card_md"])
        self.assertIn("这一周，", md)
        self.assertTrue(md.rstrip().endswith("硅基地球·第 %d 天" % day))
        bullets = [l for l in md.splitlines() if l.startswith("- ")]
        self.assertLessEqual(len(bullets), 8)
        n_win = expected["stats"]["events"]
        self.assertEqual(len(bullets), min(8, n_win) if n_win else 1)
        if n_win:
            self.assertNotEqual(expected["headline"], "这一周，街上照旧")
        print("\n  真实事件流：%d 条 · 第 %d–%d 天 · %s" % (
            len(events), expected["period"][0], expected["period"][1], expected["headline"]))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    unittest.main(verbosity=2)
