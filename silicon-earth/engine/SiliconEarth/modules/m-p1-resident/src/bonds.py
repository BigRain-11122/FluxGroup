# -*- coding: utf-8 -*-
"""m-p1-resident · 关系派生 v1.0

从事件流派生「谁帮过谁 / 教过谁 / 负过谁」，不手写、不猜测。

契约（与 engine.py 的模板一致）：
  help / teach  actors = [a, b]，a 是给出的一方，b 是接受的一方
  breach        actors = [a, b]，a 是失约的一方，b 是被负的一方

输出 bonds.json（派生文件，可删可重建，不进 git）：
  {"a": 给出方, "b": 接受方, "helped": n, "taught": n, "breached": n,
   "last_day": d, "last_event": "E0001"}

「欠」不在本文件里造字段：接受方欠给出方一条，由 agent.next 按同一条记录读出来。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import paths  # noqa: E402
from store import dump_json, load_events  # noqa: E402

FIELDS = {"help": "helped", "teach": "taught", "breach": "breached"}


def derive(events_path=None, out_path=None):
    """派生关系。路径可注入（测试用），缺省读模块自己的 data/。"""
    events_path = events_path or paths.EVENTS
    out_path = out_path or paths.BONDS
    idx = {}
    for ev in load_events(events_path):
        field = FIELDS.get(ev.get("type"))
        actors = ev.get("actors") or []
        if not field or len(actors) < 2:
            continue
        a, b = actors[0], actors[1]
        if not a or not b or a == b:
            continue
        key = (a, b)
        rec = idx.get(key)
        if rec is None:
            rec = {"a": a, "b": b, "helped": 0, "taught": 0, "breached": 0,
                   "last_day": 0, "last_event": None}
            idx[key] = rec
        rec[field] += 1
        day = int(ev.get("day") or 0)
        if day >= rec["last_day"]:
            rec["last_day"] = day
            rec["last_event"] = ev.get("id")

    bonds = sorted(idx.values(), key=lambda r: (r["a"], r["b"]))
    dump_json(out_path, {
        "version": "1.0",
        "note": "派生自事件流；删掉重跑即可重建。help/teach 的 a=给出方 b=接受方。",
        "bonds": bonds,
    }, indent=2)
    return {"pairs": len(bonds),
            "help": sum(r["helped"] for r in bonds),
            "teach": sum(r["taught"] for r in bonds),
            "breach": sum(r["breached"] for r in bonds)}


def main(argv=None):
    """命令行入口。支持 --out <文件>：改道输出（测试/灰度用），默认写 data/bonds.json。"""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    argv = list(sys.argv[1:] if argv is None else argv)
    out = argv[argv.index("--out") + 1] if "--out" in argv else None
    if out is not None and not out.lower().endswith(".json"):
        print("✗ --out 需要 .json 文件路径")
        return 2
    s = derive(out_path=out)
    print(f"关系派生完成：{s['pairs']} 对（help {s['help']} · teach {s['teach']} · breach {s['breach']}）→ {out or paths.BONDS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
