# -*- coding: utf-8 -*-
"""
handoff · 交接一屏（换机器 / 换 AI 时先读这一页）

为什么：交接靠人记得更新，迟早过期。这里只从磁盘事实生成：
基线提交、在产、可领、阻塞、下一步、机器与决策指针。
判断性的"试过什么失败了"写在 DESIGN/ 或记忆里，不在本页。

用法：
  python tools/handoff.py           # 生成 HANDOFF.md
  python tools/handoff.py --check   # 新鲜度检查，过期返回 1
"""
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
OUT = os.path.join(ROOT, "HANDOFF.md")
FP_MARK = "<!-- handoff:fp="


def load(path, default=None):
    try:
        with open(os.path.join(ROOT, path), encoding="utf-8-sig") as f:
            return json.load(f)
    except Exception:
        return default


def git(*args):
    try:
        p = subprocess.run(["git"] + list(args), cwd=ROOT, capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
        return p.returncode, (p.stdout or "").strip()
    except Exception as exc:
        return 1, str(exc)


def roadmap_todos():
    """ROADMAP 执行表里 status=todo 的行（id + 标题）。"""
    out = []
    try:
        with open(os.path.join(ROOT, "ROADMAP.md"), encoding="utf-8") as f:
            for line in f:
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if len(cells) >= 5 and cells[0].startswith("S") and cells[-1] == "todo":
                    out.append((cells[0], cells[1]))
    except Exception:
        pass
    return out


def decisions(n=3):
    out = []
    try:
        with open(os.path.join(ROOT, "DECISIONS.md"), encoding="utf-8") as f:
            for line in f:
                if line.startswith("## D"):
                    out.append(line.strip("# \n"))
    except Exception:
        pass
    return out[-n:]


def world():
    time = load("modules/m-w2-clock/data/time.json", {}) or {}
    state = load("modules/m-w3-settle/data/state.json", {}) or {}
    regions = state.get("regions") or []
    return time.get("day"), time.get("seq"), len(regions)


def fingerprint(plan, tasks, todos):
    shape = {
        "plan": [(m.get("id"), m.get("state"), m.get("machine")) for m in plan.get("modules", [])],
        "tasks": [(t.get("id"), t.get("status"), t.get("claimed_by")) for t in tasks.get("tasks", [])],
        "roadmap": [tid for tid, _ in todos],
    }
    raw = json.dumps(shape, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha1(raw).hexdigest()[:12]


def build():
    plan = load("PLAN.json", {}) or {}
    tasks = load("TASKS.json", {}) or {}
    day, seq, nregions = world()
    todos = roadmap_todos()
    fp = fingerprint(plan, tasks, todos)

    rc_branch, branch = git("rev-parse", "--abbrev-ref", "HEAD")
    rc_head, head = git("rev-parse", "--short", "HEAD")
    _, dirty = git("status", "--porcelain", "--", ".")
    dirty_n = len([l for l in dirty.splitlines() if l.strip()])

    modules = plan.get("modules", [])
    inflight = [m for m in modules if m.get("state") == "in_flight"]
    blocked = [m for m in modules if m.get("state") == "blocked"]
    queued = [m for m in modules if m.get("state") == "queued"]

    done_ids = {t["id"] for t in tasks.get("tasks", []) if t.get("status") == "done"}
    doing = [t for t in tasks.get("tasks", []) if t.get("status") == "doing"]
    claimable = [t for t in tasks.get("tasks", []) if t.get("status") == "todo"
                 and all(x in done_ids for x in (t.get("depends_on") or []))]
    stuck = [t for t in tasks.get("tasks", []) if t.get("status") == "todo"
             and not all(x in done_ids for x in (t.get("depends_on") or []))]

    L = []
    L.append("# 交接一屏 · 硅基世界（%s）" % datetime.now().strftime("%Y-%m-%d %H:%M"))
    L.append("")
    L.append("> 换机器/换 AI：先读这页，再跑 `python tools/ready.py`。四段来自磁盘事实；判断见 DESIGN 与 DECISIONS。")
    L.append("")
    L.append("## 〇 世界与架构（先懂这个，再看任务）")
    L.append("")
    L.append("- 世界：第 %s 天、9 区（6 住人 + 3 烂地）；区状态由 positivity 推导（growing/repairing/waiting/dispersing/stalled），不许手填。" % day)
    L.append("- 居民 = 身份七面（族源/宿主/职能/体征/需求/记忆跨度/未了的事）+ 记忆（given/taken/kept/lost）+ 关系（bonds）+ 今天最该做的一件事；确定性规则推演，不按人上 LLM。")
    L.append("- 事件是唯一事实源：8 型（build/help/teach/repair/weather/blackout/slip/breach）；actors 语义按类型固定；在场（witnesses）不写记忆。")
    L.append("- 死亡 = 记忆断裂（lost + unrecognized），不是消失；这是世界第一条公理在数据里的落地方式。")
    L.append("- 分层：Python 世界权威（单写者）→ 只读快照 → 团结客户端呈现；客户端不写世界，也不发明世界状态。")
    L.append("- 客户端读协议正典＝`CONTRACTS/snapshot.schema.json`（版本协商 / 游标 / sha256 / rules_hash）。**缺口：生产端 `src/snapshot.py` 未落地**，现由 m-f2-service 的 region_view 简化导出顶着。")
    L.append("")
    L.append("## 一 现在是什么状态")
    L.append("")
    L.append("- 分支/提交：`%s` @ `%s`%s" % (branch or "?", head or "?",
                                            "，工作树干净" if dirty_n == 0 else "，**有 %d 个未提交改动**" % dirty_n))
    L.append("- 世界：第 %s 天 · 序列 %s · %s 块区域" % (day, seq, nregions))
    L.append("- 模块：%d 个；在飞 %d / 排队 %d / 阻塞 %d" % (len(modules), len(inflight), len(queued), len(blocked)))
    L.append("- 任务：可领 %d · 在做 %d · 卡住 %d" % (len(claimable), len(doing), len(stuck)))
    L.append("")
    L.append("## 二 三分钟上手")
    L.append("")
    L.append("```bash")
    L.append("cd " + os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
    L.append("python tools/ready.py                      # 全过才开工")
    L.append("python tools/world_ops.py claim <Txx> agent-<你>")
    L.append("python tools/agent_ops.py status agent-<你> # 该读什么、只许写哪里")
    L.append("python tools/deliver.py <Txx> agent-<你>    # 三道门，rc=0 才算交付")
    L.append("```")
    L.append("")
    L.append("## 三 在产")
    L.append("")
    if doing:
        for t in doing:
            L.append("- 任务 `%s` %s（%s）" % (t.get("id"), t.get("title"), t.get("claimed_by") or "?"))
    for m in inflight:
        L.append("- 模块 `%s`（%s，%s）：%s" % (m.get("id"), m.get("owner"), m.get("machine"),
                                              m.get("deliverable") or "无交付描述"))
    if not doing and not inflight:
        L.append("- 无")
    L.append("")
    L.append("## 四 现在就能领")
    L.append("")
    for t in claimable[:8]:
        L.append("- `%s` %s（%s）" % (t.get("id"), t.get("title"), t.get("module")))
    if not claimable:
        L.append("- 无（先看 ROADMAP 执行表或 BACKLOG）")
    L.append("")
    L.append("## 五 阻塞")
    L.append("")
    for m in blocked:
        L.append("- 模块 `%s`：%s" % (m.get("id"), m.get("blocked_reason") or "未写原因"))
    for t in stuck:
        L.append("- 任务 `%s` 等前置 %s" % (t.get("id"), "、".join(t.get("depends_on") or [])))
    if dirty_n:
        L.append("- 工作树有未提交改动：先提交或交班，别直接换机器")
    if not blocked and not stuck and not dirty_n:
        L.append("- 无")
    L.append("")
    L.append("## 六 下一步")
    L.append("")
    for tid, title in todos[:6]:
        L.append("- ROADMAP `%s` %s" % (tid, title))
    if not todos:
        L.append("- ROADMAP 执行表暂无 todo；按 PLAN 的在飞交付推进")
    L.append("")
    L.append("## 七 机器与正典")
    L.append("")
    for m in plan.get("machines", []):
        L.append("- %s（%s）：%s" % (m.get("name"), m.get("node"), "在线" if m.get("online") else "未上线"))
    L.append("")
    L.append("决策近三条：" + ("；".join(decisions()) if decisions() else "见 DECISIONS.md"))
    L.append("")
    L.append("---")
    L.append("生成：`python tools/handoff.py`；数据来源：PLAN.json / TASKS.json / ROADMAP.md / 世界状态 / git。")
    L.append(FP_MARK + fp + " -->")
    return "\n".join(L) + "\n"


def check(text):
    try:
        with open(OUT, encoding="utf-8") as f:
            current = f.read()
    except Exception:
        print("✗ 缺 HANDOFF.md：跑 python tools/handoff.py")
        return 1
    fp = text.rsplit(FP_MARK, 1)[-1].split(" -->")[0] if FP_MARK in text else ""
    if FP_MARK + fp + " -->" not in current:
        print("✗ HANDOFF.md 已过期：跑 python tools/handoff.py")
        return 1
    print("✓ HANDOFF.md 是最新的")
    return 0


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    text = build()
    if "--check" in argv:
        return check(text)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("✓ 已生成 %s" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
