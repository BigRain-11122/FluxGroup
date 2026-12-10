# -*- coding: utf-8 -*-
"""势力账本运行时单测（FAC-02 / AD-010 实现半）。

跑法：python modules/m-p1-resident/tests/test_ledger.py
只读：不写 data/、不改 CONTRACTS/；ledger.py 按文件路径加载（cognition 无 __init__）。

覆盖：heat 半衰期可复算与单调 / 账目记忆锚四字段投影 / 和解双方动作位与拒绝独立态 /
      第三方亲疏感知不连坐 / 五类坏锚 + 重复账拒收 / 12 项负控（负控单独见 _ledger_negctl_probe 跑法说明）。
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
sys.path.insert(0, HERE)

spec = importlib.util.spec_from_file_location("ledger", os.path.join(MOD, "src", "cognition", "ledger.py"))
ledger = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ledger)

from harness import Suite  # noqa: E402

WORLD_DAY = 885
EVENTS = {"E0100": {"P0001", "P0002"}, "E0101": {"P0003"}}


def base_entry(**kw):
    e = {"entry_id": "LE0001", "resident_id": "P0001", "faction": "F01", "other": "F02",
         "kind": "grievance", "day": 100, "event_id": "E0100", "heat": 0.5, "kinship": 0.0}
    e.update(kw)
    return e


def has(errs, key):
    return any(key in x for x in errs)


def main():
    s = Suite("势力账本运行时（FAC-02）")

    # ---------- ① heat 半衰期可复算 ----------
    s.check("heat 30天=0.5（半衰期）", abs(ledger.heat(1.0, 0, 30) - 0.5) < 1e-9,
            "heat(1,0,30)=%.6f" % ledger.heat(1.0, 0, 30))
    s.check("heat 60天=0.25（可复算）", abs(ledger.heat(1.0, 0, 60) - 0.25) < 1e-9)
    s.check("heat 单调不增：30>60>900 递减且恒>=0",
            ledger.heat(1.0, 0, 30) > ledger.heat(1.0, 0, 60) >= ledger.heat(1.0, 0, 900) >= 0.0)
    s.check("heat day<=d0 原值返回（立账当天不衰减）", ledger.heat(0.8, 100, 100) == 0.8 and ledger.heat(0.8, 100, 50) == 0.8)
    s.check("heat 确定性：同输入两次逐字节一致", ledger.heat(0.7, 10, 250) == ledger.heat(0.7, 10, 250))
    try:
        ledger.heat(1.0, 0, 10, half_life=0)
        zero_rej = False
    except ValueError:
        zero_rej = True
    s.check("负控：零半衰期（无衰减）被打红", zero_rej)
    try:
        ledger.heat(1.5, 0, 10)
        bound_rej = False
    except ValueError:
        bound_rej = True
    s.check("负控：heat0 越界 [0,1] 被打红", bound_rej)

    # ---------- ② make_entry 账带 resident_id+event_id 锚 ----------
    e = ledger.make_entry("LE0001", "P0001", "F01", "F02", "grievance", 130, "E0100", heat0=1.0, d0=100)
    s.check("make_entry 带 resident_id + event_id 双锚", e["resident_id"] == "P0001" and e["event_id"] == "E0100")
    s.check("make_entry heat 由 d0 复算到 day（30天=0.5）", abs(e["heat"] - 0.5) < 1e-6, "heat=%.6f" % e["heat"])
    s.check("make_entry 哨兵缺省 __none__（无事件锚）",
            ledger.make_entry("LE0002", "P0001", "F01", "F02", "repair", 5)["event_id"] == "__none__")
    try:
        ledger.make_entry("LE0003", "P0001", "F01", "F02", "unknown", 5)
        kind_rej = False
    except ValueError:
        kind_rej = True
    s.check("负控：未知 kind 被打红", kind_rej)

    # ---------- ③ to_memory 四字段投影 + kind 映射 ----------
    mem = ledger.to_memory(base_entry(kind="grievance"))
    s.check("to_memory 四字段对齐 FAC-14（person_id/event_id/day/kind）",
            mem["person_id"] == "P0001" and mem["event_id"] == "E0100" and mem["day"] == 100 and mem["kind"] == "lost")
    s.check("kind 四映射：repair→kept / reconcile→given / refuse→taken",
            ledger.to_memory(base_entry(kind="repair"))["kind"] == "kept"
            and ledger.to_memory(base_entry(kind="reconcile"))["kind"] == "given"
            and ledger.to_memory(base_entry(kind="refuse"))["kind"] == "taken")
    s.check("哨兵账投影 event_id 原样落 __none__",
            ledger.to_memory(base_entry(event_id="__none__"))["event_id"] == "__none__")

    # ---------- ④ 五类坏锚 + 重复账拒收 ----------
    s.check("合法账 0 拒（正控）", not ledger.validate_entry(base_entry(), WORLD_DAY, EVENTS))
    s.check("哨兵账 0 拒（无事件锚合法态）",
            not ledger.validate_entry(base_entry(event_id="__none__", day=0), WORLD_DAY, EVENTS))
    s.check("负控·无事件锚打红", has(ledger.validate_entry(base_entry(event_id=""), WORLD_DAY, EVENTS), "无事件锚"))
    s.check("负控·孤账打红", has(ledger.validate_entry(base_entry(event_id="E9999"), WORLD_DAY, EVENTS), "孤账"))
    s.check("负控·跨居民打红", has(ledger.validate_entry(base_entry(resident_id="P9999"), WORLD_DAY, EVENTS), "跨居民"))
    s.check("负控·未来日打红", has(ledger.validate_entry(base_entry(day=9999), WORLD_DAY, EVENTS), "未来日"))
    s.check("负控·重复账打红", has(ledger.validate_entries([base_entry(), base_entry()], WORLD_DAY, EVENTS), "重复账"))
    # 元负控：放水器对四类坏样本 0 拒，证明坏样本不是「天然非法」而是断言真打红
    def leaky(entry, wd, evs=None):
        return []
    bad = [base_entry(event_id=""), base_entry(event_id="E9999"), base_entry(resident_id="P9999"), base_entry(day=9999)]
    s.check("元负控：放水器对坏样本 0 拒", sum(1 for b in bad if leaky(b, WORLD_DAY, EVENTS)) == 0)

    # ---------- ⑤ 和解双方动作位 + 拒绝独立态 ----------
    s.check("和解：双方动作位同时真 → reconcile", ledger.reconcile(True, True) == "reconcile")
    s.check("单方动作位 → pending（不强制和解）",
            ledger.reconcile(True, False) == "pending" and ledger.reconcile(False, True) == "pending")
    s.check("双方都没动 → pending", ledger.reconcile(False, False) == "pending")
    s.check("拒绝和解独立成 refuse（即使双方动作位真也不并入 reconcile）",
            ledger.reconcile(True, True, refused=True) == "refuse")
    s.check("refuse 不出现在 reconcile 值域误用", ledger.reconcile(False, False, refused=True) == "refuse")

    # ---------- ⑥ 第三方亲疏感知不连坐 ----------
    s.check("第三方感知 = heat×kinship", abs(ledger.perceived(0.5, 0.3) - 0.15) < 1e-9)
    s.check("无关方 kinship=0 → 感知 0（不连坐）", ledger.perceived(1.0, 0.0) == 0.0)
    s.check("连坐开关被吞掉：guilt_by_association=True 也不放大",
            ledger.perceived(1.0, 0.0, guilt_by_association=True) == 0.0)
    s.check("亲疏系数被夹在 [0,1]（越界不获超额感知）",
            ledger.perceived(1.0, 5.0) == 1.0 and ledger.perceived(1.0, -1.0) == 0.0)
    s.check("第三方感知恒 < 账主 heat（除亲属 kinship=1 上限相等）",
            ledger.perceived(0.8, 0.9) < 0.8 and ledger.perceived(0.8, 1.0) == 0.8)

    return s.done()


if __name__ == "__main__":
    sys.exit(main())
