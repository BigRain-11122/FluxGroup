# -*- coding: utf-8 -*-
"""
m-w3-settle · 街区发展阶梯（零和）测试（rc 0/1）

运行：python modules/m-w3-settle/tests/test_ladder.py
前提：世界已初始化（python tools/setup.py）——最后一组用例会把整个世界拷到临时目录里跑真实脚本并 validate。

覆盖（B44 裁决：升迁必须由付款区兑付）：
  纯函数：形状与键序（{day, up, down, up_net, down_net, why}）、确定性（同输入同输出、事件顺序无关、
        不改入参、落盘读回不变）
  阈值（集成席按事件密度标定：净贡献 +8 / −6、坏事 2 / 5，见 ladder.py 顶部与 MODULE.md）：
        净贡献线含边界（+7 不升、+8 升；−5 不降、−6 降）；坏事 > 2 不升；坏事满 5 条净贡献为正也降；
        历史不满 90 天不评估；未来事件、未知区、坏事件不算
  零和：一区好一区坏 → 成对迁移（升 +3 / 付款区 −3，总和不变）；全区好 → 零迁移（no_payer）；
        全区坏 → 只降不升；付款区只能是最差且 ≤−6 的区、一次变动只付一次；没有付款区就推迟；
        付款区在保底 20 上付不动，顺位给次差；成对迁移总和严格不变、纯降只减不增
  钳制：上限 95 / 下限 20；已在界上不空转、不占防抖；界外的起点只许往界内走
  幂等：写回后的整包（带 _meta.seed）与首次输入结果逐字节相同；有 _meta 没 seed 报错而不是再加一遍
  随机对照：300 天随机事件流，与"每天每区直接数一遍窗口"的笨办法逐步一致
  写盘（临时世界）：trace 逐行即 migrations、baseline.json 保留原键只改迁移过的区、再跑逐字节一致、
        --dry-run 不落盘、没迁移过的区手调不被覆盖；真实世界拷一份跑两遍逐字节一致 + validate rc=0
  真实回放（第 818 天）：打印迁移对数与九区最终基线；断言零和（成对不改变总和、总和只减不增）
        且不出现"六区以上 growing"（用 settle.fold_state 复算）；trace 被 gitignore
"""
import contextlib
import copy
import io
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest

MODULE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.abspath(os.path.join(MODULE, "..", ".."))
sys.path.insert(0, MODULE)
import ladder as L  # noqa: E402
import settle as S  # noqa: E402  （真实回放要复算状态：growing 几个）

BASE = {"R01": 73, "R02": 68, "R03": 62, "R04": 56, "R05": 49, "R06": 74, "R07": 33, "R08": 38, "R09": 42}
IDS = list(BASE)
REAL_BASE = os.path.join(MODULE, "data", "baseline.json")
TRACE_REL = "modules/m-w3-settle/data/baseline-migration.jsonl"

_SEQ = [0]


def ev(day, rid, positive=0, cost=0, typ="help"):
    """一条最小形状的事件（ladder 只看 day / region_id / type / weights）。"""
    _SEQ[0] += 1
    return {"id": "E%04d" % _SEQ[0], "day": day, "region_id": rid, "type": typ, "text": "x",
            "actors": ["P0001"], "causes": [], "weights": {"positive": positive, "cost": cost}}


def good(day, rid, n=1):
    return ev(day, rid, positive=n)


def harm(day, rid, cost=1):
    return ev(day, rid, cost=cost, typ="weather")


def trouble(day, rid, typ="blackout"):
    return ev(day, rid, cost=2, typ=typ)


def days(a, b, mk):
    """[a, b] 闭区间每天一条。"""
    return [mk(d) for d in range(a, b + 1)]


def brief(r):
    """migrations 的骨架（区, from, to, day）——零和版的"from/to"由 up/down 两列给。"""
    return [(m["day"], m["up"], m["down"], m["up_net"], m["down_net"], m["why"]) for m in r["migrations"]]


def check_shape(self, r, base, where=""):
    self.assertEqual(list(r), ["day", "levels", "migrations"], where)
    self.assertEqual(list(r["levels"]), list(base), where)
    for m in r["migrations"]:
        self.assertEqual(list(m), L.TRACE_KEYS, where)
        self.assertIn(m["up"] or m["down"], base, where)
        self.assertFalse(m["up"] is None and m["down"] is None, "一次迁移至少动一个区：" + where)
        self.assertNotEqual(m["up"], m["down"], "升迁区不能给自己付账：" + where)
        self.assertTrue(m["why"], where)
    for a, b in zip(r["migrations"], r["migrations"][1:]):
        self.assertLessEqual(a["day"], b["day"], "没按天排：" + where)


class LadderPure(unittest.TestCase):
    def test_thresholds_are_the_density_scaled_ruling(self):
        """集成席 2026-12-04 按事件密度标定的四个数（原因见 MODULE.md）：改任何一个之前先复核事件密度。"""
        self.assertEqual((L.UP_NET, L.DOWN_NET, L.BAD_MAX_UP, L.BAD_MIN_DOWN), (8, -6, 2, 5))
        self.assertEqual((L.WINDOW, L.STEP, L.DEBOUNCE, L.LEVEL_MIN, L.LEVEL_MAX), (90, 3, 30, 20, 95))
        self.assertEqual(L.BAD_TYPES, ("blackout", "breach"))
        self.assertEqual(L.TRACE_KEYS, ["day", "up", "down", "up_net", "down_net", "why"])

    def test_rise_must_be_paid_by_the_worst_region(self):
        """一区好、一区坏：升迁 +3 由最差区 −3 兑付，成对迁移，总和不变。"""
        evs = days(1, 90, lambda d: good(d, "R01")) + days(1, 90, lambda d: harm(d, "R07"))
        r = L.ladder(evs, BASE, 90)
        check_shape(self, r, BASE)
        self.assertEqual(r["migrations"], [{"day": 90, "up": "R01", "down": "R07",
                                            "up_net": 90, "down_net": -90,
                                            "why": "net>=+8; net=+90; bad=0"}])
        self.assertEqual(r["levels"], dict(BASE, R01=76, R07=30))
        self.assertEqual(sum(r["levels"].values()), sum(BASE.values()), "成对迁移：基线总和严格不变")

    def test_all_good_has_nobody_to_pay(self):
        """全区好 → 没人付账：一次都不迁，只记 no_payer（每组连续候选只记一行）。"""
        evs = days(1, 90, lambda d: [good(d, rid) for rid in IDS]).__iter__()
        evs = [good(d, rid) for d in range(1, 91) for rid in IDS]
        r = L.ladder(evs, BASE, 90)
        check_shape(self, r, BASE)
        self.assertEqual(r["levels"], BASE, "全区好也不能整体上漂——零和没有凭空多出来的结构位")
        self.assertEqual(len(r["migrations"]), len(IDS))
        self.assertTrue(all(m["why"] == "no_payer" and m["down"] is None and m["up"] in BASE
                            for m in r["migrations"]))
        self.assertEqual([m["up"] for m in r["migrations"]], IDS)
        self.assertEqual(sum(r["levels"].values()), sum(BASE.values()))

    def test_all_bad_only_drops(self):
        """全区坏 → 只降不升：9 笔纯降，总和 −27（结构位可以整体变差）。"""
        evs = [harm(d, rid) for d in range(1, 91) for rid in IDS]
        r = L.ladder(evs, BASE, 90)
        check_shape(self, r, BASE)
        self.assertEqual([m["down"] for m in r["migrations"]], IDS)
        self.assertTrue(all(m["up"] is None for m in r["migrations"]))
        self.assertEqual(r["levels"], {rid: v - 3 for rid, v in BASE.items()})
        self.assertEqual(sum(r["levels"].values()), sum(BASE.values()) - 3 * len(IDS))

    def test_one_payer_pays_once(self):
        """两个区同时变好、只有一个付款区 → 只兑现一个升迁，另一个推迟（不重复付）。"""
        evs = (days(1, 90, lambda d: good(d, "R01"))
               + days(1, 90, lambda d: good(d, "R02"))
               + days(1, 90, lambda d: harm(d, "R07")))
        r = L.ladder(evs, BASE, 90)
        self.assertEqual([(m["day"], m["up"], m["down"]) for m in r["migrations"]],
                         [(90, "R01", "R07"), (90, "R02", None)])
        self.assertEqual(r["migrations"][1]["why"], "no_payer")
        self.assertEqual(r["levels"], dict(BASE, R01=76, R02=68, R07=30))

    def test_payers_queue_worst_first(self):
        """付款区按净贡献从低到高排队：R01 认领最差的 R07，R02 认领次差的 R08。"""
        evs = (days(1, 90, lambda d: good(d, "R01"))
               + days(1, 90, lambda d: good(d, "R02"))
               + days(1, 90, lambda d: harm(d, "R07", 2))
               + days(1, 90, lambda d: harm(d, "R08", 1)))
        r = L.ladder(evs, BASE, 90)
        self.assertEqual([(m["up"], m["down"], m["down_net"]) for m in r["migrations"]],
                         [("R01", "R07", -180), ("R02", "R08", -90)])
        self.assertEqual(r["levels"], dict(BASE, R01=76, R02=71, R07=30, R08=35))
        self.assertEqual(sum(r["levels"].values()), sum(BASE.values()))

    def test_payer_must_hit_the_net_floor(self):
        """净贡献 −5 的区不是付款区（虽然它自己还没到降迁线）；只有坏事 5 条也不付账。"""
        evs = days(1, 90, lambda d: good(d, "R01")) + [harm(d, "R07") for d in range(1, 6)]
        r = L.ladder(evs, BASE, 90)
        self.assertEqual([(m["up"], m["down"]) for m in r["migrations"]], [("R01", None)])
        self.assertEqual(r["migrations"][0]["why"], "no_payer")
        # 坏事 5 条（净 0，cost=0 的 blackout）：够降迁、不够付账
        bad5 = [ev(d, "R07", cost=0, typ="blackout") for d in range(1, 6)]
        r = L.ladder(days(1, 90, lambda d: good(d, "R01")) + bad5, BASE, 90)
        self.assertEqual([(m["up"], m["down"]) for m in r["migrations"]], [("R01", None), (None, "R07")])
        self.assertEqual(r["levels"], dict(BASE, R07=30))
        # 5 条 blackout（净 −10）才够付款：R01 升、R07 降，成对
        r = L.ladder(days(1, 90, lambda d: good(d, "R01")) + [trouble(d, "R07") for d in range(1, 6)], BASE, 90)
        self.assertEqual([(m["up"], m["down"]) for m in r["migrations"]], [("R01", "R07")])
        self.assertEqual(r["levels"], dict(BASE, R01=76, R07=30))

    def test_payer_at_floor_hands_over_to_next(self):
        """最差区已经在保底 20 上付不动 → 顺位给次差的区；都付不动才推迟。"""
        evs = (days(1, 90, lambda d: good(d, "R01"))
               + days(1, 90, lambda d: harm(d, "R07", 2))
               + days(1, 90, lambda d: harm(d, "R08", 1)))
        r = L.ladder(evs, dict(BASE, R07=20), 90)
        self.assertEqual([(m["up"], m["down"]) for m in r["migrations"]], [("R01", "R08")])
        self.assertEqual(r["levels"]["R08"], 35)
        r = L.ladder(evs, dict(BASE, R07=20, R08=20), 90)
        self.assertEqual([(m["up"], m["down"]) for m in r["migrations"]], [("R01", None)])
        self.assertEqual(r["migrations"][0]["why"], "no_payer")

    def test_down_only_still_slides(self):
        """纯降迁：停手后窗口滑干净就不再降；窗口里还有坏事就还会降。"""
        evs = days(1, 90, lambda d: harm(d, "R07"))
        r = L.ladder(evs, BASE, 200)
        self.assertEqual([(m["day"], m["down"]) for m in r["migrations"]],
                         [(90, "R07"), (120, "R07"), (150, "R07")])
        self.assertEqual(r["levels"]["R07"], 24)

    def test_debounce_is_untouched(self):
        """每区每 30 天最多迁一次：第 29 天不迁、第 30 天解禁（升迁每次都要重新付账）。"""
        evs = (days(1, 200, lambda d: good(d, "R01")) + days(1, 200, lambda d: harm(d, "R07")))
        r = L.ladder(evs, BASE, 119)
        self.assertEqual([m["day"] for m in r["migrations"]], [90])
        r = L.ladder(evs, BASE, 120)
        self.assertEqual([m["day"] for m in r["migrations"]], [90, 120])
        self.assertEqual(r["levels"], dict(BASE, R01=79, R07=27))

    def test_net_thresholds_are_inclusive(self):
        few = [good(d, "R01") for d in range(1, 8)] + [harm(d, "R07") for d in range(1, 8)]   # +7 / −7
        r = L.ladder(few, BASE, 90)
        self.assertEqual([(m["up"], m["down"]) for m in r["migrations"]], [(None, "R07")],
                         "+7 够不到升迁线：只有付款区自己那笔纯降")
        evs = [good(d, "R01") for d in range(1, 9)] + [harm(d, "R07") for d in range(1, 6)]   # +8 / −5
        r = L.ladder(evs, BASE, 90)
        self.assertEqual([(m["up"], m["down"]) for m in r["migrations"]], [("R01", None)], "付款区 −5 不够")
        self.assertEqual(r["migrations"][0]["why"], "no_payer")
        evs = [good(d, "R01") for d in range(1, 9)] + [harm(d, "R07") for d in range(1, 7)]   # +8 / −6
        self.assertEqual([(m["up"], m["down"]) for m in L.ladder(evs, BASE, 90)["migrations"]], [("R01", "R07")])

    def test_good_with_trouble(self):
        base_evs = days(1, 40, lambda d: good(d, "R03")) + days(1, 40, lambda d: harm(d, "R07"))
        r = L.ladder(base_evs + [trouble(d, "R03") for d in range(41, 44)], BASE, 90)
        self.assertEqual([(m["up"], m["down"]) for m in r["migrations"]], [(None, "R07")],
                         "净 +34 够高，但坏事 3 条 > 2：不升；付款区还是照付自己的")
        r = L.ladder(base_evs + [trouble(d, "R03") for d in range(41, 43)], BASE, 90)
        self.assertEqual(r["migrations"][0]["why"], "net>=+8; net=+36; bad=2", "坏事刚好 2 条：升")
        self.assertEqual([(m["up"], m["down"]) for m in r["migrations"]], [("R03", "R07")])
        r = L.ladder(base_evs + [trouble(d, "R03") for d in range(41, 49)], BASE, 90)
        self.assertEqual([(m["up"], m["down"]) for m in r["migrations"]], [(None, "R03"), (None, "R07")],
                         "出事太多，好事也救不了：R03 自己降，R07 纯降")

    def test_trouble_count_triggers_down(self):
        evs = [trouble(d, "R08") for d in range(1, 6)] + [good(d, "R08") for d in range(6, 18)]
        r = L.ladder(evs, BASE, 90)                        # 净 +2（没到 −6），但坏事满 5 条
        self.assertEqual(r["migrations"], [{"day": 90, "up": None, "down": "R08", "up_net": None,
                                            "down_net": 2, "why": "bad>=5; net=+2; bad=5"}])
        r = L.ladder([trouble(d, "R08", "breach") for d in range(1, 6)], BASE, 90)   # breach 也算
        self.assertEqual(r["migrations"][0]["why"], "net<=-6; net=-10; bad=5")
        # 4 条坏事 + 净 −5：两头都不够
        evs = [trouble(d, "R08") for d in range(1, 5)] + [good(d, "R08") for d in range(5, 8)]
        self.assertEqual(L.ladder(evs, BASE, 90)["migrations"], [])

    def test_back_and_forth_stays_put(self):
        r = L.ladder([good(d, "R02") if d % 2 else harm(d, "R02") for d in range(1, 181)], BASE, 180)
        self.assertEqual(r["migrations"], [], "一天好一天坏：净 0")
        evs = []
        for d in range(1, 241):                            # 11 天好、11 天坏地慢慢摆
            evs.append(good(d, "R02") if (d - 1) % 22 < 11 else harm(d, "R02"))
        r = L.ladder(evs, BASE, 240)
        self.assertEqual(r["migrations"], [], "慢慢摆：任何 90 天窗的净贡献只在 −2 / 0 / +2 之间")
        self.assertEqual(r["levels"], BASE)

    def test_history_must_fill_a_window(self):
        payer = days(1, 90, lambda d: harm(d, "R07"))
        evs = days(1, 89, lambda d: good(d, "R01", 3))     # 89 天净 +267：窗没满，不评估
        self.assertEqual(L.ladder(evs + payer, BASE, 89)["migrations"], [])
        r = L.ladder(evs + [good(90, "R01", 3)] + payer, BASE, 90)
        self.assertEqual([(m["up"], m["down"]) for m in r["migrations"]], [("R01", "R07")])
        self.assertEqual(r["migrations"][0]["up_net"], 270)

        evs = days(100, 188, lambda d: good(d, "R01")) + days(100, 189, lambda d: harm(d, "R07"))
        self.assertEqual(L.ladder(evs, BASE, 188)["migrations"], [], "事件从第 100 天才开始：第 189 天才满窗")
        self.assertEqual([(m["up"], m["down"]) for m in L.ladder(evs, BASE, 189)["migrations"]], [("R01", "R07")])

    def test_unusable_events_ignored(self):
        evs = days(1, 90, lambda d: good(d, "R01")) + days(1, 90, lambda d: harm(d, "R07"))
        junk = [good(d, "R99") for d in range(1, 200)] + [good(91, "R01"), good(300, "R01")]   # 未知区 / 未来
        junk += ["not a dict", None, 42, {"day": "x", "region_id": "R01"}, {"day": 5},
                 ev(5, "R01") | {"weights": "oops"}, ev(5, "R01") | {"weights": {"positive": None, "cost": [1]}},
                 ev(5, "R01") | {"day": True}]
        self.assertEqual(L.ladder(evs + junk, BASE, 90), L.ladder(evs, BASE, 90))
        r = L.ladder([{"day": 5, "region_id": "R01", "weights": {"positive": "2", "cost": 0}}]
                     + days(6, 90, lambda d: good(d, "R01")) + days(1, 90, lambda d: harm(d, "R07")), BASE, 94)
        self.assertEqual((r["levels"]["R01"], r["levels"]["R07"]), (76, 30),
                         "字符串数字能用；weights 缺字段按 0 算")
        self.assertEqual(L.ladder([], BASE, 7), {"day": 7, "levels": BASE, "migrations": []})
        self.assertEqual(L.ladder(evs, {}, 90), {"day": 90, "levels": {}, "migrations": []})

    def test_clamp_and_no_op_at_the_bounds(self):
        b = dict(BASE, R01=94, R06=95, R07=21, R09=20)
        evs = (days(1, 90, lambda d: good(d, "R01")) + days(1, 90, lambda d: good(d, "R06"))
               + days(1, 90, lambda d: harm(d, "R07")) + days(1, 90, lambda d: harm(d, "R09")))
        r = L.ladder(evs, b, 90)
        # R01 94 上不去（+3 会顶到 95 以上，不是满满一步，不记迁移）、R06 95 已在顶、
        # R07 21 只到 20、R09 20 不动
        self.assertEqual([(m["up"], m["down"]) for m in r["migrations"]], [(None, "R07")])
        self.assertEqual(r["levels"], dict(b, R07=20))
        check_shape(self, r, b)

        # 顶上的空转不占防抖：第 90 天没动，第 95 天起连出断电，第 99 天坏事满 5 条照样立刻降
        evs = days(1, 90, lambda d: good(d, "R06")) + [trouble(d, "R06") for d in range(95, 103)]
        r = L.ladder(evs, dict(BASE, R06=95), 102)
        self.assertEqual([(m["day"], m["down"]) for m in r["migrations"]], [(99, "R06")])

        # 起点在界外（手调出去的）：只许往界内走，不许被钳制"弹"回去
        payer = days(1, 90, lambda d: harm(d, "R07"))
        self.assertEqual(L.ladder(days(1, 90, lambda d: harm(d, "R01")) + payer, {"R01": 10, "R07": 33}, 90)["levels"],
                         {"R01": 10, "R07": 30})
        self.assertEqual(L.ladder(days(1, 90, lambda d: good(d, "R01")) + payer, {"R01": 10, "R07": 33}, 90)["levels"],
                         {"R01": 13, "R07": 30})
        self.assertEqual(L.ladder(days(1, 90, lambda d: good(d, "R01")) + payer, {"R01": 100, "R07": 33}, 90)["levels"],
                         {"R01": 100, "R07": 30})
        self.assertEqual(L.ladder(days(1, 90, lambda d: harm(d, "R01")) + payer, {"R01": 100, "R07": 33}, 90)["levels"],
                         {"R01": 97, "R07": 30})

    def test_pure_function(self):
        evs = (days(1, 120, lambda d: good(d, "R05")) + days(1, 120, lambda d: harm(d, "R07"))
               + [trouble(d, "R08") for d in range(10, 90, 9)] + [good(d, "R99") for d in range(1, 50, 7)])
        e0 = copy.deepcopy(evs)
        a = L.ladder(evs, BASE, 150)
        self.assertEqual(evs, e0, "不改入参")
        self.assertEqual(a, L.ladder(evs, BASE, 150))
        self.assertEqual(a, L.ladder(list(reversed(evs)), BASE, 150), "事件顺序无关")
        self.assertEqual(a, L.ladder((x for x in evs), BASE, 150), "生成器也行")
        self.assertEqual(a, L.ladder(evs, BASE, "150"), "day 可以是字符串数字")
        self.assertEqual(a, json.loads(json.dumps(a, ensure_ascii=False)), "落盘读回不变")
        with self.assertRaises(ValueError):
            L.ladder(evs, BASE, "今天")
        with self.assertRaises(ValueError):
            L.ladder(evs, BASE, 10 ** 9)
        with self.assertRaises(ValueError):
            L.ladder(evs, {"R01": "高"}, 150)
        with self.assertRaises(ValueError):
            L.ladder(evs, [1, 2], 150)

    def test_idempotent_after_write_back(self):
        evs = (days(1, 120, lambda d: good(d, "R05")) + days(1, 120, lambda d: harm(d, "R07")))
        first = L.ladder(evs, dict(BASE, R01=94), 120)
        doc0 = {"note": "结算基线，归 m-w3-settle 独占", "baseline": dict(BASE, R01=94)}
        self.assertEqual(L.ladder(evs, doc0, 120), first, "整包与 {区: 基线} 同义")
        again = L.ladder(evs, first["levels"], 120)       # 把上次算出的基线当成起点再放一遍
        self.assertNotEqual(again, first, "光靠当前基线重放会把迁移再加一遍（所以盘上要存起点）")

        written = {"note": doc0["note"], "baseline": first["levels"],
                   "_meta": {"last_ladder_day": 120, "seed": doc0["baseline"]}}
        self.assertEqual(L.ladder(evs, written, 120), first, "写回后再跑：逐字节相同")
        grown = dict(written, baseline=dict(first["levels"], R10=50))          # 后来新增的区
        r = L.ladder(evs + days(1, 90, lambda d: good(d, "R10")), grown, 120)
        self.assertEqual(list(r["levels"]), IDS + ["R10"])
        self.assertIn(("R10", None), [(m["up"], m["down"]) for m in r["migrations"]],
                      "seed 里没有的区，以盘上现值为起点；没有付款区就推迟")
        self.assertEqual(r["levels"]["R10"], 50)
        self.assertEqual(L.ladder(evs, {"baseline": dict(BASE, R01=94), "_meta": {}}, 120), first, "空 _meta = 首次")
        with self.assertRaises(ValueError):
            L.ladder(evs, dict(written, _meta={"last_ladder_day": 120}), 120)

    def test_matches_naive_day_by_day_count(self):
        def naive(evs, base, day):
            """笨办法：每一天、每个区，把窗口里的事件重新数一遍。只用来对照。"""
            levels, last, got, deferred = dict(base), {}, [], set()
            order = list(base)
            first = min(e["day"] for e in evs)
            for d in range(first + L.WINDOW - 1, day + 1):
                def window(rid):
                    win = [e for e in evs if e["region_id"] == rid and d - L.WINDOW < e["day"] <= d]
                    n = sum(e["weights"]["positive"] - e["weights"]["cost"] for e in win)
                    b = sum(1 for e in win if e["type"] in L.BAD_TYPES)
                    return n, b
                ups, downs, stat = [], [], {}
                for rid in order:
                    if rid in last and d - last[rid] < L.DEBOUNCE:
                        continue
                    stat[rid] = window(rid)
                    n, b = stat[rid]
                    if n >= L.UP_NET and b <= L.BAD_MAX_UP:
                        ups.append(rid)
                    elif n <= L.DOWN_NET or b >= L.BAD_MIN_DOWN:
                        downs.append(rid)
                pool = sorted((r for r in downs
                               if stat[r][0] <= L.DOWN_NET and L._full(levels[r], -L.STEP)),
                              key=lambda r: (stat[r][0], order.index(r)))
                paid = set()
                for rid in ups:
                    if not L._full(levels[rid], L.STEP):
                        deferred.discard(rid)
                        continue
                    if not pool:
                        if rid not in deferred:
                            got.append((rid, None, d))
                            deferred.add(rid)
                        continue
                    deferred.discard(rid)
                    payer = pool.pop(0)
                    got.append((rid, payer, d))
                    levels[rid] = L._move(levels[rid], L.STEP)
                    levels[payer] = L._move(levels[payer], -L.STEP)
                    last[rid] = last[payer] = d
                    paid.add(payer)
                for rid in downs:
                    if rid in paid or not L._can(levels[rid], -L.STEP):
                        continue
                    got.append((None, rid, d))
                    levels[rid] = L._move(levels[rid], -L.STEP)
                    last[rid] = d
            return levels, got

        total = 0
        for seed in range(12):
            rng = random.Random(seed)
            evs = []
            for rid in IDS:
                d = rng.randint(1, 40)
                while d <= 300:                            # 每区一段一段地"过日子"：好 / 坏 / 平静
                    mood, length = rng.choice(["good", "bad", "quiet", "good", "bad"]), rng.randint(15, 110)
                    for x in range(d, min(d + length, 301)):
                        roll = rng.random()
                        if mood == "good" and roll < 0.6:
                            evs.append(good(x, rid, rng.choice([1, 1, 2])))
                        elif mood == "bad" and roll < 0.5:
                            evs.append(trouble(x, rid, rng.choice(["weather", "blackout", "breach"]))
                                       if roll < 0.2 else harm(x, rid, rng.choice([1, 2])))
                        elif roll < 0.05:
                            evs.append(harm(x, rid))
                    d += length
            rng.shuffle(evs)
            base = dict(BASE, **{rid: rng.choice([20, 33, 49, 73, 93, 95]) for rid in rng.sample(IDS, 3)})
            r = L.ladder(evs, base, 300)
            want_levels, want = naive(evs, base, 300)
            self.assertEqual([(m["up"], m["down"], m["day"]) for m in r["migrations"]], want, "seed %d" % seed)
            self.assertEqual(r["levels"], want_levels, "seed %d" % seed)
            running = dict(base)                       # 逐步复核零和：成对不改总和、纯降只减不增
            for m in r["migrations"]:
                before = sum(running.values())
                if m["up"] and m["down"]:
                    running[m["up"]] = L._move(running[m["up"]], L.STEP)
                    running[m["down"]] = L._move(running[m["down"]], -L.STEP)
                    self.assertEqual(sum(running.values()), before, "成对迁移不改总和，seed %d" % seed)
                elif m["down"]:
                    running[m["down"]] = L._move(running[m["down"]], -L.STEP)
                    self.assertLess(sum(running.values()), before, "纯降只会让总和变小，seed %d" % seed)
                else:
                    self.assertEqual(sum(running.values()), before, "推迟不动总和，seed %d" % seed)
            self.assertEqual(running, r["levels"], "seed %d" % seed)
            total += len(want)
        self.assertGreater(total, 30, "随机样本里得真有迁移，否则这组对照是空的")


class LadderCli(unittest.TestCase):
    def _world(self, doc=None):
        d = tempfile.mkdtemp(prefix="ladder-test-")
        self.addCleanup(shutil.rmtree, d, True)
        p = {"base": os.path.join(d, "baseline.json"), "trace": os.path.join(d, "data", "baseline-migration.jsonl"),
             "events": os.path.join(d, "events.jsonl"), "time": os.path.join(d, "time.json")}
        self._dump(p["base"], doc or {"note": "结算基线，归 m-w3-settle 独占", "baseline": dict(BASE)})
        self._dump(p["time"], {"version": "1.1", "day": 90, "seq": 0})
        with open(p["events"], "w", encoding="utf-8") as f:
            for e in days(1, 90, lambda x: good(x, "R05")) + days(1, 90, lambda x: harm(x, "R07")):
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
            f.write('{"id": "E9999", "day": 91\n')       # 一条坏行：只计数，不崩
        return p

    @staticmethod
    def _dump(path, obj):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)

    @staticmethod
    def _bytes(path):
        with open(path, "rb") as f:
            return f.read()

    def _run(self, argv, p):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = L.main(argv, base=p["base"], trace=p["trace"], events_path=p["events"], time_path=p["time"])
        return rc, out.getvalue()

    def test_write_back_then_rerun_is_byte_identical(self):
        p = self._world()
        rc, out = self._run([], p)
        self.assertEqual(rc, 0, out)
        self.assertIn("迁移 1 次", out)
        self.assertIn("成对 1 · 纯降 0 · 推迟 0", out)
        self.assertIn("跳过坏行 1", out)
        with open(p["base"], encoding="utf-8") as f:
            doc = json.load(f)
        self.assertEqual(list(doc), ["note", "baseline", "_meta"], "保留原键，只追加 _meta")
        self.assertEqual(doc["note"], "结算基线，归 m-w3-settle 独占")
        self.assertEqual(list(doc["baseline"]), IDS)
        self.assertEqual(doc["baseline"], dict(BASE, R05=52, R07=30), "只改迁移过的区")
        self.assertEqual(doc["_meta"], {"last_ladder_day": 90, "seed": BASE})
        with open(p["trace"], encoding="utf-8") as f:
            lines = [json.loads(x) for x in f.read().splitlines()]
        self.assertEqual([(m["day"], m["up"], m["down"]) for m in lines], [(90, "R05", "R07")])
        self.assertTrue(all(list(m) == L.TRACE_KEYS for m in lines))
        first = (self._bytes(p["base"]), self._bytes(p["trace"]))
        self.assertEqual(first[1].count(b"\n"), 1)

        rc, out2 = self._run([], p)                       # 再跑：逐字节一致
        self.assertEqual(rc, 0, out2)
        self.assertIn("改 0 块区", out2)
        self.assertEqual((self._bytes(p["base"]), self._bytes(p["trace"])), first)

        with open(p["events"], "a", encoding="utf-8") as f:      # 世界又走了 30 天
            for e in days(91, 120, lambda x: good(x, "R05")) + days(91, 120, lambda x: harm(x, "R07")):
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
        self._dump(p["time"], {"version": "1.1", "day": 120, "seq": 0})
        rc, out3 = self._run(["--dry-run"], p)
        self.assertEqual(rc, 0, out3)
        self.assertIn("预演", out3)
        self.assertIn("迁移 2 次", out3)
        self.assertEqual((self._bytes(p["base"]), self._bytes(p["trace"])), first, "--dry-run 不落盘")
        rc, out4 = self._run([], p)
        self.assertEqual(rc, 0, out4)
        self.assertIn("改 2 块区：R05 R07", out4)
        with open(p["base"], encoding="utf-8") as f:
            doc = json.load(f)
        self.assertEqual(doc["baseline"], dict(BASE, R05=55, R07=27))
        self.assertEqual(doc["_meta"]["last_ladder_day"], 120)
        self.assertEqual(doc["_meta"]["seed"], BASE)
        self.assertEqual(self._bytes(p["trace"]).count(b"\n"), 2)

    def test_write_back_leaves_unrelated_values_alone(self):
        p = self._world()
        self.assertEqual(self._run([], p)[0], 0)
        with open(p["base"], encoding="utf-8") as f:
            doc = json.load(f)
        doc["baseline"]["R01"] = 70                  # 没迁移过的区：手调保留
        doc["baseline"]["R05"] = 60                  # 迁移过的区：阶梯说了算，手调会被算回去
        self._dump(p["base"], doc)
        self.assertEqual(self._run([], p)[0], 0)
        with open(p["base"], encoding="utf-8") as f:
            doc = json.load(f)
        self.assertEqual((doc["baseline"]["R01"], doc["baseline"]["R05"]), (70, 52))
        self.assertEqual(doc["_meta"]["seed"], dict(BASE, R01=70), "没迁移过的区，seed 跟着盘上现值走")

    def test_bad_invocations(self):
        p = self._world()
        rc, out = self._run(["--day", "5"], p)
        self.assertEqual((rc, "用法" in out), (1, True))
        os.remove(p["base"])
        rc, out = self._run([], p)
        self.assertEqual((rc, "baseline" in out), (1, True))
        self.assertFalse(os.path.exists(p["trace"]), "报错时不留半截文件")
        p = self._world({"note": "x", "baseline": dict(BASE), "_meta": {"last_ladder_day": 90}})
        rc, out = self._run([], p)
        self.assertEqual((rc, "_meta.seed" in out), (1, True), out)
        self.assertFalse(os.path.exists(p["trace"]))

    def test_empty_world(self):
        p = self._world()
        open(p["events"], "w").close()
        self._dump(p["time"], {"version": "1.1", "day": 0, "seq": 0})
        rc, out = self._run([], p)
        self.assertEqual(rc, 0, out)
        self.assertIn("没有可用事件", out)
        with open(p["base"], encoding="utf-8") as f:
            self.assertEqual(json.load(f)["_meta"], {"last_ladder_day": 0, "seed": BASE})
        self.assertEqual(os.path.getsize(p["trace"]), 0)
        os.remove(p["time"])
        rc, out = self._run([], p)                   # 没有时钟：以第 0 天为准
        self.assertEqual(rc, 0, out)

    def test_real_world_replay_is_zero_sum(self):
        """把当前世界原样拷到临时目录，跑真实脚本两遍 + validate；正本一个字节都不动。

        断言（B44）：
          1. 零和：成对迁移不改总和，纯降只减不增 → 最终总和 = 初始 − 3×纯降笔数，且不增。
          2. 没有"六区以上 growing"：用 settle.fold_state 复算九区状态，growing < 6。
        打印迁移对数与九区最终基线（第 818 天真实快照）。
        """
        if not os.path.exists(REAL_BASE):
            self.fail("世界未初始化（缺 baseline.json）：先跑 python tools/setup.py")
        before = self._bytes(REAL_BASE)

        def ignore(path, names):
            drop = [n for n in names if n in ("__pycache__", "node_modules", ".git")]
            if os.path.normpath(path) == os.path.normpath(os.path.join(ROOT, "modules", "m-p1-resident", "data")):
                drop.append("behavior")              # 1GB+ 的行为快照，validate 用不到
            return drop

        tmp = tempfile.mkdtemp(prefix="ladder-real-")
        self.addCleanup(shutil.rmtree, tmp, True)
        dst = os.path.join(tmp, "silicon-earth")
        shutil.copytree(ROOT, dst, ignore=ignore)

        def py(*args):
            return subprocess.run([sys.executable] + list(args), cwd=dst, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=600)

        def rel(name):
            return os.path.join(dst, "modules", "m-w3-settle", "data", name)

        with open(os.path.join(dst, "modules", "m-w2-clock", "data", "time.json"), encoding="utf-8") as f:
            today = json.load(f)["day"]
        with open(REAL_BASE, encoding="utf-8") as f:
            orig = json.load(f)
        p1 = py("modules/m-w3-settle/ladder.py")
        self.assertEqual(p1.returncode, 0, p1.stdout + p1.stderr)
        self.assertIn("第 %d 天" % today, p1.stdout)
        first = (self._bytes(rel("baseline.json")), self._bytes(rel("baseline-migration.jsonl")))
        with open(rel("baseline.json"), encoding="utf-8") as f:
            doc = json.load(f)
        self.assertEqual(list(doc)[:len(orig)], list(orig), "原有顶层键原序保留")
        self.assertEqual(list(doc["baseline"]), list(orig["baseline"]), "区的键不增不减")
        self.assertEqual(doc.get("_meta", {}).get("last_ladder_day"), today)
        self.assertEqual(doc["_meta"]["seed"], orig["_meta"]["seed"] if "_meta" in orig else orig["baseline"])

        with open(rel("baseline-migration.jsonl"), encoding="utf-8") as f:
            rows = [json.loads(x) for x in f.read().splitlines()]
        self.assertTrue(all(list(m) == L.TRACE_KEYS for m in rows))
        pairs = [m for m in rows if m["up"] and m["down"]]
        downs = [m for m in rows if not m["up"]]
        deferred = [m for m in rows if m["up"] and not m["down"]]
        self.assertIn("迁移 %d 次" % len(rows), p1.stdout)

        # 1 零和：成对不改总和，纯降只减不增
        total0, total1 = sum(orig["baseline"].values()), sum(doc["baseline"].values())
        self.assertEqual(total1, total0 - 3 * len(downs), "总和只被纯降拉低，成对迁移严格不变")
        self.assertLessEqual(total1, total0, "结构位只能整体变差，不能整体变好")

        # 2 没有"六区以上 growing"：用 settle 的折叠公式复算（同一份事件流 + 新基线）
        regions = S.read_json(os.path.join(dst, "modules", "m-w1-regions", "data", "regions.json"))["regions"]
        bands = {k: v for k, v in S.read_json(os.path.join(dst, "CONTRACTS", "world.schema.json"))["state_bands"].items()
                 if k != "note"}
        pos, _, _ = S.fold_state(regions, doc["baseline"],
                                 os.path.join(dst, "modules", "m-w2-clock", "data", "events.jsonl"))
        states = {r["id"]: S.band_of(S.clamp(pos[r["id"]]), bands) for r in regions}
        growing = [rid for rid, st in states.items() if st == "growing"]
        print("\n真实回放（第 %d 天）：成对 %d · 纯降 %d · 推迟 %d · 基线总和 %d → %d · growing %d 区（%s）"
              % (today, len(pairs), len(downs), len(deferred), total0, total1, len(growing),
                 " ".join(growing) or "无"))
        print("  九区最终基线：" + " ".join("%s=%d" % (rid, doc["baseline"][rid]) for rid in doc["baseline"]))
        self.assertLess(len(growing), 6, "不许再出现六区以上 growing（D15 复发的样子）")

        p2 = py("modules/m-w3-settle/ladder.py")
        self.assertEqual(p2.returncode, 0, p2.stdout + p2.stderr)
        self.assertEqual((self._bytes(rel("baseline.json")), self._bytes(rel("baseline-migration.jsonl"))), first,
                         "副本第二跑与首跑逐字节一致")
        v = py("tools/world_ops.py", "validate")
        self.assertEqual(v.returncode, 0, v.stdout + v.stderr)
        g = subprocess.run(["git", "check-ignore", "-q", TRACE_REL], cwd=ROOT, capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
        self.assertEqual(g.returncode, 0, TRACE_REL + " 没被 .gitignore 挡住（trace 不进 git）")
        self.assertEqual(self._bytes(REAL_BASE), before, "测试不许改正本 baseline.json")


if __name__ == "__main__":
    unittest.main(verbosity=2)
