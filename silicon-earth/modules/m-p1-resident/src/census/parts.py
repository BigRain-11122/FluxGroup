# -*- coding: utf-8 -*-
"""m-p1-resident.census · 分区分片与合并

people.json 是生成物（不进 git）；真源是 data/regions/Rxx.json（每区一份，diff 只落在被改的区）。

写盘纪律（AD-008，对齐 migrate-needs）：
  · split 默认【预演】：只报拟写分区与人数、和现有文件的差异，一个字节不写；
    真写 data/regions/ 要 --apply --yes 双开关（户籍真源，见 AUTO-DRIVE §三禁止清单）。
  · merge 写的是生成物 people.json（非源数据），保留直接写，但支持 --people-out 改道（测试用）。
  · 两者都支持 --parts-out/--parts-dir 改道目录：测试不再 monkeypatch。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import paths  # noqa: E402
from store import dump_json, load_json  # noqa: E402


def _read_part(dirpath, rid):
    return load_json(os.path.join(dirpath, rid + ".json"), None)


def merge(argv=None):
    """分区 → people.json。argv 支持 --parts-dir <目录> --people-out <文件>。"""
    argv = list(sys.argv[1:] if argv is None else argv)
    parts_dir = argv[argv.index("--parts-dir") + 1] if "--parts-dir" in argv else paths.PARTS
    out_path = argv[argv.index("--people-out") + 1] if "--people-out" in argv else paths.PEOPLE
    if not os.path.isdir(parts_dir):
        print("✗ 没有分区目录（先跑 split）")
        return 1
    rows = []
    for name in sorted(os.listdir(parts_dir)):
        if not name.endswith(".json"):
            continue
        rows += (load_json(os.path.join(parts_dir, name), {}) or {}).get("people", [])
    rows.sort(key=lambda p: int(p["id"][1:]))
    dump_json(out_path, {"version": "3.1", "people": rows})
    print(f"✓ 合并 {len(rows)} 人 → {os.path.basename(out_path)}（生成物）")
    return 0


def _plan_split(people):
    groups = {}
    for p in people:
        groups.setdefault(p["region_id"], []).append(p)
    return groups


def split(argv=None):
    """people.json → 分区。默认预演；写源数据需 --apply --yes。"""
    argv = list(sys.argv[1:] if argv is None else argv)
    parts_out = argv[argv.index("--parts-out") + 1] if "--parts-out" in argv else paths.PARTS
    do_apply = "--apply" in argv
    confirmed = "--yes" in argv

    if not os.path.exists(paths.PEOPLE):
        print("✗ 没有 people.json（先跑 merge）")
        return 1
    people = (load_json(paths.PEOPLE, {}) or {}).get("people", [])
    groups = _plan_split(people)

    # 拟写计划 + 与现有文件差异（预演与写盘共用同一份 diff 报告）
    lines, dirty = [], 0
    for rid, rows in sorted(groups.items()):
        cur = _read_part(parts_out, rid)
        if cur is None:
            lines.append("%s=新建 %d 人" % (rid, len(rows)))
            dirty += 1
        elif cur.get("count") != len(rows) or [p.get("id") for p in cur.get("people", [])] != [p.get("id") for p in rows]:
            lines.append("%s=有差异(现有 %s 条 → 拟写 %d 条)" % (rid, cur.get("count"), len(rows)))
            dirty += 1
        else:
            lines.append("%s=%d 人(一致, 不动)" % (rid, len(rows)))
    print("拆分计划：%s" % "、".join(lines))

    if not do_apply:
        print("【预演模式】未写任何文件。确认后经人工批准再跑：split --apply --yes")
        return 0
    if not confirmed:
        print("✗ 拒绝写盘：split --apply 缺 --yes 二次确认（目标是 git 跟踪的户籍真源）。")
        return 2

    os.makedirs(parts_out, exist_ok=True)
    for rid, rows in sorted(groups.items()):
        dump_json(os.path.join(parts_out, rid + ".json"),
                  {"region": rid, "count": len(rows), "people": rows})
    print("✓ 已写 %d 个分区文件（其中拟变更 %d 个）→ %s" % (len(groups), dirty, parts_out))
    return 0
