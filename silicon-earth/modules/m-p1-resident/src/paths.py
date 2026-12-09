# -*- coding: utf-8 -*-
"""m-p1-resident · 路径单一真源

任何模块内代码都从这里取路径，不要再各自 os.path.join 拼。
换布局只改这一处。
"""
import os

SRC = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(SRC)
ROOT = os.path.dirname(os.path.dirname(MODULE))


def _env_path(key, default):
    """W1 隔离测试用：环境变量可指向临时世界；不设时全部回落到生产路径。"""
    return os.environ.get(key) or default


DATA = _env_path("SILICON_RESIDENT_DATA", os.path.join(MODULE, "data"))
PARTS = os.path.join(DATA, "regions")
PEOPLE = _env_path("SILICON_PEOPLE", os.path.join(DATA, "people.json"))
SEED = _env_path("SILICON_SEED", os.path.join(DATA, "seed.json"))
MEMORY = _env_path("SILICON_MEMORY", os.path.join(DATA, "memory.json"))
BONDS = _env_path("SILICON_BONDS", os.path.join(DATA, "bonds.json"))
BEHAVIOR = os.path.join(DATA, "behavior")
ORIGIN = os.path.join(DATA, "origin-map.json")
SEED27 = os.path.join(DATA, "people.seed27.json")

# 只读的外部输入
EVENTS = _env_path("SILICON_EVENTS", os.path.join(ROOT, "modules", "m-w2-clock", "data", "events.jsonl"))
# 世界公开时间（m-w2-clock 独占写）。居民用它判断「今天是第几天」——
# 这是所有人都知道的公共信息，不是全知视角（AGENT-DESIGN §6）。
TIME = _env_path("SILICON_TIME", os.path.join(ROOT, "modules", "m-w2-clock", "data", "time.json"))
REGIONS = _env_path("SILICON_REGIONS", os.path.join(ROOT, "modules", "m-w1-regions", "data", "regions.json"))
STATE = _env_path("SILICON_STATE", os.path.join(ROOT, "modules", "m-w3-settle", "data", "state.json"))

# 户籍导入源（默认；可用环境变量 SILICON_CENSUS 覆盖）
CENSUS_SRC = os.environ.get(
    "SILICON_CENSUS",
    os.path.join(ROOT, "..", "life", "BigLife", "census", "export", "citizens-light.jsonl"),
)
