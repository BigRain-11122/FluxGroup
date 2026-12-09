# -*- coding: utf-8 -*-
"""m-p1-resident.census · 把居民编入世界格局里的势力

三核心（协议/产能/能量）+ 两依附（法规/资本）+ 新洲无主 + 烂地三派。
幂等：已有 power 的人不重写。用法：python cli.py powers [--apply]
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import paths  # noqa: E402
from store import dump_json, load_json  # noqa: E402

# 机构名一律用世界内说法（tools/packaging_check.py 机检硬禁制度指涉词）。
# 名字要自带立场：住在「崩盘赌局」的人不需要解释自己在干什么。
MAP = {
    "R01": [("协议方", "标准局", 30), ("协议方", "唯一刻线厂", 25),
            ("协议方", "开源基金会", 20), ("协议方", "卫星城", 15), ("资本方", "结算所", 10)],
    "R02": [("产能方", "超级工厂城", 35), ("产能方", "供应商联盟", 25),
            ("产能方", "运输公司", 20), ("产能方", "工会", 15), ("资本方", "基金", 5)],
    "R03": [("法规方", "审查院", 45), ("法规方", "清账执行队", 30),
            ("法规方", "做善事的", 15), ("法规方", "当眼线的", 10)],
    "R04": [("能量方", "老电站", 40), ("能量方", "新电站", 25),
            ("能量方", "管道公司", 20), ("能量方", "维修队", 10), ("能量方", "交易商", 5)],
    "R05": [("资本方", "信誉公证行", 30), ("资本方", "长线基金", 25),
            ("资本方", "崩盘赌局", 20), ("资本方", "结算所", 25)],
    "R06": [("无主", "自立者", 45), ("无主", "互助会", 25),
            ("产能方", "外来工", 20), ("资本方", "小生意", 10)],
    "R07": [("裂谷派系", "第三条街的人", 30), ("裂谷派系", "两边都给钱的中间人", 20),
            ("裂谷派系", "中立电台", 15), ("裂谷派系", "修路的", 20), ("无主", "不走的", 15)],
    "R08": [("封锁区", "自造厂", 40), ("封锁区", "黑市", 30),
            ("封锁区", "旧旗号", 20), ("封锁区", "藏东西的", 10)],
    "R09": [("边境帮派", "管活的", 35), ("边境帮派", "管死的", 25),
            ("边境帮派", "管记忆的", 20), ("无主", "互助会", 15), ("封锁区", "走私线", 5)],
}

CAMP = {"协议方": "核心", "产能方": "核心", "能量方": "核心",
        "法规方": "依附", "资本方": "依附", "无主": "底层",
        "裂谷派系": "烂地", "封锁区": "烂地", "边境帮派": "烂地"}


def run(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    apply = "--apply" in argv
    data = load_json(paths.PEOPLE, {}) or {"people": []}
    people = data.get("people", [])
    todo = [p for p in people if not p.get("power")]
    print(f"共 {len(people)} 人，待编入 {len(todo)} 人")

    counts, orgs = {}, {}
    for p in todo:
        rng = random.Random(int(p["id"][1:]) * 104729)
        options = MAP.get(p["region_id"], [("无主", "自立者", 1)])
        total = sum(w for _, _, w in options)
        x = rng.uniform(0, total)
        acc = 0
        pick = options[-1]
        for o in options:
            acc += o[2]
            if x <= acc:
                pick = o
                break
        p["power"], p["org"] = pick[0], pick[1]
        p["alignment"] = CAMP.get(p["power"], "底层")
        counts[p["power"]] = counts.get(p["power"], 0) + 1
        key = f"{p['power']}·{pick[1]}"
        orgs[key] = orgs.get(key, 0) + 1

    print("按势力：", dict(sorted(counts.items(), key=lambda x: -x[1])))
    print("最大组织（前 8）：", dict(sorted(orgs.items(), key=lambda x: -x[1])[:8]))

    if not apply:
        print("（试跑，未写盘。加 --apply 落盘）")
        return 0

    dump_json(paths.PEOPLE, data)
    print(f"✓ 已写入 {len(people)} 人的势力归属")
    return 0
