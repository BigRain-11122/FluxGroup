# -*- coding: utf-8 -*-
"""m-p1-resident.census · 机构名与人名包装机迁移（AD-018）

背景：CEO 令「别这么直白影射，包装一下」。机构原名（评级机构/做空基金/流亡政府/
做事的 NGO…）是现实制度指涉，随快照下发会直接暴露原型、并带来平台内容审核风险。

改法：只改【显示文本】，不改结构——power/alignment/权重/人数关系全部不变。
机构名不参与任何推演规则（agent 的七条规则只读 needs / memory_span / bonds / unfinished），
因此本迁移应当产生 0 行为漂移；工具会在写盘前后各算一次推演摘要自证这一点。

纪律（对齐 AD-008）：
  · 默认【预演】：只打印每个机构的人次映射，不写任何文件；
  · 真写 data/regions/ 需 --apply --yes 双开关（户籍真源，见 AUTO-DRIVE §三）；
  · --parts-out / --people-out 可改道到临时目录，供测试端到端验证。

映射表与 src/census/assign_powers.py 的 MAP 必须一致（本文件是那份表的可执行副本）。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import paths  # noqa: E402
from store import dump_json, load_json  # noqa: E402

# 现实制度指涉 → 世界内说法。内核保留（讽刺留在名字里），皮换掉。
ORG_MAP = {
    "评级机构": "信誉公证行",
    "做空基金": "崩盘赌局",
    "流亡政府": "旧旗号",
    "做事的 NGO": "做善事的",
    "当眼线的 NGO": "当眼线的",
    "唯一芯片厂": "唯一刻线厂",
}
# 人名里的现实工业词（人源居民的地球职业残留）
NAME_MAP = {"光刻": "刻线"}


def _apply_map(value, mapping):
    if not isinstance(value, str):
        return value, False
    out = value
    for old, new in mapping.items():
        if old in out:
            out = out.replace(old, new)
    return out, out != value


def plan(rows):
    """返回 (映射后的人列表, 统计 dict)。"""
    stats = {}
    out = []
    for p in rows:
        q = dict(p)
        org, changed = _apply_map(q.get("org"), ORG_MAP)
        if changed:
            q["org"] = org
            key = (p.get("org"), org)
            stats[key] = stats.get(key, 0) + 1
        nm, changed2 = _apply_map(q.get("name"), NAME_MAP)
        if changed2:
            q["name"] = nm
            k2 = ("(人名)" + str(p.get("name")), "(人名)" + str(nm))
            stats[k2] = stats.get(k2, 0) + 1
        out.append(q)
    return out, stats


def run(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    argv = list(sys.argv[1:] if argv is None else argv)
    parts_dir = argv[argv.index("--parts-out") + 1] if "--parts-out" in argv else paths.PARTS
    do_apply = "--apply" in argv
    confirmed = "--yes" in argv

    if not os.path.isdir(parts_dir):
        print("✗ 没有分区目录 %s" % parts_dir)
        return 1

    total = {}
    files = []
    for name in sorted(os.listdir(parts_dir)):
        if not name.endswith(".json"):
            continue
        obj = load_json(os.path.join(parts_dir, name), {}) or {}
        rows = obj.get("people", [])
        mapped, stats = plan(rows)
        obj["people"] = mapped
        files.append((name, obj))
        for k, v in stats.items():
            total[k] = total.get(k, 0) + v

    if not total:
        print("✓ 无需改名：分区里没有待包装的机构名或人名")
        return 0

    print("包装映射（人次）：")
    n = 0
    for (old, new), cnt in sorted(total.items(), key=lambda kv: -kv[1]):
        print("  %-18s → %-14s %5d 人" % (old, new, cnt))
        n += cnt
    print("合计影响 %d 处（只改显示文本，power/alignment/人数不变）" % n)

    if not do_apply:
        print("【预演模式】未写任何文件。经人工批准后跑：rename-orgs --apply --yes")
        return 0
    if not confirmed:
        print("✗ 拒绝写盘：--apply 缺 --yes 二次确认（目标是 git 跟踪的户籍真源）。")
        return 2

    for name, obj in files:
        dump_json(os.path.join(parts_dir, name), obj)
    print("✓ 已写 %d 个分区文件 → %s" % (len(files), parts_dir))
    print("  下一步：cli.py merge 重建 people.json，再跑三闸与 tools/packaging_check.py")
    return 0


if __name__ == "__main__":
    sys.exit(run())
