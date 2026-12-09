# -*- coding: utf-8 -*-
"""lanes · 车道看板（各司其职 + 信息同步，2026-12-04）

一件事：把"谁在写哪条线、有没有撞车、信息是不是新鲜的"压成**一屏 + 两个机读件**。
  人读：REPORTS/LANES.md        机器读：REPORTS/LANES.json
两份都盖 `generated_at` 与 `head`（sha），所以"准确"可核：看时间戳就知道是不是旧的。

判据（rc）：0 干净 / 1 有告警（信息过期、分支落后、有未提交改动）/ 2 有冲突（两条分支改同一个文件、
或两个模块写集相交——后者由 plan_check 复用判定）。

车道的定义只有一处：PLAN.json 每个模块的 `lane` 字段（A 世界 / B UGC / C 商业 / D 表现引擎 / E 平台）。
一个模块只属于一条车道：跨车道要东西，走文件契约或把活交给那条车道的 owner，不许两头都写。

用法：
  python tools/lanes.py                 # 打印一屏 + 刷新 REPORTS/LANES.{md,json}
  python tools/lanes.py --check         # 只看 rc（给闸用，过期/冲突返回非 0）
  python tools/lanes.py --json          # 只打印机读 JSON
"""
import argparse
import collections
import datetime
import json
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
REPO = os.path.abspath(os.path.join(ROOT, ".."))
PLAN = os.path.join(ROOT, "PLAN.json")
REPORTS = os.path.join(ROOT, "REPORTS")
OUT_MD = os.path.join(REPORTS, "LANES.md")
OUT_JSON = os.path.join(REPORTS, "LANES.json")
MAIN = "silicon-earth"
STALE_MIN = 120          # 看板超过 2 小时没刷新 = 信息不新鲜（告警）
ACTIVE_HOURS = 24        # 24 小时内还有提交的分支算"在飞"；更久的是"陈旧待收口"
LANES = {"A": "世界构建", "B": "UGC", "C": "商业化", "D": "表现引擎", "E": "平台"}


def sh(*args):
    p = subprocess.run(list(args), cwd=REPO, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def sh_root(*args):
    p = subprocess.run(list(args), cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def jload(p, default=None):
    try:
        with open(p, encoding="utf-8-sig") as f:
            return json.load(f)
    except Exception:
        return default


def module_meta():
    out = {}
    mods = os.path.join(ROOT, "modules")
    if not os.path.isdir(mods):
        return out
    for mid in sorted(os.listdir(mods)):
        mj = os.path.join(mods, mid, "module.json")
        if os.path.exists(mj):
            out[mid] = jload(mj, {})
    return out


def git_state():
    _, head = sh("git", "rev-parse", "--short", "HEAD")
    _, branch = sh("git", "rev-parse", "--abbrev-ref", "HEAD")
    _, wt = sh("git", "worktree", "list", "--porcelain")
    worktrees = [ln[len("worktree "):] for ln in (wt or "").splitlines() if ln.startswith("worktree ")]
    _, dirty = sh("git", "status", "--porcelain")
    return {"head": head.strip(), "branch": branch.strip(), "worktrees": worktrees,
            "dirty": [x for x in (dirty or "").splitlines() if x.strip()]}


def unmerged_branches():
    """未合进 silicon-earth 的本地分支（在飞车道都在这里）。"""
    _, out = sh("git", "branch", "--no-merged", MAIN, "--format=%(refname:short)")
    return [b.strip() for b in (out or "").splitlines() if b.strip()]


def branch_facts(b):
    """一条分支的事实。三种形态要分开：
       · 镜像：本地与 origin/<同名> 同 sha —— 它跟随远端，不是谁的在飞工作
       · 异源：与 silicon-earth 没有共同祖先（历史不相干）—— 谈不上领先/落后，只能按路径覆盖
       · 在飞：有共同祖先、本地领先 —— 这才是要合的东西
    """
    _, sha = sh("git", "rev-parse", "--short", b)
    _, when = sh("git", "log", "-1", "--format=%cI", b)
    _, base = sh("git", "merge-base", MAIN, b)
    base = (base or "").strip()
    unrelated = not re.match(r"^[0-9a-f]{40}$", base)
    _, up = sh("git", "rev-parse", "--verify", "-q", "refs/remotes/origin/%s" % b)
    mirror = bool(up.strip()) and (up.strip()[:len((sha or "").strip())] == (sha or "").strip())
    fact = {"branch": b, "sha": (sha or "").strip(), "committed": (when or "").strip(),
            "base": base, "unrelated": unrelated, "mirror": mirror,
            "ahead": 0, "behind": 0, "files": []}
    if unrelated:
        return fact
    _, ahead = sh("git", "rev-list", "--count", "%s..%s" % (MAIN, b))
    _, behind = sh("git", "rev-list", "--count", "%s..%s" % (b, MAIN))
    fact["ahead"] = int((ahead or "0").strip() or 0)
    fact["behind"] = int((behind or "0").strip() or 0)
    _, files = sh("git", "diff", "--name-only", base, b, "--")
    fact["files"] = [f for f in (files or "").splitlines() if f.strip()]
    return fact


def lane_of_branch(b, mods, rows=None, files=None):
    """先看分支名（feat/<lane>-…、codex/<lane>-…）；看不出就按改动路径反推：
    若 80% 以上改动落在同一条车道模块的 writes 里，就归那条车道。"""
    name = b.split("/")[-1]
    for lane in LANES:
        if name.lower().startswith(lane.lower() + "-") or name.lower().startswith(lane.lower() + "_"):
            return lane, "branch-name"
    if rows and files:
        hits = collections.Counter()
        for f in files:
            norm = f.replace("\\", "/")
            for mid, meta in mods.items():
                for w in (meta.get("writes") or []):
                    w = w.rstrip("/")
                    if norm == w or norm.startswith(w + "/"):
                        lane = (rows.get(mid) or {}).get("lane")
                        hits[lane] += 1
                        break
        if hits:
            lane, n = hits.most_common(1)[0]
            if lane and n >= 0.8 * len(files):
                return lane, "paths"
    return None, "-"


def is_active(f):
    """最近 24 小时还有提交 = 在飞；更早 = 陈旧（仍然没合，但不是"正在动"）。"""
    if not f.get("committed"):
        return False
    try:
        t = datetime.datetime.fromisoformat(f["committed"].replace("Z", "+00:00"))
    except Exception:
        return False
    now = datetime.datetime.now(t.tzinfo) if t.tzinfo else datetime.datetime.now()
    return (now - t).total_seconds() <= ACTIVE_HOURS * 3600


def main(argv):
    ap = argparse.ArgumentParser(description="车道看板")
    ap.add_argument("--check", action="store_true", help="只算 rc，不写文件")
    ap.add_argument("--json", action="store_true", help="只打印机读 JSON")
    args = ap.parse_args(argv)

    plan = jload(PLAN, {}) or {}
    mods = module_meta()
    rows = {r.get("id"): r for r in (plan.get("modules") or [])}
    g = git_state()

    missing_lane = [mid for mid in mods if (rows.get(mid, {}).get("lane") not in LANES)]
    lanes = collections.OrderedDict((k, {"name": v, "modules": [], "in_flight": [], "owners": set()})
                                    for k, v in LANES.items())
    for mid, meta in mods.items():
        r = rows.get(mid, {})
        lane = r.get("lane")
        if lane in lanes:
            lanes[lane]["modules"].append(mid)
            if r.get("owner"):
                lanes[lane]["owners"].add(r.get("owner"))
            if r.get("state") == "in_flight":
                lanes[lane]["in_flight"].append(mid)

    branches = [branch_facts(b) for b in unmerged_branches()]
    for f in branches:
        f["lane"], f["why"] = lane_of_branch(f["branch"], mods, rows, f["files"])
        f["active"] = is_active(f)
    flying = [f for f in branches if not f["mirror"] and not f["unrelated"] and f["ahead"] > 0]
    active = [f for f in flying if f["active"]]
    stale = [f for f in flying if not f["active"]]
    mirrors = [f for f in branches if f["mirror"]]
    unrelated = [f for f in branches if f["unrelated"] and not f["mirror"]]

    # ---- 冲突：**在飞（24h 内有提交）**的两条分支改同一个文件 = 合并时必撞
    #      两条都陈旧的不算撞车，只提示收口（否则历史遗留分支会让看板永远红）
    conflicts, overlaps_stale = [], []
    for i in range(len(flying)):
        for j in range(i + 1, len(flying)):
            a, b = flying[i], flying[j]
            shared = sorted(set(a["files"]) & set(b["files"]))
            if not shared:
                continue
            item = {"a": a["branch"], "b": b["branch"], "files": shared[:8], "count": len(shared)}
            (conflicts if (a["active"] or b["active"]) else overlaps_stale).append(item)

    # ---- 未提交改动按车道归堆：两条车道同时有脏文件 = 撞车风险
    dirty_by_lane = collections.Counter()
    unknown_dirty = []
    for ln in g["dirty"]:
        path = ln[3:].strip().strip('"')
        hit = None
        for mid, meta in mods.items():
            for w in (meta.get("writes") or []):
                w = w.rstrip("/")
                norm = path.replace("\\", "/")
                if norm == w or norm.startswith(w + "/"):
                    hit = rows.get(mid, {}).get("lane")
                    break
            if hit:
                break
        if hit:
            dirty_by_lane[hit] += 1
        else:
            unknown_dirty.append(path)
    if len(dirty_by_lane) > 1:
        conflicts.append({"kind": "dirty-multi-lane", "lanes": dict(dirty_by_lane)})

    # ---- plan_check 复用（写集相交/在飞/机器）
    p_rc, p_out = sh_root(sys.executable, os.path.join(ROOT, "tools", "plan_check.py"))
    plan_tail = (p_out or "").strip().splitlines()[-1] if (p_out or "").strip() else ""

    # ---- 新鲜度与提醒（只对在飞分支说事；镜像/异源分支另有说明）
    now = datetime.datetime.now()
    warns = []
    if missing_lane:
        warns.append("这些模块没标 lane（PLAN.json 加 lane 字段）：%s" % "、".join(missing_lane[:6]))
    for f in flying:
        if f["lane"] is None:
            warns.append("%s 未标车道（建议命名 feat/<a|b|c|d|e>-<topic>）" % f["branch"])
        if f["behind"] > 0:
            warns.append("%s 落后 %s %d 个提交（合入前先 rebase 或让集成席处理）" % (f["branch"], MAIN, f["behind"]))
        if f["ahead"] > 12:
            warns.append("%s 已攒 %d 个提交没合（信息会失真，尽快交付）" % (f["branch"], f["ahead"]))
        if not f["active"]:
            warns.append("%s 已陈旧（最后提交 %s），要么合要么删——留着会让看板一直报撞车"
                         % (f["branch"], (f["committed"] or "?")[:16].replace("T", " ")))
    for o in overlaps_stale:
        warns.append("两条陈旧分支重叠 %d 个文件（%s × %s）：收口优先于合并"
                     % (o["count"], o["a"], o["b"]))
    if len(g["dirty"]) > 0 and not dirty_by_lane:
        warns.append("主树有 %d 处未提交改动（不属任何模块 writes，需人工确认归属）" % len(g["dirty"]))
    if len(flying) > int((plan.get("limits") or {}).get("in_flight_max", 4)):
        warns.append("在飞分支 %d 条 > 上限：验收会排队，等于假并行" % len(flying))

    rc = 2 if conflicts or p_rc == 2 else (1 if warns or p_rc == 1 else 0)

    board = {
        "generated_at": now.strftime("%Y-%m-%d %H:%M:%S"),
        "head": g["head"], "branch": g["branch"], "main": MAIN,
        "stale_minutes_threshold": STALE_MIN,
        "lanes": [{"lane": k, "name": v["name"], "modules": v["modules"],
                   "in_flight": v["in_flight"], "owners": sorted(v["owners"])}
                  for k, v in lanes.items()],
        "in_flight_branches": flying,
        "mirror_branches": [{"branch": f["branch"], "sha": f["sha"]} for f in mirrors],
        "unrelated_branches": [{"branch": f["branch"], "sha": f["sha"]} for f in unrelated],
        "dirty": {"by_lane": dict(dirty_by_lane), "unknown": unknown_dirty[:12], "count": len(g["dirty"])},
        "conflicts": conflicts,
        "warnings": warns,
        "plan_check": {"rc": p_rc, "tail": plan_tail},
        "rc": rc,
    }
    if args.json:
        print(json.dumps(board, ensure_ascii=False, indent=2))
    else:
        print("车道看板 · %s · 主树 %s@%s" % (board["generated_at"], board["branch"], board["head"]))
        for L in board["lanes"]:
            print("  %s %-6s 模块 %-2d 在飞 %d  owner %s"
                  % (L["lane"], L["name"], len(L["modules"]), len(L["in_flight"]),
                     "、".join(L["owners"]) if L["owners"] else "—"))
        print("  —— 在飞分支 %d 条（其中 24h 内有提交 %d 条）" % (len(flying), len(active)))
        if not flying:
            print("  （没有在飞分支：都合完了）")
        for f in flying:
            print("  %-34s %s  车道 %-2s  领先 %-2d 落后 %-2d  改动 %d 文件  %s  提交于 %s"
                  % (f["branch"], f["sha"], f["lane"] or "?", f["ahead"], f["behind"],
                     len(f["files"]), "活跃" if f["active"] else "陈旧",
                     f["committed"][:16].replace("T", " ")))
        if mirrors or unrelated:
            print("  —— 镜像/异源分支 %d 条（跟随远端或历史不相干，不参与撞车判定）：%s"
                  % (len(mirrors) + len(unrelated),
                     "、".join(x["branch"] for x in (mirrors + unrelated))[:120]))
        for c in conflicts:
            print("  ✗ 撞车：%s 与 %s 同改 %d 个文件（例：%s）"
                  % (c["a"], c["b"], c["count"], "、".join(c["files"][:3])))
        if dirty_by_lane and len(dirty_by_lane) > 1:
            print("  ✗ 撞车：多条车道同时有未提交改动 %s" % dict(dirty_by_lane))
        for w in warns:
            print("  ! " + w)
        print("  plan_check：%s" % plan_tail)

    if args.check:
        return rc
    os.makedirs(REPORTS, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8", newline="\n") as f:
        json.dump(board, f, ensure_ascii=False, indent=2)
    lines = ["# 车道看板（机器生成，别手改）", "",
             "> %s · 主树 %s@%s · 重生成：`python tools/lanes.py`" % (board["generated_at"], board["branch"], board["head"]),
             "", "| 车道 | 名称 | 模块 | 在飞 | owner |", "|---|---|---|---|---|"]
    for L in board["lanes"]:
        lines.append("| %s | %s | %d | %s | %s |" % (L["lane"], L["name"], len(L["modules"]),
                     "、".join(L["in_flight"]) or "—", "、".join(L["owners"]) or "—"))
    lines += ["", "## 在飞分支", ""]
    if not flying:
        lines.append("无（都合完了）。")
    else:
        lines += ["| 分支 | sha | 车道 | 领先/落后 | 改动 | 提交时间 |", "|---|---|---|---|---|---|"]
        for f in flying:
            lines.append("| `%s` | %s | %s | %d/%d | %d | %s |"
                         % (f["branch"], f["sha"], f["lane"] or "?", f["ahead"], f["behind"],
                            len(f["files"]), f["committed"][:16].replace("T", " ")))
    if mirrors or unrelated:
        lines += ["", "## 镜像 / 异源分支（不参与撞车判定）", ""]
        for f in mirrors + unrelated:
            lines.append("- `%s` %s %s" % (f["branch"], f["sha"],
                                           "（跟随远端）" if f["mirror"] else "（与主分支无共同祖先，只能按路径覆盖）"))
    lines += ["", "## 撞车 / 告警", ""]
    if not conflicts and not warns:
        lines.append("无。")
    for c in conflicts:
        if c["kind"] == "branch-file-overlap":
            lines.append("- ✗ **撞车**：`%s` 与 `%s` 同改 %d 个文件：%s"
                         % (c["a"], c["b"], c["count"], "、".join("`%s`" % x for x in c["files"])))
        else:
            lines.append("- ✗ **撞车**：多条车道同时有未提交改动 %s" % c["lanes"])
    for w in warns:
        lines.append("- ! " + w)
    lines += ["", "## 判据", "",
              "- 一个模块只属于一条车道（`PLAN.json` 的 `lane`）；跨车道走文件契约，不许两头写。",
              "- 两条未合分支改同一个文件 = 撞车（rc=2），合并前必须先收口。",
              "- 本页与 `LANES.json` 都盖时间戳与 sha：超过 %d 分钟没刷新视为旧信息。" % STALE_MIN]
    with open(OUT_MD, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
