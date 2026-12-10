# -*- coding: utf-8 -*-
"""m-p1-resident.census · 让 unfinished 兜底可达（迁移 needs；T8，默认不写盘）

背景见 subsidiaries/cph4/subsidiaries/cph4/docs/T8-兜底可达方案.md：12,661 人 needs 全部恰好 2 项，导致兜底规则
`unfinished` 数据上 0% 命中（结构可达、数据不可达，违反白皮书 §9.3 第 5 条）。

这个脚本把一定比例居民的 needs 清空，让兜底重新可达。**默认只预演（dry-run），
不写任何文件**——改户籍源数据必须人工批准（交接停手条件之一）。

安全设计（不许破）：
  · 默认 dry-run：只打印清单 + 兜底预估，一个字节都不写。
  · 真正写盘要同时给 --apply 和 --yes，少一个就退回预演。
  · 抽样确定性：固定种子 + 按 id 升序，任何人重跑得到同一批人。
  · 创始 27 人默认排除（事件与记忆锚点，行为突变最扎眼）；--include-seed27 才纳入。
  · 只改 needs 一个字段，并在同人上写 needs_orig 留就地回滚的退路。
  · 写盘用 store.dump_json（mkstemp 唯一临时名 + os.replace 重试），与全模块同一原子写。

跑法：
  python modules/m-p1-resident/cli.py migrate-needs --ratio 0.10            # 预演，看清单和预估
  python modules/m-p1-resident/cli.py migrate-needs --ratio 0.10 --plan-out <文件>   # 预演并落清单
  # 下面这条才会真的改 data/regions/*.json —— 必须人工批准后才执行：
  python modules/m-p1-resident/cli.py migrate-needs --ratio 0.10 --apply --yes
"""
import copy
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import paths  # noqa: E402
import agent  # noqa: E402
from store import load_json, dump_json, load_people  # noqa: E402

SEED = 20261202
REGIONS = ["R%02d" % i for i in range(1, 10)]


def _region_path(rid):
    return os.path.join(paths.PARTS, "%s.json" % rid)


def _seed27_ids():
    rows = (load_json(paths.SEED27, {}) or {}).get("people", [])
    return {p.get("id") for p in rows if p.get("id")}


def _region_files():
    """按 R01..R09 顺序读入，返回 [(rid, 原对象, people 列表), ...]。"""
    out = []
    for rid in REGIONS:
        p = _region_path(rid)
        if not os.path.exists(p):
            continue
        obj = load_json(p, {}) or {}
        out.append((rid, obj, obj.get("people", [])))
    return out


def pick_ids(all_ids, ratio, exclude):
    ids = sorted(set(all_ids) - exclude)             # 确定序 + 排除集
    k = int(round(len(all_ids) * ratio))             # 比例按全人口计
    k = min(k, len(ids))
    return set(random.Random(SEED).sample(ids, k)) if k else set(), k


def plan(ratio, include_seed27=False):
    """算出要清空哪些人 + 兜底命中预估（纯内存，不写盘）。"""
    files = _region_files()
    all_people = [p for _, _, ppl in files for p in ppl]
    all_ids = [p.get("id") for p in all_people]
    exclude = set() if include_seed27 else _seed27_ids()
    picked, k = pick_ids(all_ids, ratio, exclude)

    sim = copy.deepcopy(all_people)
    by_id = {p["id"]: p for p in sim}
    for pid in picked:
        by_id[pid]["needs"] = []
    memories = load_json(paths.MEMORY, {}) or {}
    bonds = (load_json(paths.BONDS, {}) or {}).get("bonds", [])
    ctx = agent.build_context(memories.get("memories", []), bonds)
    n = len(sim)
    dist = {}
    for p in sim:
        code = agent.next_action(p, memories.get("memories", []), bonds, sim, ctx)["code"]
        dist[code] = dist.get(code, 0) + 1
    return picked, k, dist, n, files, all_people


def write_plan_out(picked, all_people, path):
    """把每个被选中的人的 id / 原 needs 落一份清单（进临时/派生区，供人工核对与回滚）。"""
    import json
    by_id = {p["id"]: p for p in all_people}
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        for pid in sorted(picked):
            f.write(json.dumps({"id": pid, "needs_orig": by_id[pid].get("needs") or []},
                               ensure_ascii=False) + "\n")
    os.replace(tmp, path)


def apply(picked, files):
    """真正写盘：只改 picked 里的 needs，同人写 needs_orig。返回改动人数。"""
    changed = 0
    for rid, obj, ppl in files:
        touched = False
        for p in ppl:
            if p.get("id") in picked and (p.get("needs") or []):
                p["needs_orig"] = list(p.get("needs") or [])
                p["needs"] = []
                touched = True
                changed += 1
        if touched:
            obj["people"] = ppl
            dump_json(_region_path(rid), obj, indent=1)
    return changed


def revert_candidates(files):
    """已迁移、可就地回滚的人（身上留着 needs_orig 的）。"""
    return [p for _, _, ppl in files for p in ppl if "needs_orig" in p]


def revert_apply(files):
    """就地回滚：needs_orig 填回 needs 并删除该字段。返回恢复人数。"""
    changed = 0
    for rid, obj, ppl in files:
        touched = False
        for p in ppl:
            if "needs_orig" in p:
                p["needs"] = list(p.get("needs_orig") or [])
                del p["needs_orig"]
                touched = True
                changed += 1
        if touched:
            obj["people"] = ppl
            dump_json(_region_path(rid), obj, indent=1)
    return changed


def run(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    argv = list(sys.argv[1:] if argv is None else argv)
    ratio = 0.10
    if "--ratio" in argv:
        try:
            ratio = float(argv[argv.index("--ratio") + 1])
        except (ValueError, IndexError):
            print("✗ --ratio 需要一个 0~1 的小数")
            return 2
    if not 0.0 < ratio <= 1.0:
        print("✗ --ratio 需在 (0,1]，收到 %r" % ratio)
        return 2
    do_apply = "--apply" in argv
    confirmed = "--yes" in argv
    include_seed27 = "--include-seed27" in argv
    plan_out = argv[argv.index("--plan-out") + 1] if "--plan-out" in argv else None

    # 回滚分支：把迁移时留下的 needs_orig 填回 needs（方案 §五 的第 2 层就地回滚）
    if "--revert" in argv:
        files = _region_files()
        cands = revert_candidates(files)
        print("可就地回滚 %d 人（身上留有 needs_orig）。" % len(cands))
        if not do_apply:
            print("【预演模式】未写任何文件。确认后经人工批准再跑：migrate-needs --revert --apply --yes")
            return 0
        if not confirmed:
            print("\n【拒绝写盘】--revert --apply 缺 --yes 二次确认，未改任何文件。")
            return 2
        n = revert_apply(files)
        print("\n✓ 已回滚 %d 人：needs 从 needs_orig 恢复，字段已清除。" % n)
        print("  下一步：cli.py merge 重建 people.json，再跑三闸。")
        return 0

    picked, k, dist, n, files, all_people = plan(ratio, include_seed27)
    unf = dist.get("unfinished", 0)
    print("抽样比例 %.0f%% · 目标 %d 人%s · 实际可选中 %d 人"
          % (ratio * 100, k, "（含创始27）" if include_seed27 else "（已排除创始27）", len(picked)))
    print("清空后兜底预估：unfinished %d 人（%.2f%%），其余 %s"
          % (unf, unf * 100.0 / n,
             " ".join("%s=%d" % (c, v) for c, v in sorted(dist.items()) if c != "unfinished")))

    if plan_out:
        write_plan_out(picked, all_people, plan_out)
        print("迁移清单 → %s" % plan_out)

    if not do_apply:
        print("\n【预演模式】未写任何文件。确认无误后经人工批准，"
              "再跑：migrate-needs --ratio %.2f --apply --yes" % ratio)
        return 0
    if not confirmed:
        print("\n【拒绝写盘】--apply 缺 --yes 二次确认，未改任何文件。")
        return 2

    changed = apply(picked, files)
    print("\n✓ 已写盘：%d 人的 needs 清空并写入 needs_orig（regions/R*.json）。" % changed)
    print("  下一步：python modules/m-p1-resident/cli.py merge  重建 people.json，"
          "再跑 selftest + run_all --quick。")
    return 0


if __name__ == "__main__":
    sys.exit(run())
