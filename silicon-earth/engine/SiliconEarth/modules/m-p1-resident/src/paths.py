# -*- coding: utf-8 -*-
"""m-p1-resident · 路径单一真源

任何模块内代码都从这里取路径，不要再各自 os.path.join 拼。
换布局只改这一处。
"""
import os

SRC = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(SRC)
ROOT = os.path.dirname(os.path.dirname(MODULE))

DATA = os.path.join(MODULE, "data")
PARTS = os.path.join(DATA, "regions")
PEOPLE = os.path.join(DATA, "people.json")
SEED = os.path.join(DATA, "seed.json")
MEMORY = os.path.join(DATA, "memory.json")
BONDS = os.path.join(DATA, "bonds.json")
BEHAVIOR = os.path.join(DATA, "behavior")
ORIGIN = os.path.join(DATA, "origin-map.json")
SEED27 = os.path.join(DATA, "people.seed27.json")

# 只读的外部输入
EVENTS = os.path.join(ROOT, "modules", "m-w2-clock", "data", "events.jsonl")
# 世界公开时间（m-w2-clock 独占写）。居民用它判断「今天是第几天」——
# 这是所有人都知道的公共信息，不是全知视角（AGENT-DESIGN §6）。
TIME = os.path.join(ROOT, "modules", "m-w2-clock", "data", "time.json")
REGIONS = os.path.join(ROOT, "modules", "m-w1-regions", "data", "regions.json")
STATE = os.path.join(ROOT, "modules", "m-w3-settle", "data", "state.json")

# 户籍导入源（默认；可用环境变量 SILICON_CENSUS 覆盖）
CENSUS_SRC = os.environ.get(
    "SILICON_CENSUS",
    os.path.join(ROOT, "..", "life", "BigLife", "census", "export", "citizens-light.jsonl"),
)
