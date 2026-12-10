# -*- coding: utf-8 -*-
"""cognition_sync · 认知同步器（CEO 令 2026-12-04「仓库经常整理，要及时更新自己的认知，不要等靠要」）

把"我的认知正本"（.codely-cli/memory/topics/silicon-world-canon-20261203.md）与盘上事实对账：
  自动改：§七 数字与口径（天数/序列/区/人/模块/事件/记忆/关系/被记住）、文末「自动同步记录」追加裁决与任务索引
  只报不改：正本里引用的路径已不存在（搬家/删除）、新裁决未进正本、目录级变化（新顶层目录）
写 REPORTS/COGNITION-DRIFT.json；有只报不改项时 rc=1（复盘器会把红带出来）。
用法：python tools/cognition_sync.py [--check]   --check 只对账不写
"""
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
CANON = os.path.join(REPO, ".codely-cli", "memory", "topics", "silicon-world-canon-20261203.md")
OUT = os.path.join(ROOT, "REPORTS", "COGNITION-DRIFT.json")
CHECK_ONLY = "--check" in sys.argv


def load(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8-sig") as f:
        return json.load(f)


def first_list(o):
    if isinstance(o, list):
        return o
    for v in (o or {}).values():
        if isinstance(v, list):
            return v
    return []


def git(*a):
    return subprocess.run(["git", "-C", REPO] + list(a), capture_output=True, text=True, encoding="utf-8", errors="replace").stdout


def facts():
    f = {}
    f["day"] = int(load(os.path.join(ROOT, "modules", "m-w2-clock", "data", "time.json"), {"day": 0})["day"])
    ev = os.path.join(ROOT, "modules", "m-w2-clock", "data", "events.jsonl")
    f["events"] = sum(1 for l in open(ev, encoding="utf-8", errors="replace") if l.strip()) if os.path.exists(ev) else 0
    f["regions"] = len(load(os.path.join(ROOT, "modules", "m-w1-regions", "data", "regions.json"), {"regions": []})["regions"])
    f["people"] = len(first_list(load(os.path.join(ROOT, "modules", "m-p1-resident", "data", "people.json"), [])))
    f["memories"] = len(first_list(load(os.path.join(ROOT, "modules", "m-p1-resident", "data", "memory.json"), [])))
    f["bonds"] = len(first_list(load(os.path.join(ROOT, "modules", "m-p1-resident", "data", "bonds.json"), [])))
    f["modules"] = len([d for d in os.listdir(os.path.join(ROOT, "modules")) if os.path.isdir(os.path.join(ROOT, "modules", d))])
    st = load(os.path.join(ROOT, "modules", "m-w3-settle", "data", "state.json"), {"regions": []})
    f["bands"] = {}
    for x in st["regions"]:
        f["bands"][x["state"]] = f["bands"].get(x["state"], 0) + 1
    tasks = load(os.path.join(ROOT, "TASKS.json"), {"tasks": []})["tasks"]
    f["tasks"] = {s: sum(1 for t in tasks if t.get("status") == s) for s in ("todo", "done", "claimed", "blocked")}
    f["claimable"] = [t["id"] for t in tasks if t.get("status") == "todo"]
    dec = open(os.path.join(ROOT, "DECISIONS.md"), encoding="utf-8").read()
    f["decisions"] = re.findall(r"^## (D\d+)", dec, re.M)
    f["engine_version"] = open(os.path.join(ROOT, "engine", "ProjectSettings", "ProjectVersion.txt"), encoding="utf-8").readline().strip() if os.path.exists(os.path.join(ROOT, "engine", "ProjectSettings", "ProjectVersion.txt")) else "?"
    f["head"] = (git("rev-parse", "--short", "HEAD") or "").strip()
    return f


def main():
    if not os.path.exists(CANON):
        print("✗ 认知正本缺失 " + CANON)
        return 1
    text = open(CANON, encoding="utf-8").read()
    f = facts()
    drift = []
    # 1 正本引用的路径是否还在（相对仓库根与 silicon-earth）
    refs = set(re.findall(r"`((?:silicon-earth/|modules/|tools/|engine/|CONTRACTS/|subsidiaries/cph4/|DESIGN/|subsidiaries/cph4/subsidiaries/cph4/docs/|ugc/)[^`\s*]+)`", text))
    for r in sorted(refs):
        p = os.path.join(REPO, r) if r.startswith(("silicon-earth/", "subsidiaries/cph4/", "subsidiaries/cph4/subsidiaries/cph4/docs/")) else os.path.join(ROOT, r)
        if not os.path.exists(p):
            drift.append({"kind": "missing_path", "ref": r})
    # 2 新裁决未进正本（只看正文，排除同步记录自身；"D1–D13"这类范围按覆盖算）
    body = re.sub(r"\n\n## 十二 自动同步记录（认知同步器）\n.*$", "", text, flags=re.S)
    covered = set(re.findall(r"\bD(\d+)\b", body))
    for a, b in re.findall(r"D(\d+)\s*[–-]\s*D(\d+)", body):
        covered |= {str(i) for i in range(int(a), int(b) + 1)}
    missing_d = [d for d in f["decisions"] if d[1:] not in covered]
    if missing_d:
        drift.append({"kind": "decisions_not_in_canon", "items": missing_d})
    # 3 顶层目录新增（正本未提及）
    for d in sorted(os.listdir(ROOT)):
        if os.path.isdir(os.path.join(ROOT, d)) and not d.startswith(".") and d not in text and d not in ("archive", "ugc-samples"):
            drift.append({"kind": "new_top_dir", "dir": d})
    # 自动改：§七 数字与口径
    nums = ("- 世界：第 {day} 天 · {regions} 区（6 住人 + 3 烂地）· {people:,} 居民 · {events} 事件 · {memories} 记忆 · {bonds} 对关系"
            "· {modules} 模块 · 区状态 {bands}（{ts} 认知同步器按盘上事实刷新；HEAD {head}）").format(
        bands="/".join("%s%d" % (k, v) for k, v in sorted(f["bands"].items())), ts=datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        day=f["day"], regions=f["regions"], people=f["people"], events=f["events"], memories=f["memories"], bonds=f["bonds"], modules=f["modules"], head=f["head"])
    new_text, n = re.subn(r"^- 世界：第 \d+ 天 · .*?（[^）]*）$", nums, text, count=1, flags=re.M)
    if n == 0:
        new_text = new_text.replace("## 七 数字与口径（会变，引用前先查）\n", "## 七 数字与口径（会变，引用前先查）\n\n" + nums + "\n", 1)
    # 自动改：文末同步记录（追加，去重同日）
    rec = ("\n\n## 十二 自动同步记录（认知同步器）\n\n- {ts} HEAD {head}：裁决 {dec}；任务 todo {todo}/done {done}；可领 {claimable}；引擎 {eng}；漂移 {drift}。\n").format(
        ts=datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), head=f["head"], dec=" ".join(f["decisions"]), todo=f["tasks"]["todo"], done=f["tasks"]["done"],
        claimable=" ".join(f["claimable"]), eng=f["engine_version"], drift=len(drift))
    new_text = re.sub(r"\n\n## 十二 自动同步记录（认知同步器）\n\n- .*\n", "", new_text) + rec
    changed = new_text != text
    if changed and not CHECK_ONLY:
        with open(CANON, "w", encoding="utf-8", newline="\n") as f_:
            f_.write(new_text)
    report = {"ts": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "facts": {k: f[k] for k in ("day", "events", "regions", "people", "memories", "bonds", "modules", "tasks", "engine_version", "head")},
              "drift": drift, "canon_updated": changed and not CHECK_ONLY}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f_:
        json.dump(report, f_, ensure_ascii=False, indent=1)
    print(("✓ 认知已同步：" if changed and not CHECK_ONLY else "✓ 认知无变化：") + "第%s天 · %s人 · 记忆%s · 裁决 %s · 可领 %s" % (
        f["day"], f["people"], f["memories"], " ".join(f["decisions"]), " ".join(f["claimable"]) or "无"))
    for d in drift:
        print("▲ 认知漂移 " + json.dumps(d, ensure_ascii=False))
    return 1 if drift else 0


if __name__ == "__main__":
    sys.exit(main())
