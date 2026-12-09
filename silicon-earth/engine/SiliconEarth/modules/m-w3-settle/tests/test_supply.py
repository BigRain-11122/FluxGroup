# -*- coding: utf-8 -*-
"""
m-w3-settle · 供给函数测试（rc 0/1）

运行：python modules/m-w3-settle/tests/test_supply.py
前提：世界已初始化（python tools/setup.py）——最后一组用例会在真实世界上跑一遍 supply.py 并 validate。

覆盖：
  确定性（同输入同输出、事件顺序无关、不改入参）
  值域（配额 0.5–1.0、价格 1–3、价格是配额的镜像、黑市信号与价格一致）——按能量洲 0~100 × 5 状态 × 断电 0~7 天扫一遍
  公式（能量洲扣分精确值、本区状态乘数、断电窗口与"按天不按条"）
  任务书两条验收：R04=60/repairing + 近 7 天 2 次断电 → 配额 < 0.9 且价格 > 1.4；R04=90/growing → 配额 1.0、价格 1.0
  why 码非空
  真实世界：跑一遍写盘成功、再跑逐字节一致、supply.json 被 gitignore、validate rc=0
"""
import copy
import json
import os
import subprocess
import sys
import unittest

MODULE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.abspath(os.path.join(MODULE, "..", ".."))
sys.path.insert(0, MODULE)
import supply as S  # noqa: E402

IDS = ["R01", "R02", "R03", "R04", "R05", "R06", "R07", "R08", "R09"]
OUT = os.path.join(MODULE, "data", "supply.json")


def world(energy_pos=90, energy_state="growing", others=None, day=100):
    """一份 state.json 形状的区域状态；others = {区: (positivity, state)}，没写的区默认 growing。"""
    rows = []
    for rid in IDS:
        if rid == S.ENERGY_REGION:
            rows.append({"id": rid, "positivity": energy_pos, "state": energy_state})
        else:
            pos, st = (others or {}).get(rid, (80, "growing"))
            rows.append({"id": rid, "positivity": pos, "state": st})
    return {"version": "1.1", "day": day, "regions": rows}


_SEQ = [0]


def ev(day, rid, typ):
    """一条最小形状的事件（id 只求不重复；supply 只看 day / region_id / type）。"""
    _SEQ[0] += 1
    return {"id": "E%04d" % _SEQ[0], "day": day, "region_id": rid, "type": typ, "text": "x",
            "actors": ["P0001"], "weights": {"positive": 0, "cost": 2}}


def blackout(day, rid):
    return ev(day, rid, "blackout")


def check_shape(self, r, where=""):
    self.assertEqual(set(r), {"day", "quota", "price", "why"}, where)
    self.assertEqual(list(r["quota"]), IDS, where)
    self.assertEqual(list(r["price"]), IDS, where)
    self.assertEqual(list(r["why"]), IDS, where)
    for rid in IDS:
        q, p, codes = r["quota"][rid], r["price"][rid], r["why"][rid]
        tag = "%s %s quota=%r price=%r why=%r" % (where, rid, q, p, codes)
        self.assertTrue(0.5 <= q <= 1.0, tag)
        self.assertTrue(1.0 <= p <= 3.0, tag)
        self.assertEqual(q, round(q, 4), tag)
        self.assertEqual(p, round(1.0 + (1.0 - q) * 4.0, 4), "价格不是配额的镜像：" + tag)
        self.assertTrue(codes and all(isinstance(c, str) and c for c in codes), "why 码为空：" + tag)
        self.assertEqual("blackmarket" in codes, p >= 2.0, "黑市信号与价格不一致：" + tag)


class SupplyPure(unittest.TestCase):
    def test_deterministic(self):
        w = world(60, "repairing", {"R05": (58, "repairing"), "R07": (31, "dispersing")})
        evs = [blackout(100, "R04"), blackout(98, "R04"), blackout(99, "R05"), ev(96, "R01", "help")]
        a = S.supply(100, w, evs)
        b = S.supply(100, copy.deepcopy(w), list(reversed(evs)))   # 事件顺序无关
        c = S.supply(100, w, (x for x in evs))                     # 生成器也行
        self.assertEqual(json.dumps(a, ensure_ascii=False), json.dumps(b, ensure_ascii=False))
        self.assertEqual(a, c)
        self.assertEqual(a, S.supply(100, w, evs))                 # 再算一次
        self.assertEqual(a, json.loads(json.dumps(a)))             # 落盘再读回来不变

    def test_inputs_untouched(self):
        w = world(60, "repairing", {"R07": (31, "dispersing")})
        evs = [blackout(99, "R04"), blackout(100, "R05")]
        w0, e0 = copy.deepcopy(w), copy.deepcopy(evs)
        S.supply(100, w, evs)
        self.assertEqual(w, w0)
        self.assertEqual(evs, e0)

    def test_bounds_sweep(self):
        states = ["growing", "repairing", "waiting", "dispersing", "stalled"]
        others = {"R05": (10, "stalled"), "R07": (31, "dispersing"), "R09": (44, "waiting")}
        for epos in range(0, 101, 5):
            for estate in states:
                for n_days in range(0, S.WINDOW + 1):
                    evs = [blackout(100 - i, "R04") for i in range(n_days)]
                    evs += [blackout(100, "R05"), ev(99, "R01", "help")]
                    check_shape(self, S.supply(100, world(epos, estate, others), evs),
                                "energy=%d/%s blackout_days=%d" % (epos, estate, n_days))

    def test_energy_deduction_exact(self):
        r = S.supply(100, world(68), [])
        self.assertEqual((r["quota"]["R01"], r["price"]["R01"]), (0.98, 1.08))
        self.assertEqual(r["why"]["R01"], ["energy_pos=68"])
        r = S.supply(100, world(70), [])            # 刚到线：不扣
        self.assertEqual(r["quota"]["R01"], 1.0)
        r = S.supply(100, world(90), [])            # 超过线：也没有奖励
        self.assertEqual(r["quota"]["R01"], 1.0)
        r = S.supply(100, world(20), [])            # 1 − 0.5 = 0.5，正好是底
        self.assertEqual((r["quota"]["R01"], r["price"]["R01"]), (0.5, 3.0))
        r = S.supply(100, world(0, "stalled"), [])  # 0.3 × 0.7 = 0.21，钳在 0.5
        self.assertEqual((r["quota"]["R04"], r["price"]["R04"]), (0.5, 3.0))
        # 本区自己的 positivity 不进公式，只看状态：电是能量洲的事
        r = S.supply(100, world(65, "growing", {"R01": (5, "growing"), "R02": (100, "growing")}), [])
        self.assertEqual(r["quota"]["R01"], r["quota"]["R02"])
        self.assertEqual(r["quota"]["R01"], 0.95)
        # 能量洲这条刀所有区都吃
        self.assertEqual(r["quota"]["R04"], 0.95)

    def test_state_multipliers(self):
        for state, mult in (("repairing", 0.95), ("waiting", 0.9), ("dispersing", 0.8), ("stalled", 0.7)):
            r = S.supply(100, world(90, "growing", {"R05": (50, state)}), [])
            self.assertEqual(r["quota"]["R05"], round(mult, 4), state)
            # 能量洲满电、只是本区烂：价格照样按配额涨；stalled 0.7 → 2.2，已经进黑市线
            want = ["state=" + state] + (["blackmarket"] if 1.0 + (1.0 - round(mult, 4)) * 4.0 >= 2.0 else [])
            self.assertEqual(r["why"]["R05"], want, state)
            self.assertEqual(r["quota"]["R01"], 1.0, "别的区不受影响：" + state)
        r = S.supply(100, world(90), [])
        for rid in IDS:
            self.assertEqual(r["why"][rid], ["full"], rid)

    def test_spec_shortfall_repairing_two_blackouts(self):
        r = S.supply(100, world(60, "repairing"), [blackout(98, "R04"), blackout(100, "R04")])
        self.assertLess(r["quota"]["R04"], 0.9)
        self.assertGreater(r["price"]["R04"], 1.4)
        self.assertEqual(r["quota"]["R04"], round(0.9 * 0.95 * 0.93 ** 2 * 0.97, 4))
        self.assertEqual(r["why"]["R04"], ["energy_pos=60", "state=repairing",
                                           "r04_blackout_days=2", "local_blackout_days=2", "blackmarket"])
        # 电不够是大家的事：健康的区也掉到 0.9 以下、涨到 1.4 以上
        self.assertEqual(r["quota"]["R01"], round(0.9 * 0.93 ** 2, 4))
        self.assertLess(r["quota"]["R01"], 0.9)
        self.assertGreater(r["price"]["R01"], 1.4)
        self.assertNotIn("blackmarket", r["why"]["R01"])
        check_shape(self, r, "shortfall")

    def test_spec_healthy_full(self):
        r = S.supply(100, world(90, "growing"), [])
        for rid in IDS:
            self.assertEqual(r["quota"][rid], 1.0, rid)
            self.assertEqual(r["price"][rid], 1.0, rid)
            self.assertEqual(r["why"][rid], ["full"], rid)
        self.assertEqual(r["day"], 100)

    def test_blackout_window_and_per_day(self):
        r = S.supply(100, world(90), [blackout(93, "R04")])          # 7 天前：窗外
        self.assertEqual(r["quota"]["R01"], 1.0)
        r = S.supply(100, world(90), [blackout(94, "R04")])          # 6 天前：窗内
        self.assertEqual(r["quota"]["R01"], 0.93)
        r = S.supply(100, world(90), [blackout(100, "R04"), blackout(100, "R04")])  # 同一天两条算一天
        self.assertEqual(r["quota"]["R01"], 0.93)
        self.assertEqual(r["why"]["R01"], ["r04_blackout_days=1"])
        r = S.supply(100, world(90), [blackout(101, "R04")])         # 未来：不算
        self.assertEqual(r["quota"]["R01"], 1.0)
        r = S.supply(100, world(90), [blackout(99, "R05"), blackout(98, "R05")])  # 本区：只乘一次
        self.assertEqual(r["quota"]["R05"], 0.97)
        self.assertEqual(r["quota"]["R01"], 1.0)
        self.assertEqual(r["why"]["R05"], ["local_blackout_days=2"])
        r = S.supply(100, world(90), [ev(99, "R04", "weather"), ev(99, "R04", "repair")])  # 别的类型不算
        self.assertEqual(r["quota"]["R01"], 1.0)

    def test_shapes_and_missing_energy(self):
        w = world(60, "repairing")
        evs = [blackout(99, "R04")]
        a = S.supply(100, w, evs)
        self.assertEqual(a, S.supply(100, w["regions"], evs))
        self.assertEqual(a, S.supply(100, {r["id"]: r for r in w["regions"]}, evs))
        self.assertEqual(a, S.supply("100", w, evs))
        rows = [r for r in w["regions"] if r["id"] != S.ENERGY_REGION]
        d = S.supply(100, rows, evs)                  # 没有 R04：不扣分，但 R04 的断电照算
        self.assertEqual(d["quota"]["R01"], 0.93)
        self.assertEqual(d["why"]["R01"], ["energy_unknown", "r04_blackout_days=1"])
        self.assertNotIn(S.ENERGY_REGION, d["quota"])
        self.assertEqual(S.supply(100, [], []).get("quota"), {})


class SupplyCli(unittest.TestCase):
    def _py(self, *args):
        return subprocess.run([sys.executable] + list(args), cwd=ROOT, capture_output=True,
                              text=True, encoding="utf-8", errors="replace", timeout=300)

    def test_real_world_write_twice_and_validate(self):
        if not os.path.exists(os.path.join(MODULE, "data", "state.json")):
            self.fail("世界未初始化（缺 state.json）：先跑 python tools/setup.py")
        p = self._py("modules/m-w3-settle/supply.py")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertTrue(os.path.exists(OUT), "没写出 data/supply.json")
        with open(OUT, encoding="utf-8") as f:
            first = f.read()
        data = json.loads(first)
        with open(os.path.join(ROOT, "modules", "m-w1-regions", "data", "regions.json"), encoding="utf-8") as f:
            ids = [r["id"] for r in json.load(f)["regions"]]
        with open(os.path.join(ROOT, "modules", "m-w2-clock", "data", "time.json"), encoding="utf-8") as f:
            today = json.load(f)["day"]
        self.assertEqual(data["day"], today)
        self.assertEqual(set(data), {"day", "quota", "price", "why"})
        self.assertEqual(list(data["quota"]), ids)
        for rid in ids:
            self.assertIn(rid, p.stdout, "表里没打印 " + rid)
            self.assertTrue(0.5 <= data["quota"][rid] <= 1.0, rid)
            self.assertTrue(1.0 <= data["price"][rid] <= 3.0, rid)
            self.assertTrue(data["why"][rid], rid)
        p2 = self._py("modules/m-w3-settle/supply.py")           # 派生物：再跑逐字节一致
        self.assertEqual(p2.returncode, 0, p2.stdout + p2.stderr)
        with open(OUT, encoding="utf-8") as f:
            self.assertEqual(f.read(), first)
        v = self._py("tools/world_ops.py", "validate")
        self.assertEqual(v.returncode, 0, v.stdout + v.stderr)

    def test_supply_json_is_gitignored(self):
        g = subprocess.run(["git", "check-ignore", "-q", "modules/m-w3-settle/data/supply.json"],
                           cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(g.returncode, 0, "data/supply.json 没被 .gitignore 挡住（派生物不进 git）")


if __name__ == "__main__":
    unittest.main(verbosity=2)
