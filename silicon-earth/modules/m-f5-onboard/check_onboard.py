# -*- coding: utf-8 -*-
"""
check_onboard · 新机 30 分钟接入核对（只读）

用途：一台新机器 / 新会话进场时，把"能不能开工"变成一条命令。
逐项检查：Python 版本 / git 可用 / 仓库结构 / CONTRACTS 存在 / validate 能否跑 / TASKS 可读。

只读：不安装任何东西，不改任何文件（validate 也只读）。
输出：每项 PASS/FAIL + 末尾结论；rc=0 全过，rc=1 有失败。

用法：
  python  modules/m-f5-onboard/check_onboard.py      # Windows
  python3 modules/m-f5-onboard/check_onboard.py      # macOS / Linux
"""
import json
import os
import platform
import subprocess
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PY = sys.executable
MIN_PY = (3, 8)

# 少一样就不算"仓库就位"的关键路径（全部相对 silicon-earth/）
STRUCTURE = (
    "START-HERE.md",
    "PLAN.json",
    "TASKS.json",
    "ROADMAP.md",
    "CONTRACTS",
    "modules/m-f5-onboard/module.json",
    "modules/m-f5-onboard/MODULE.md",
    "tools/world_ops.py",
    "tools/agent_ops.py",
    "tools/deliver.py",
    "tools/plan_check.py",
    "tools/lanes.py",
)

# 开工与交付链路真正依赖的契约
CONTRACTS = ("world.schema.json", "module.schema.json", "verify.json")

rows = []


def say(m=""):
    print(m, flush=True)


def run(args, **kw):
    """子进程捕获统一口径：UTF-8 + replace，绝不因编码抛异常（同 deliver.run_capture）。"""
    kw.setdefault("cwd", ROOT)
    kw.setdefault("capture_output", True)
    kw.setdefault("text", True)
    kw["encoding"] = "utf-8"
    kw["errors"] = "replace"
    return subprocess.run(args, **kw)


def c_python():
    v = sys.version_info
    ok = (v.major, v.minor) >= MIN_PY
    return ok, "%d.%d.%d · %s" % (v.major, v.minor, v.micro, PY), \
        "装 Python %d.%d+；Windows 用 python，macOS/Linux 用 python3 -V 确认" % MIN_PY


def c_git():
    p = run(["git", "--version"])
    if p.returncode != 0:
        return False, "git 命令不可用", "装 git 并加入 PATH（Windows: Git for Windows；macOS: xcode-select --install）"
    q = run(["git", "rev-parse", "--show-toplevel"])
    if q.returncode != 0:
        return False, "不在 git 工作树内", "确认 clone 完整，并从克隆根进入：git clone <repo> && cd <repo>"
    top = (q.stdout or "").strip()
    b = (run(["git", "rev-parse", "--abbrev-ref", "HEAD"]).stdout or "").strip() or "?"
    h = (run(["git", "rev-parse", "--short", "HEAD"]).stdout or "").strip() or "?"
    return True, "%s @ %s · 根 %s" % (b, h, top), ""


def c_structure():
    missing = [p for p in STRUCTURE if not os.path.exists(os.path.join(ROOT, p))]
    if missing:
        return False, "缺 %d 项：%s" % (len(missing), "、".join(missing)), \
            "确认拿到的是完整克隆；缺文件先 git fetch origin 再 checkout origin/silicon-earth"
    return True, "%d/%d 关键路径齐全" % (len(STRUCTURE), len(STRUCTURE)), ""


def c_contracts():
    d = os.path.join(ROOT, "CONTRACTS")
    missing = [n for n in CONTRACTS if not os.path.exists(os.path.join(d, n))]
    if missing:
        return False, "缺 %s" % "、".join(missing), \
            "契约归总控所有，不要手补；重新 checkout origin/silicon-earth 或找总控"
    total = len([n for n in os.listdir(d) if n.endswith(".json")])
    return True, "%d/%d 必需契约存在（CONTRACTS 共 %d 个 .json）" % (len(CONTRACTS), len(CONTRACTS), total), ""


def c_validate():
    p = run([PY, os.path.join(ROOT, "tools", "world_ops.py"), "validate"], timeout=180)
    out = ((p.stdout or "") + (p.stderr or "")).strip()
    tail = out.splitlines()[-1].strip() if out else "(无输出)"
    if p.returncode == 0:
        return True, "rc=0 · " + tail, ""
    if "people.json" in out or "缺" in out:
        fix = "python tools/setup.py 初始化开发世界，再重跑 validate"
    else:
        fix = "按 validate 输出逐条修；红了别开工（别为了变绿改验收标准）"
    return False, "rc=%d · %s" % (p.returncode, tail), fix


def c_tasks():
    path = os.path.join(ROOT, "TASKS.json")
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    tasks = data.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        return False, "tasks 为空或不是数组", "任务板由总控维护；用 origin/silicon-earth 的版本，不要手改"
    bad = [i for i, t in enumerate(tasks) if not isinstance(t, dict) or not t.get("id")]
    if bad:
        return False, "%d 条任务缺 id" % len(bad), "任务板损坏；重新 checkout，不要手改任务板"
    c = Counter(t.get("status") for t in tasks)
    todo = [t["id"] for t in tasks if t.get("status") == "todo"]
    return True, "%d 任务（todo %d / doing %d / done %d）· 可领 %s" % (
        len(tasks), c.get("todo", 0), c.get("doing", 0), c.get("done", 0),
        "、".join(todo[:5]) or "无"), ""


CHECKS = (
    ("Python ≥ %d.%d" % MIN_PY, c_python),
    ("git 可用且在仓库内", c_git),
    ("仓库结构", c_structure),
    ("CONTRACTS 存在", c_contracts),
    ("validate 可跑", c_validate),
    ("TASKS 可读", c_tasks),
)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    say("硅基世界 · 新机接入核对（只读，不安装任何东西）")
    say("项目根：%s" % ROOT)
    say("宿主：%s" % platform.platform())
    say("Python 可执行：%s" % PY)
    say("")

    for name, fn in CHECKS:
        try:
            ok, detail, fix = fn()
        except Exception as exc:  # noqa: BLE001
            ok, detail, fix = False, "%s: %s" % (type(exc).__name__, exc), \
                "看报错定位；不要 pip install 绕过去，先确认目录/分支是否正确"
        rows.append((name, ok, detail))
        say(("PASS  " if ok else "FAIL  ") + name + "  · " + detail)
        if not ok and fix:
            say("      修：" + fix)

    bad = [r for r in rows if not r[1]]
    say("")
    if bad:
        say("结论：未就绪 %d/%d · 先修：%s" % (len(rows) - len(bad), len(rows),
                                              "、".join(r[0] for r in bad)))
        say("修完重跑：python modules/m-f5-onboard/check_onboard.py")
        return 1
    say("结论：就绪 %d/%d" % (len(rows), len(rows)))
    say("下一步：python tools/ready.py && python tools/world_ops.py claim <任务号> agent-<你>")
    return 0


if __name__ == "__main__":
    sys.exit(main())
