#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_plan_year.py — 一年 730 期排期（每天 2 篇），并标出每期的素材模式。

CEO 2026-12-01「生产一年的稿件，每天 2 篇那种，选题、素材、图片、文稿、标题全部自主」。

一年 = 365 天 × 2 = 730 期。本文件只做**排期与模式标注**，不产内容：
  模式 A（bank）：知识库里能匹配到 ≥3 条带依据事实 → 正常引用
  模式 B（self）：匹配不到 → 走"自足型"（声明不含外部统计，只写结构型计数）

为什么要分模式：本地模型没有联网能力，730 期需要的 ~2190 条事实不可能凭空产生；
把"没有外部依据"的题写成观点/拆解文是诚实的，硬编统计数字才是造假。

输出：subsidiaries/cph4/fleet/social/gzh/YEAR-PLAN.jsonl（每行一期：date/slot/tree/title/question/mode）
"""
from __future__ import annotations

import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = HERE
def _fg_root():
    """仓库根：向上找 .git（2026-12-09 两条线重排后不再数点点）。"""
    import subprocess as _s
    try:
        o = _s.run(["git", "rev-parse", "--show-toplevel"],
                   cwd=os.path.dirname(os.path.abspath(__file__)),
                   capture_output=True, text=True)
        if o.returncode == 0 and o.stdout.strip():
            return o.stdout.strip().replace("/", os.sep)
    except Exception:
        pass
    return os.path.dirname(os.path.abspath(__file__))
ROOT = _fg_root()
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import gzh_factory as F  # noqa: E402

GZH = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "gzh")
QUEUE = os.path.join(GZH, "TASK-QUEUE.json")
OUT = os.path.join(GZH, "YEAR-PLAN.jsonl")

# 每棵树：母题关键词 + 可组合的角度。角度必须是"读者能对上自己车"的切口。
TREES = {
    "PAINT": {
        "obj": ["车顶", "门板", "后翼子板", "前保险杠", "引擎盖", "A 柱"],
        "angle": ["那道高光为什么断", "补漆为什么补不回", "洗车方式在伤它", "阳光下的色差从哪来",
                  "橘皮是工艺写在车上的作业本", "中涂省掉之后", "清漆薄一点和厚一点", "珠光为什么贵"],
    },
    "GLASS": {
        "obj": ["中控屏", "仪表台", "HUD 投影区", "副驾屏", "后视镜", "风挡下沿"],
        "angle": ["反光从哪来", "指纹为什么擦不掉", "黑边骗了你的眼睛", "贴合缝怎么看出工艺",
                  "强光下还能不能读", "深色模式在这里崩", "触控和视线谁先到", "贴膜之后变糊"],
    },
    "DARK": {
        "obj": ["夜间仪表", "导航屏", "倒车影像", "氛围灯", "HUD 夜间", "空调面板"],
        "angle": ["发灰是亮度预算没分层", "第一次开夜路看不清", "调暗和调灰是两件事",
                  "蓝光不是关键", "反光与背光是两笔账", "夜间误触集中在哪", "黑不等于暗",
                  "眼角余光里的那圈亮"],
    },
    "NEV": {
        "obj": ["座舱屏", "空调出风口", "换挡区", "储物格", "座椅控制", "语音入口"],
        "angle": ["补贴退坡之后砍了哪里", "价格战里的减配顺序", "大屏是不是必需品",
                  "座椅变成卖点之后", "语音与大模型的界面代价", "充电时人在车里做什么",
                  "冬季续航焦虑落在哪个键上", "第一批车主的抱怨清单"],
    },
    "GONE": {
        "obj": ["萨博", "土星", "庞蒂亚克", "奥兹莫比尔", "普利茅斯", "大发", "双龙", "悍马"],
        "angle": ["留下的设计今天还在", "一个具体做法为什么没被继承", "它的客户后来买了谁",
                  "工程坚持与商业失败的错位", "那条产品线断在哪一年", "它教会同行的一个取舍",
                  "最不该消失的那一处", "重新做一遍会怎么改"],
    },
    "BRAND": {
        "obj": ["保时捷", "奔驰", "法拉利", "丰田", "本田", "宝马", "奇瑞", "比亚迪"],
        "angle": ["一条设计规则守了多少年", "改款里最不敢动的地方", "入门款与旗舰的差距在哪",
                  "平台共用之后留下了什么", "一个失败车型教了什么", "内饰语言的代际跳跃",
                  "他们怎么处理按键与屏", "同一个功能三家做法"],
    },
}


def expand(target=730, start=None):
    """按 树×物件×角度 生成槽位；不够就用「对比/自检/时间」三种跨树角度补。"""
    start = start or (datetime.date.today() + datetime.timedelta(days=1))
    raw = []
    for tree, spec in TREES.items():
        for obj in spec["obj"]:
            for ang in spec["angle"]:
                raw.append({"tree": tree, "title": "%s：%s" % (obj, ang),
                            "question": "%s为什么会这样？读者该怎么自己看出来？" % obj})
    extra_angles = ["新手第一次会看错什么", "老司机的做法为什么相反", "三年后回头看的代价",
                    "同一件事在便宜车上怎么做", "维修厂的答案和展厅不一样"]
    i = 0
    while len(raw) < target:
        base = raw[i % len(raw)]
        raw.append({"tree": base["tree"], "title": "%s：%s" % (base["title"].split("：")[0],
                                                             extra_angles[i % len(extra_angles)]),
                    "question": base["question"]})
        i += 1
    return raw[:target], start


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description="一年 730 期排期")
    ap.add_argument("--days", type=int, default=365)
    ap.add_argument("--per-day", type=int, default=2)
    ap.add_argument("--start", default=None)
    a = ap.parse_args(argv)
    target = a.days * a.per_day
    start = datetime.date.fromisoformat(a.start) if a.start else None
    slots, start = expand(target, start)
    entries = F.bank_entries()
    rows, bank_n = [], 0
    for i, sl in enumerate(slots):
        day = start + datetime.timedelta(days=i // a.per_day)
        slot = (i % a.per_day) + 1
        mode = "bank" if len(F.match_entries(sl, entries)) >= 3 else "self"
        bank_n += 1 if mode == "bank" else 0
        rows.append({"date": day.isoformat(), "slot": slot, "tree": sl["tree"],
                     "title": sl["title"][:60], "question": sl["question"][:120], "mode": mode})
    with open(OUT, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("排期 %d 期（%d 天 × %d 篇）→ %s" % (len(rows), a.days, a.per_day,
                                           os.path.relpath(OUT, ROOT)))
    print("素材模式：有库依据 %d 期（%.0f%%）｜自足型 %d 期"
          % (bank_n, 100.0 * bank_n / max(1, len(rows)), len(rows) - bank_n))
    print("\n前 6 期样本：")
    for r in rows[:6]:
        print("  %s #%d [%s/%s] %s" % (r["date"], r["slot"], r["tree"], r["mode"], r["title"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
