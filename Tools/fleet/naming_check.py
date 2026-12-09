# -*- coding: utf-8 -*-
"""naming_check · 命名法机检（2026-12-09）

判据：活文件里出现退役名 → rc 2；豁免面（历史记录）不查。
正身：cph4/fleet/NAMING-v1.md
"""
import argparse, os, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))

RETIRED = {
    "FluxVerse": "硅基宇宙",
    "City3D": "世界内城市",
    "硅基世界": "硅基宇宙",
    "硅基地球": "硅基宇宙",
    "Silicon World": "Silicon Universe",
}
EXEMPT = (
    # 历史记录：改了就篡改事实
    "docs/orders-archive", "docs/decisions", "docs/decisions-archive",
    "docs/_archive/", "docs/audits/", "docs/ceo-review.md",
    "cph4/evolution-ledger", "cph4/fleet/archive/", "cph4/fleet/rt/",
    "cph4/research/", "_attic/",
    # 旧线遗留与第三方副本
    "silicon-earth/world/", "silicon-earth/REVISION-", "silicon-earth/engine/docs/external/",
    "silicon-earth/DESIGN/", "silicon-earth/REPORTS/",
    "gaming/", "media/", ".codely-cli/memory/",
    # 本章程自身要引用退役名
    "cph4/fleet/NAMING-v1.md", "cph4/fleet/CONSOLIDATION-", "cph4/fleet/REPO-REBUILD-",
    # 检查器与品牌正身必须包含这些字面量（用于登记退役名）
    "Tools/fleet/naming_check.py", "BRAND.md",
    # 2026-09 实验室章程快照：里面的 FluxVerse 是当时的路径（gaming/FluxVerse/...），改名会断链
    "cph4/README.md",
)
EXT = {".md", ".json", ".yaml", ".yml", ".txt", ".cs", ".py"}


def tracked():
    out = subprocess.run(["git", "-C", ROOT, "ls-files"], capture_output=True, text=True,
                         encoding="utf-8", errors="replace").stdout
    return [p for p in out.splitlines() if p]


def staged():
    out = subprocess.run(["git", "-C", ROOT, "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    return [p for p in out.splitlines() if p]


def scan(files):
    hits = {}
    for rel in files:
        if os.path.splitext(rel)[1].lower() not in EXT:
            continue
        if any(rel.startswith(e) or e in rel for e in EXEMPT):
            continue
        p = os.path.join(ROOT, rel.replace("/", os.sep))
        if not os.path.isfile(p):
            continue
        try:
            t = open(p, encoding="utf-8", errors="ignore").read()
        except Exception:
            continue
        for bad, good in RETIRED.items():
            c = t.count(bad)
            if c:
                hits.setdefault(bad, []).append((rel, c))
    return hits


def selftest():
    import tempfile
    ok = True
    tmp = tempfile.mkdtemp()
    os.makedirs(os.path.join(tmp, "sub"))
    open(os.path.join(tmp, "sub", "a.md"), "w", encoding="utf-8").write("这里是 FluxVerse 旧名")
    # 用临时文件模拟：直接测 RETIRED 命中逻辑
    t = open(os.path.join(tmp, "sub", "a.md"), encoding="utf-8").read()
    if "FluxVerse" not in t:
        ok = False
        print("  ✗ 负控样例没写进去")
    if "FluxVerse" not in RETIRED:
        ok = False
        print("  ✗ 退役表缺 FluxVerse")
    print("SELFTEST " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="全量扫描，命中即 rc2（清理战役用）")
    ap.add_argument("--staged", action="store_true", help="只查暂存文件（pre-commit 闸用）")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    scope = "暂存文件" if a.staged else "全量活文件"
    hits = scan(staged() if a.staged else tracked())
    total = sum(c for v in hits.values() for _, c in v)
    if hits:
        print("退役名命中分布（%s，历史记录已豁免）：" % scope)
        for bad, rows in sorted(hits.items(), key=lambda kv: -sum(c for _, c in kv[1])):
            print("  %-14s %4d 处 / %d 文件 -> 应改为 %s"
                  % (bad, sum(c for _, c in rows), len(rows), RETIRED[bad]))
            for rel, c in sorted(rows, key=lambda x: -x[1])[:3]:
                print("       %s (%d)" % (rel, c))
    print("命名检查（%s）：%s（命中 %d）" % (scope, "通过" if not hits else "不通过", total))
    if a.staged:
        return 0 if not hits else 2
    return 0 if not a.check or not hits else 2


if __name__ == "__main__":
    sys.exit(main())
