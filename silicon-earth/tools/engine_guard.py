# -*- coding: utf-8 -*-
"""engine_guard · 引擎工程所有权守卫（2026-12-03，D17）

一个文件夹一个机器：按 engine/OWNERS.json 判定「--head 相对 --base 的改动」是否全部落在该分支所属的功能目录内。
shared 段（Scripts/Scenes/Editor/Settings/StreamingAssets/_TerrainAutoUpgrade/Packages/ProjectSettings/OWNERS.json）只允许集成席（--integrator）改。
frozen 段（_Archive/_Reference/ThirdParty/Probe3D）任何写者一律拒绝，含集成席。
用法：
  python tools/engine_guard.py --base origin/engine-baseline --head feat/RegionView [--integrator]
  python tools/engine_guard.py --selftest   # 负控：越界/shared/frozen 必红
  python tools/engine_guard.py --owners     # 声明与磁盘对账：幽灵路径 + 无主目录
rc=0 全部在授权范围内 / 1 越界或对账不平 / 2 用法或基线错误
"""
import json
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
SE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OWNERS = os.path.join(SE, "engine", "OWNERS.json")


def changed_paths(base, head):
    r = subprocess.run(["git", "-C", SE, "diff", "--name-only", base + "..." + head], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("✗ git diff 失败：" + (r.stderr or "").strip()[:200])
        sys.exit(2)
    paths = [p.strip() for p in r.stdout.splitlines() if p.strip()]
    pre = "silicon-earth/"
    return [p[len(pre):] if p.startswith(pre) else p for p in paths]


def under(p, prefix):
    return p == prefix.rstrip("/") or p.startswith(prefix)


def check(paths, feature_prefixes, shared_prefixes, integrator, frozen_prefixes=()):
    bad = []
    for p in paths:
        if not p.startswith("engine/"):
            bad.append(p + "（不在 engine/ 内）")
            continue
        if any(under(p, z) for z in frozen_prefixes):
            bad.append(p + "（frozen 段禁写，含集成席）")
            continue
        if any(under(p, s) for s in shared_prefixes):
            if not integrator:
                bad.append(p + "（shared 段只许集成席）")
            continue
        if not any(under(p, f) for f in feature_prefixes):
            bad.append(p + "（不在本分支功能目录内）")
    return bad


def selftest():
    sh = ["engine/Assets/Scripts/", "engine/Packages/"]
    fe = ["engine/Assets/RegionView/"]
    fz = ["engine/Assets/_Archive/"]
    ok = True

    def c(cond, msg):
        nonlocal ok
        print(("PASS  " if cond else "FAIL  ") + msg)
        ok = ok and cond
    c(check(["engine/Assets/RegionView/A.cs"], fe, sh, False, fz) == [], "功能目录内放行")
    c(check(["engine/Assets/RegionView/A.cs", "engine/Assets/Scripts/B.cs"], fe, sh, False, fz) == ["engine/Assets/Scripts/B.cs（shared 段只许集成席）"], "越界进 shared 判红")
    c(check(["engine/Assets/WorldScene/X.unity"], fe, sh, False, fz) != [], "进了别人功能目录判红")
    c(check(["engine/Assets/Scripts/B.cs", "engine/Packages/manifest.json"], fe, sh, True, fz) == [], "集成席可改 shared")
    c(check(["modules/m-p1-resident/x.json"], fe, sh, True, fz) != [], "工程外改动判红")
    c(check(["engine/Assets/_Archive/old.cs"], fe, sh, False, fz) != [], "frozen 段功能机器判红")
    c(check(["engine/Assets/_Archive/old.cs"], fe, sh, True, fz) == ["engine/Assets/_Archive/old.cs（frozen 段禁写，含集成席）"], "frozen 判红原因正确（集成席也拦）")
    c(check(["engine/Assets/Whatever/x.cs"], fe, sh, True, fz) == ["engine/Assets/Whatever/x.cs（不在本分支功能目录内）"], "非 frozen 的无主路径判红原因不同（证明 frozen 分支独立）")
    return 0 if ok else 1


def audit_owners():
    """--owners：声明与磁盘对账。防「写了不存在的路径」与「目录无主」两类漂移。"""
    own = json.load(open(OWNERS, encoding="utf-8"))
    declared, ghost, planned = [], [], []
    for sec in ("shared", "features", "frozen"):
        for e in own.get(sec, []):
            p = e.get("path", "")
            declared.append(p)
            if os.path.exists(os.path.join(SE, p.rstrip("/"))):
                continue
            if sec == "features" and e.get("status") == "planned":
                planned.append(p)
            else:
                ghost.append("%s（%s 段）" % (p, sec))
    assets = os.path.join(SE, "engine", "Assets")
    undeclared = []
    if os.path.isdir(assets):
        for name in sorted(os.listdir(assets)):
            if not os.path.isdir(os.path.join(assets, name)):
                continue
            cand = "engine/Assets/%s/" % name
            if not any(under(cand, d) or under(d, cand) for d in declared):
                undeclared.append(cand)
    print("声明 %d 条 · 计划中未建 %d · 幽灵路径 %d · 无主目录 %d" % (len(declared), len(planned), len(ghost), len(undeclared)))
    for p in planned:
        print("  · 计划中（不算错） " + p)
    for p in ghost:
        print("  ✗ 幽灵路径（声明了但盘上没有） " + p)
    for p in undeclared:
        print("  ✗ 无主目录（盘上有但没人声明） " + p)
    return 1 if (ghost or undeclared) else 0


def main(argv):
    if "--selftest" in argv:
        return selftest()
    if "--owners" in argv:
        return audit_owners()
    if "--base" not in argv or "--head" not in argv:
        print(__doc__)
        return 2
    base, head = argv[argv.index("--base") + 1], argv[argv.index("--head") + 1]
    own = json.load(open(OWNERS, encoding="utf-8"))
    shared = [s["path"] for s in own.get("shared", [])] + ["engine/OWNERS.json", "engine/README.md", "engine/.gitignore", "engine/.gitattributes"]
    frozen = [z["path"] for z in own.get("frozen", [])]
    integrator = "--integrator" in argv
    # 功能前缀：分支名 feat/<Folder> → engine/Assets/<Folder>/；集成席或没有 feat/ 前缀时按整表
    feats = [f["path"] for f in own.get("features", [])]
    if head.startswith("feat/"):
        name = head[5:]
        feats = [f for f in feats if f.rstrip("/").endswith("/" + name)] or ["engine/Assets/%s/" % name]
    paths = changed_paths(base, head)
    bad = check(paths, feats, shared, integrator, frozen)
    print("改动 %d 个路径 · 分支 %s · %s" % (len(paths), head, "集成席" if integrator else "功能机器"))
    for p in paths:
        print("  %s %s" % ("✓" if p not in [b.split("（")[0] for b in bad] else "✗", p))
    if bad:
        print("✗ %d 个路径越界：" % len(bad))
        for b in bad:
            print("  - " + b)
        return 1
    print("✓ 全部在授权范围内")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
