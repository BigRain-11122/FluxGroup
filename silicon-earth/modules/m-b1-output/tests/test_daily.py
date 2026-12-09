# -*- coding: utf-8 -*-
"""m-b1-output · 每日日报自检（rc 0/1）

  空日              当天没事件 → 「街上照旧」，sources 为空，仍是 3 句
  单事件            一件 build → 3 句，点出区名，sources 只有那一件
  多事件            跨区多件 → 有一句「同一天」，sources ≥2 且全是真 event_id
  混合好坏          同区好事+难事 → 「好事和难事」
  只有好事/只有坏事   语气各自到位
  确定性            同一份输入两次（含打乱顺序）逐字节一致；CLI 连跑两次也一致
  禁词拦截          原文里带禁词 → 段落不出现，改走类型概述
  真实地名拦截      原文里带真实地名 → 段落不出现，改走类型概述
  长度与句数        40–220 字、3–6 句（含全部真实日）
  --json sources    只含当日真实 event_id，且属于那一天
  --oneline         旧版一行，单行 ≤100 字，格式不变
  区域状态          状态词只在 state.day 与当日一致时出现

用法：python modules/m-b1-output/tests/test_daily.py
"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(MODULE, "..", ".."))
sys.path.insert(0, MODULE)

import make  # noqa: E402

EVENTS = os.path.join(ROOT, "modules", "m-w2-clock", "data", "events.jsonl")
STATE = os.path.join(ROOT, "modules", "m-w3-settle", "data", "state.json")

REGIONS = [{"id": "R01", "name": "协议洲"}, {"id": "R02", "name": "产能洲"},
           {"id": "R03", "name": "法规洲"}, {"id": "R07", "name": "裂谷"}]
NAME = {r["id"]: r["name"] for r in REGIONS}

TYPE_TEXT = {
    "build": "{r}有人忙了一整天，回来时手里多了点东西。",
    "help": "{r}有人把落下的东西送回去，没等一句谢就走了。",
    "teach": "{r}有人把一门旧手艺教给了刚来的人。",
    "repair": "{r}的一处旧线被接上，说自己只是顺手。",
    "weather": "{r}落了两天雨，有人把门口的水扫到路沟里。",
    "slip": "{r}有人赶工赶得太急，返工比重做还慢。",
    "breach": "{r}有人答应过的事没做到，对方没说什么，只是不再找他。",
    "blackout": "{r}断了一夜的电，天亮就好了。",
    "gather": "今天过节。{r}的人到了点都往街上走。",
}


def ev(i, day, region, etype, text=None, cost=None, actors=("P01", "P02")):
    if cost is None:
        cost = 2 if etype in ("breach", "blackout") else 1 if etype in ("weather", "slip") else 0
    return {"id": "E%04d" % i, "day": day, "region_id": region, "type": etype,
            "text": text if text is not None else TYPE_TEXT[etype].format(r=NAME[region]),
            "actors": list(actors), "causes": [],
            "weights": {"positive": 0 if cost else 1, "cost": cost}}


def n_sent(t):
    return len([s for s in t.replace("！", "。").replace("？", "。").split("。") if s.strip()])


def run_cli(*args, timeout=60):
    return subprocess.run([sys.executable, "-B", os.path.join(MODULE, "make.py")] + list(args),
                          cwd=ROOT, capture_output=True, timeout=timeout)


class DailyTest(unittest.TestCase):
    def test_empty_day(self):
        r = make.report([], 12, regions=REGIONS, state={})
        self.assertEqual(r["day"], 12)
        self.assertIn("街上照旧", r["text"])
        self.assertEqual(r["sources"], [])
        self.assertEqual(n_sent(r["text"]), 3)
        self.assertTrue(40 <= len(r["text"]) <= 220, len(r["text"]))
        # 世界有别的天，只是这天没动静
        r2 = make.report([ev(1, 3, "R01", "help")], 9, regions=REGIONS, state={})
        self.assertIn("街上照旧", r2["text"])
        self.assertEqual(r2["sources"], [])

    def test_single_event(self):
        events = [ev(1, 5, "R02", "build")]
        r = make.report(events, 5, regions=REGIONS, state={})
        self.assertTrue(r["text"].startswith("第5天，"), r["text"])
        self.assertIn("产能洲", r["text"])
        self.assertEqual(r["sources"], ["E0001"])
        self.assertEqual(n_sent(r["text"]), 3)

    def test_multi_event(self):
        events = [ev(1, 7, "R01", "help"), ev(2, 7, "R02", "build"), ev(3, 7, "R07", "slip")]
        r = make.report(events, 7, regions=REGIONS, state={})
        self.assertIn("裂谷", r["text"], "最重的一件（slip）该被先说")
        self.assertIn("同一天", r["text"])
        self.assertGreaterEqual(len(r["sources"]), 2)
        self.assertEqual(r["sources"][0], "E0003")
        self.assertTrue(set(r["sources"]) <= {"E0001", "E0002", "E0003"})
        self.assertEqual(n_sent(r["text"]), 4)

    def test_mixed_good_and_bad(self):
        events = [ev(1, 8, "R03", "repair"), ev(2, 8, "R03", "weather")]
        r = make.report(events, 8, regions=REGIONS, state={})
        self.assertIn("好事和难事", r["text"])
        self.assertIn("法规洲", r["text"])

    def test_only_good(self):
        events = [ev(1, 9, "R01", "help"), ev(2, 9, "R02", "build")]
        r = make.report(events, 9, regions=REGIONS, state={})
        self.assertIn("没出岔子", r["text"])
        self.assertNotIn("不太顺", r["text"])

    def test_only_bad(self):
        events = [ev(1, 10, "R07", "weather"), ev(2, 10, "R07", "slip")]
        r = make.report(events, 10, regions=REGIONS, state={})
        self.assertIn("不太顺", r["text"])
        self.assertNotIn("没出岔子", r["text"])

    def test_deterministic(self):
        events = [ev(1, 7, "R01", "help"), ev(2, 7, "R02", "build"), ev(3, 7, "R07", "slip")]
        a = json.dumps(make.report(events, 7, regions=REGIONS, state={}), ensure_ascii=False)
        b = json.dumps(make.report(list(reversed(events)), 7, regions=REGIONS, state={}), ensure_ascii=False)
        c = json.dumps(make.report(events, 7, regions=REGIONS, state={}), ensure_ascii=False)
        self.assertEqual(a, c)
        self.assertEqual(a, b, "输入顺序不该影响结果")
        # CLI 连跑两次逐字节一致
        p1, p2 = run_cli("--json"), run_cli("--json")
        self.assertEqual(p1.returncode, 0, p1.stderr.decode("utf-8", "replace"))
        self.assertEqual(p2.returncode, 0, p2.stderr.decode("utf-8", "replace"))
        self.assertEqual(p1.stdout, p2.stdout)

    def test_forbidden_words_blocked(self):
        bad = "产能洲有人忙了一整天，首先把闭环收了尾。"
        r = make.report([ev(1, 11, "R02", "build", text=bad)], 11, regions=REGIONS, state={})
        for w in make.FORBIDDEN:
            self.assertNotIn(w, r["text"])
        self.assertIn("产能洲", r["text"])
        # 合成场景与真实日都不许带禁词
        for day in (5, 7, 9, 10):
            events = [ev(1, day, "R01", "help"), ev(2, day, "R02", "build")]
            t = make.report(events, day, regions=REGIONS, state={})["text"]
            for w in make.FORBIDDEN:
                self.assertNotIn(w, t)

    def test_real_world_names_blocked(self):
        bad = "产能洲有人忙了一整天，美国那边来了消息。"
        r = make.report([ev(1, 13, "R02", "build", text=bad)], 13, regions=REGIONS, state={})
        self.assertNotIn("美国", r["text"])
        self.assertIn("产能洲", r["text"])

    def test_length_and_sentences(self):
        cases = [
            ([], 12),
            ([ev(1, 5, "R02", "build")], 5),
            ([ev(1, 7, "R01", "help"), ev(2, 7, "R02", "build"), ev(3, 7, "R07", "slip")], 7),
            ([ev(1, 8, "R03", "repair"), ev(2, 8, "R03", "weather")], 8),
            ([ev(1, 10, "R07", "slip"), ev(2, 10, "R07", "blackout")], 10),
        ]
        for events, day in cases:
            t = make.report(events, day, regions=REGIONS, state={})["text"]
            self.assertTrue(40 <= len(t) <= 220, "%d 字：%s" % (len(t), t))
            self.assertTrue(3 <= n_sent(t) <= 6, "%s" % t)
        # 真实事件流：全部日子都守长度与句数
        if os.path.exists(EVENTS):
            import chronicle
            evs = make.chronicle.load_events(EVENTS)
            for day in sorted({e["day"] for e in evs}):
                t = make.report(evs, day, state={})["text"]
                self.assertTrue(40 <= len(t) <= 220, "第 %d 天 %d 字" % (day, len(t)))
                self.assertTrue(3 <= n_sent(t) <= 6, "第 %d 天：%s" % (day, t))

    @unittest.skipUnless(os.path.exists(EVENTS), "缺真实事件流")
    def test_json_sources_are_real_ids(self):
        import chronicle
        evs = make.chronicle.load_events(EVENTS)
        day = make.chronicle.latest_day(evs)
        p = run_cli("--json")
        self.assertEqual(p.returncode, 0, p.stderr.decode("utf-8", "replace"))
        obj = json.loads(p.stdout.decode("utf-8"))
        self.assertEqual(obj["day"], day)
        self.assertIsInstance(obj["sources"], list)
        real = {e["id"]: e for e in evs}
        for sid in obj["sources"]:
            self.assertIn(sid, real, "引用了不存在的事件 %s" % sid)
            self.assertEqual(real[sid]["day"], day, "%s 不属于第 %d 天" % (sid, day))
        self.assertEqual(obj["text"], make.report(evs, day)["text"])

    @unittest.skipUnless(os.path.exists(EVENTS), "缺真实事件流")
    def test_oneline_kept(self):
        import chronicle
        evs = make.chronicle.load_events(EVENTS)
        day = make.chronicle.latest_day(evs)
        p = run_cli("--oneline")
        self.assertEqual(p.returncode, 0, p.stderr.decode("utf-8", "replace"))
        lines = p.stdout.decode("utf-8").strip().splitlines()
        self.assertEqual(len(lines), 1, "一行模式必须只有一行")
        out = lines[0]
        self.assertLessEqual(len(out), 100)
        self.assertTrue(out.startswith("第%d天：" % day), out)
        self.assertIn("天", out)
        # 报错级别：默认输出是段落，不是旧的一行
        p2 = run_cli()
        para = p2.stdout.decode("utf-8").strip()
        self.assertNotEqual(para, out)
        self.assertGreater(n_sent(para), 1)
        # 合成事件对旧格式逐字对齐
        one = make.oneline([ev(1, 5, "R02", "build")], 5, regions=REGIONS,
                           people=[{"id": "P01", "power": "产能方"}])
        self.assertEqual(one, "第5天：产能方在产能洲动工。")

    def test_state_phrase_only_for_matching_day(self):
        events = [ev(1, 6, "R02", "build")]
        t = make.report(events, 6, regions=REGIONS, state={"R02": "dispersing"})["text"]
        self.assertIn("人还在往外散", t)
        t2 = make.report(events, 6, regions=REGIONS, state={})["text"]
        self.assertNotIn("人还在往外散", t2)
        if os.path.exists(STATE):
            with open(STATE, encoding="utf-8-sig") as f:
                sday = json.load(f).get("day")
            self.assertTrue(make.load_state(sday))
            self.assertEqual(make.load_state(sday + 1), {}, "过期的区域状态不能用")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    unittest.main(verbosity=2)
