# -*- coding: utf-8 -*-
"""naming_check · 命名法机检（2026-12-09）

判据：活文件里出现退役名 → rc 2；豁免面（历史记录）不查。
正身：subsidiaries/cph4/fleet/NAMING-v1.md §四/§六

2026-12-09 修：--staged 改为只看**本次提交新增的行**（git diff --cached -U0 的 + 行）。
旧写法按整文件判定，"把历史文档挪个位置"就会被当成"新写了一个用旧名的文件"——
迁移战役因此被自己的闸卡死（实测 41 个纯移动件带来 769 处误报）。
按行判定与法条一致：新增/修改**写出来的内容**不得用退役名，历史原文搬来搬去不重写。

2026-12-09 再修：光按"新增行"判还不够——批量改路径（subsidiaries/cph4/x.md → subsidiaries/cph4/fleet/x.md）
会把整行当删除+新增，历史叙述句里的旧名就跟着变成"新写"（实测 61 处误报）。
现按 hunk 做**逐行配对相减**：被替换掉的旧行里原有的旧名，不算本次新写。
"""
import argparse, os, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
def _fg_root():
    """仓库根：向上找 .git（2026-12-09 两条线重排后不再数点点）。"""
    import subprocess as _s
    try:
        o = _s.run(["git", "rev-parse", "--show-toplevel"],
                   cwd=os.path.dirname(os.path.abspath(__file__)),
                   capture_output=True, text=True)
        if o.returncode == 0 and o.stdout.strip():
            return o.stdout.strip().replace("/", os.sep)
    except Exception:
        pass
    return os.path.dirname(os.path.abspath(__file__))
ROOT = _fg_root()

RETIRED = {
    "FluxVerse": "硅基宇宙",
    "City3D": "世界内城市",
    "硅基世界": "硅基宇宙",
    "硅基地球": "硅基宇宙",
    "Silicon World": "Silicon Universe",
}
EXEMPT = (
    # 历史记录：改了就篡改事实
    "subsidiaries/cph4/docs/orders-archive", "subsidiaries/cph4/docs/decisions", "subsidiaries/cph4/docs/decisions-archive",
    "subsidiaries/cph4/docs/_archive/", "subsidiaries/cph4/docs/audits/", "subsidiaries/cph4/docs/ceo-review.md",
    # 令台账与演进/反思/交接记账：逐条是当时原话与实测，追加不改旧文
    "subsidiaries/cph4/docs/orders.md",
    "subsidiaries/cph4/fleet/evolution-ledger", "subsidiaries/cph4/fleet/evolution.md",
    "subsidiaries/cph4/fleet/reflection-journal.md",
    "subsidiaries/cph4/fleet/HANDOVER-20261120-CONTENT-TO-VISUAL.md",
    "subsidiaries/cph4/fleet/archive/", "subsidiaries/cph4/fleet/rt/",
    "subsidiaries/cph4/research/", "_attic/",
    # 知识库：AI-KB 条目是当时事实（含旧名），搬迁不改写
    "subsidiaries/cph4/docs/AI-KB/",
    # 旧线遗留与第三方副本
    "silicon-earth/world/", "silicon-earth/REVISION-",
    "silicon-earth/docs/design/", "silicon-earth/docs/reports/",
    "subsidiaries/gaming/", "subsidiaries/media/", ".codely-cli/memory/",
    # 本章程自身要引用退役名
    "subsidiaries/cph4/fleet/NAMING-v1.md", "subsidiaries/cph4/fleet/CONSOLIDATION-", "subsidiaries/cph4/fleet/REPO-REBUILD-",
    # 检查器与品牌正身必须包含这些字面量（用于登记退役名）
    "subsidiaries/cph4/tools/fleet/naming_check.py", "BRAND.md",
    # 2026-09 实验室章程快照：里面的 FluxVerse 是当时的路径（subsidiaries/gaming/FluxVerse/...），改名会断链
    "subsidiaries/cph4/README.md",
)
EXT = {".md", ".json", ".yaml", ".yml", ".txt", ".cs", ".py"}


def _git(*args):
    return subprocess.run(["git", "-C", ROOT] + list(args), capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def tracked():
    return [p for p in _git("ls-files").splitlines() if p]


def exempt(rel):
    return any(rel.startswith(e) or e in rel for e in EXEMPT)


def count(text):
    return {bad: text.count(bad) for bad in RETIRED if bad in text}


def scan(files, root=None):
    """整文件扫描（--check 全量体检用，只报告不拦）。"""
    root = root or ROOT
    hits = {}
    for rel in files:
        if os.path.splitext(rel)[1].lower() not in EXT or exempt(rel):
            continue
        p = os.path.join(root, rel.replace("/", os.sep))
        if not os.path.isfile(p):
            continue
        try:
            t = open(p, encoding="utf-8", errors="ignore").read()
        except Exception:
            continue
        for bad, c in count(t).items():
            hits.setdefault(bad, []).append((rel, c))
    return hits


def parse_diff(diff_text):
    """切出每个 hunk：(目标文件, 删除行列表, 新增行列表)。纯移动 → 无 hunk。"""
    hunks, cur, dels, adds = [], None, [], []

    def flush():
        if cur and (dels or adds):
            hunks.append((cur, list(dels), list(adds)))

    for line in diff_text.splitlines():
        if line.startswith("+++ "):
            flush()
            dels, adds = [], []
            p = line[4:].strip()
            cur = None if p == "/dev/null" else (p[2:] if p.startswith("b/") else p)
        elif line.startswith("--- ") or line.startswith("diff --git"):
            continue
        elif line.startswith("@"):
            flush()
            dels, adds = [], []
        elif line.startswith("-") and cur:
            dels.append(line[1:])
        elif line.startswith("+") and cur:
            adds.append(line[1:])
    flush()
    return hunks


def diff_hits(diff_text):
    """只看本次真正新写的旧名：被替换掉的旧行里原有的计数先抵扣掉。"""
    hits = {}
    for rel, dels, adds in parse_diff(diff_text):
        if os.path.splitext(rel)[1].lower() not in EXT or exempt(rel):
            continue
        carry = {}
        for old in dels[:len(adds)]:
            for bad, c in count(old).items():
                carry[bad] = carry.get(bad, 0) + c
        for new in adds:
            for bad, c in count(new).items():
                used = min(c, carry.get(bad, 0))
                carry[bad] = carry.get(bad, 0) - used
                if c > used:
                    hits.setdefault(bad, {})
                    hits[bad][rel] = hits[bad].get(rel, 0) + (c - used)
    return {bad: sorted(rows.items(), key=lambda kv: -kv[1]) for bad, rows in hits.items()}


def scan_staged():
    return diff_hits(_git("diff", "--cached", "-U0", "--no-color", "--diff-filter=ACMR"))


def selftest():
    """真负控：喂假文件/假 diff 进扫描，该红的必须红，该免的必须不红。"""
    import tempfile
    ok = True

    def expect(name, cond):
        nonlocal ok
        if not cond:
            ok = False
            print("  ✗ " + name)

    tmp = tempfile.mkdtemp()
    os.makedirs(os.path.join(tmp, "sub"))
    os.makedirs(os.path.join(tmp, "subsidiaries", "cph4", "docs", "decisions"))
    open(os.path.join(tmp, "sub", "a.md"), "w", encoding="utf-8").write("这里 FluxVerse 旧名")
    open(os.path.join(tmp, "subsidiaries", "cph4", "docs", "decisions", "b.md"), "w", encoding="utf-8").write("这里 FluxVerse 旧名")
    expect("退役名必须命中", "FluxVerse" in scan(["sub/a.md"], tmp))
    expect("豁免面不应命中", not scan(["subsidiaries/cph4/docs/decisions/b.md"], tmp))
    open(os.path.join(tmp, "sub", "c.md"), "w", encoding="utf-8").write("这里是硅基宇宙")
    expect("正名不应命中", not scan(["sub/c.md"], tmp))

    # 按行判定：老内容搬位置不算新写，新写的行必须红
    move_only = """diff --git a/old/a.md b/new/a.md
similarity index 100%
rename from old/a.md
rename to new/a.md
"""
    expect("纯移动不应命中", not diff_hits(move_only))
    ctx = """diff --git a/x.md b/x.md
--- a/x.md
+++ b/x.md
@@ -1,2 +1,3 @@
 旧文里提到 FluxVerse
+新写的一行，用了硅基宇宙
"""
    expect("上下文旧名不算新写", not diff_hits(ctx))
    bad_add = """diff --git a/y.md b/y.md
--- a/y.md
+++ b/y.md
@@ -1,1 +1,2 @@
 旧文
+新写的一行，又提 FluxVerse
"""
    expect("新增行用退役名必须命中", "FluxVerse" in diff_hits(bad_add))
    # 改路径把整行重排：旧名本来就在这行里，不算新写
    reflow = """diff --git a/z.md b/z.md
--- a/z.md
+++ b/z.md
@@ -1,1 +1,1 @@
-- 2026-09-28 实测 FluxVerse 假 54.2h（旧路径 subsidiaries/cph4/x.md）
+- 2026-09-28 实测 FluxVerse 假 54.2h（新路径 subsidiaries/cph4/fleet/x.md）
"""
    expect("同行路径改写不应命中", not diff_hits(reflow))
    gain = """diff --git a/w.md b/w.md
--- a/w.md
+++ b/w.md
@@ -1,1 +1,1 @@
-旧行没有退役名
+旧行没有退役名，但新加了 FluxVerse
"""
    expect("替换行里新塞退役名必须命中", "FluxVerse" in diff_hits(gain))
    print("SELFTEST " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="全量扫描，命中即 rc2（清理战役用）")
    ap.add_argument("--staged", action="store_true", help="只查本次提交新增的行（pre-commit 闸用）")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    scope = "暂存新增行" if a.staged else "全量活文件"
    hits = scan_staged() if a.staged else scan(tracked())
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
