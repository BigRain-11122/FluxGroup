
# -*- coding: utf-8 -*-
"""git_gov_check · Git 治理机检（2026-12-09）

判据：①每仓 origin 与登记一致；②默认分支一致；③主仓对子仓路径全部忽略且跟踪 0 件；
      ④上游与本地同时有独有提交 = 分叉，判错；⑤最新提交单件超 20MB 判错；⑥ pre-commit 钩子在位。
正身：subsidiaries/cph4/fleet/GIT-GOVERNANCE-v1.json ｜ 人读：GIT-GOVERNANCE-v1.md
"""
import argparse, json, os, subprocess, sys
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
SPEC = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "GIT-GOVERNANCE-v1.json")


def git(p, *a):
    r = subprocess.run(["git", "-C", p] + list(a), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "").strip()


def check(root, spec):
    errs, warns, rows = [], [], []
    lim = spec.get("limits") or {}
    block = int(lim.get("block_mb", 20)) * 1024 * 1024
    for r in spec.get("repos") or []:
        rel = r.get("path")
        if not rel:
            continue
        p = os.path.join(root, rel.replace("/", os.sep))
        if not os.path.isdir(os.path.join(p, ".git")):
            errs.append("%s: 不是 git 仓（%s）" % (r["id"], rel))
            continue
        rc, url = git(p, "remote", "get-url", "origin")
        if rc != 0 or url != r["remote"]:
            errs.append("%s: origin 不符（登记 %s / 实际 %s）" % (r["id"], r["remote"], url or "无"))
        rc, br = git(p, "rev-parse", "--abbrev-ref", "HEAD")
        if rc != 0 or br != r["branch"]:
            errs.append("%s: 分支不符（登记 %s / 实际 %s）" % (r["id"], r["branch"], br or "?"))
            continue
        rc, cnt = git(p, "rev-list", "--left-right", "--count", "origin/%s...HEAD" % br)
        if rc == 0 and cnt:
            left, right = [int(x) for x in cnt.split()]
            if left and right:
                errs.append("%s: 已分叉（上游独有 %d / 本地独有 %d）→ 停推，交写者裁决"
                            % (r["id"], left, right))
            rows.append((r["id"], left, right))
        rc, st = git(p, "status", "--porcelain")
        dirty = len([l for l in st.splitlines() if l.strip()])
        if dirty:
            warns.append("%s: 工作区脏件 %d（在飞/产物，需归口确认）" % (r["id"], dirty))
        rc, names = git(p, "diff-tree", "-r", "--no-commit-id", "--name-only", "-z", "HEAD")
        files = [x for x in names.split("\0") if x]
        if files:
            r2 = subprocess.run(["git", "-C", p, "cat-file", "--batch-check=%(objecttype) %(objectsize)"],
                                input="\n".join(files), capture_output=True, text=True,
                                encoding="utf-8", errors="replace")
            for line in r2.stdout.splitlines():
                parts = line.split()
                if len(parts) == 2 and parts[0] == "blob" and int(parts[1]) > block:
                    errs.append("%s: 最新提交含超限单件 %d 字节（上限 %d MB）"
                                % (r["id"], int(parts[1]), block // 1024 // 1024))
                    break
    for rel in spec.get("nested_ignored") or []:
        rc, _ = git(root, "check-ignore", "-q", rel)
        if rc != 0:
            errs.append("子仓路径未被忽略：%s（会被人 add -A 卷进主仓）" % rel)
        rc, tracked = git(root, "ls-files", rel)
        n = len([x for x in tracked.splitlines() if x.strip()])
        if n:
            errs.append("主仓在跟踪子仓文件：%s（%d 件）" % (rel, n))
    # 根结构闸（CEO 2026-12-09 令：根下只许两条线）：白名单外多一项即报错，
    # 让「整洁」变成机检而不是自觉。隐藏项（.codely-cli 等）不参与判定。
    # 根结构白名单：linked worktree 是同一仓的合法工作面（git worktree list 注册过），
    # 不算"根下多出"；否则并行会话开一个 worktree 就天天判红（2026-12-10 实测 _wt-fleet-design）。
    worktrees = set()
    rc_wt, wt = git(root, "worktree", "list", "--porcelain")
    if rc_wt == 0:
        for line in wt.splitlines():
            if line.startswith("worktree "):
                p = os.path.normcase(os.path.abspath(line[len("worktree "):]))
                if os.path.dirname(p) == os.path.normcase(os.path.abspath(root)):
                    worktrees.add(os.path.basename(p))
    allowed = set(spec.get("root_allow") or [])
    if allowed:
        for e in sorted(os.listdir(root)):
            if e.startswith(".") or e in worktrees:
                continue
            if e not in allowed:
                errs.append("根下多出：%s（只许 %s）" % (e, " / ".join(sorted(allowed))))
    hook = os.path.join(root, "subsidiaries", "cph4", "tools", "hooks", "pre-commit")
    if not os.path.isfile(hook):
        errs.append("缺 subsidiaries/cph4/tools/hooks/pre-commit（门禁未接电）")
    return errs, warns, rows


def selftest():
    import tempfile
    ok = True

    def expect(name, cond):
        nonlocal ok
        if not cond:
            ok = False
            print("  ✗ " + name)

    tmp = tempfile.mkdtemp()
    git(tmp, "init", "-q")
    git(tmp, "config", "user.email", "t@t")
    git(tmp, "config", "user.name", "t")
    open(os.path.join(tmp, "a.txt"), "w").write("x")
    git(tmp, "add", "a.txt")
    git(tmp, "commit", "-q", "-m", "init")
    git(tmp, "remote", "add", "origin", "git@example.com:wrong/repo.git")
    spec = {"repos": [{"id": "main", "path": ".", "remote": "git@example.com:right/repo.git",
                       "branch": "master"}], "nested_ignored": []}
    e, w, _ = check(tmp, spec)
    expect("origin 不符必红", any("origin 不符" in x for x in e))
    git(tmp, "remote", "set-url", "origin", "git@example.com:right/repo.git")
    e2, w2, _ = check(tmp, spec)
    expect("改对后 origin 不红", not any("origin 不符" in x for x in e2))
    spec2 = {"repos": [], "nested_ignored": ["sub/repo"]}
    os.makedirs(os.path.join(tmp, "sub", "repo"))
    e3, _, _ = check(tmp, spec2)
    expect("未忽略子仓必红", any("未被忽略" in x for x in e3))
    open(os.path.join(tmp, ".gitignore"), "a").write("sub/repo/\n")
    e4, _, _ = check(tmp, spec2)
    expect("忽略后不红", not any("未被忽略" in x for x in e4))
    expect("缺钩子必红", any("缺 subsidiaries/cph4/tools/hooks/pre-commit" in x for x in e4))
    print("SELFTEST " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    with open(SPEC, encoding="utf-8") as f:
        spec = json.load(f)
    errs, warns, rows = check(ROOT, spec)
    if a.json:
        print(json.dumps({"errors": errs, "warnings": warns,
                          "sync": [{"repo": r, "upstream_only": l, "local_only": k} for r, l, k in rows]},
                         ensure_ascii=False, indent=2))
    elif not a.check:
        print("Git 治理一屏")
        for r, l, k in rows:
            print("  %-12s 上游独有 %-4d 本地独有 %-4d %s" % (r, l, k, "OK" if not (l and k) else "分叉"))
        for w in warns:
            print("  ! " + w)
    for e in errs:
        print("[GITGOV] " + e, file=sys.stderr)
    print("Git 治理检查：%s（错 %d / 警 %d）" % ("通过" if not errs else "不通过", len(errs), len(warns)))
    return 0 if not errs else 2


if __name__ == "__main__":
    sys.exit(main())
