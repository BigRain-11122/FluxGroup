# -*- coding: utf-8 -*-
"""subsidiary_dirs · 子公司目录规整检查（2026-12-09）

一件事：每个子公司都必须有 README（章程/指针），且它声明的槽位路径真实存在。
判据（rc）：0 通过 / 2 有错。
用法：python subsidiaries/cph4/tools/fleet/subsidiary_dirs.py [--check] [--selftest] [--json]
正身：subsidiaries/cph4/fleet/SUBSIDIARY-DIRS-v1.json + subsidiaries/cph4/fleet/SUBSIDIARY-DIRS-v1.md
"""
import argparse, json, os, sys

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
SPEC = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "SUBSIDIARY-DIRS-v1.json")


def check(spec, root=None, strict_paths=False):
    """strict_paths=False（默认）：槽位路径不在盘上 → 记警。金融/游戏的槽位落在独立子仓、
    自媒体的 subsidiaries/media/ 是本地目录，别的机器 clone 后本就不在；强判会让所有新机红。
    strict_paths=True：不在盘上 → 记错（给配齐了的机器/发布前用）。"""
    root = root or ROOT
    errs, warns = [], []
    subs = spec.get("subsidiaries") or []
    if not subs:
        errs.append("manifest 里没有 subsidiaries")
    for s in subs:
        sid = s.get("id") or "?"
        roots = s.get("roots") or []
        if not roots:
            errs.append("%s: 未声明 roots" % sid)
            continue
        for r in roots:
            if not os.path.isdir(os.path.join(root, r)):
                errs.append("%s: 根目录不存在 %s" % (sid, r))
            readme = os.path.join(root, r, "README.md")
            if not os.path.isfile(readme):
                errs.append("%s: 缺少 %s/README.md（子公司必须有章程入口）" % (sid, r))
        for slot, paths in (s.get("slots") or {}).items():
            for p in paths:
                full = os.path.join(root, p.replace("/", os.sep))
                if not os.path.exists(full):
                    (errs if strict_paths else warns).append(
                        "%s: %s 槽位路径不在盘上 %s" % (sid, slot, p))
        # 根上散落 .md 过多 → 只告警（不逼人搬存量）
        for r in roots:
            rp = os.path.join(root, r)
            if not os.path.isdir(rp):
                continue
            loose = [f for f in os.listdir(rp)
                     if f.lower().endswith(".md") and os.path.isfile(os.path.join(rp, f))]
            if len(loose) > 6:
                warns.append("%s: 根上散落 %d 个 .md（建议归入 subsidiaries/cph4/docs/ 或在 README 里登记用途）" % (r, len(loose)))
    return errs, warns


def selftest():
    """真实负控：临时目录里缺 README 必红、补上后转绿、声明不存在路径必红。"""
    import tempfile
    ok = True
    def expect(name, cond):
        nonlocal ok
        if not cond:
            ok = False
            print("  ✗ " + name)
    tmp = tempfile.mkdtemp()
    os.makedirs(os.path.join(tmp, "sub"))
    spec = {"subsidiaries": [{"id": "t", "roots": ["sub"], "slots": {"docs": ["sub/README.md"]}}]}
    e1, _ = check(spec, tmp)
    expect("缺 README 应报错", any("README" in x for x in e1))
    open(os.path.join(tmp, "sub", "README.md"), "w", encoding="utf-8").write("x")
    e2, _ = check(spec, tmp)
    expect("补 README 后应通过", not e2)
    spec["subsidiaries"][0]["slots"]["work"] = ["sub/not-there"]
    e3, w3 = check(spec, tmp)
    expect("默认：槽位路径不在盘上 → 记警不记错", not any("not-there" in x for x in e3))
    expect("默认：槽位路径不在盘上 → 必须留告警", any("not-there" in x for x in w3))
    e4, _ = check(spec, tmp, strict_paths=True)
    expect("--strict-paths：槽位路径不在盘上必须红", any("not-there" in x for x in e4))
    print("SELFTEST " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--strict-paths", action="store_true",
                    help="槽位路径不在盘上即判错（默认只记警：独立子仓/本地目录 clone 后不在）")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not os.path.isfile(SPEC):
        print("缺少 manifest: " + SPEC, file=sys.stderr)
        return 2
    with open(SPEC, encoding="utf-8") as f:
        spec = json.load(f)
    errs, warns = check(spec, strict_paths=a.strict_paths)
    if a.json:
        print(json.dumps({"errors": errs, "warnings": warns}, ensure_ascii=False, indent=2))
    elif not a.check:
        for s in spec.get("subsidiaries") or []:
            print("%-10s %-16s roots=%s" % (s.get("id"), s.get("name"), ",".join(s.get("roots") or [])))
            for slot, paths in (s.get("slots") or {}).items():
                print("    %-6s %s" % (slot, ", ".join(paths)))
            if s.get("out_note"):
                print("    out    " + s["out_note"])
        for w in warns:
            print("  ! " + w)
    for e in errs:
        print("[SUBDIR] " + e, file=sys.stderr)
    print("子公司目录检查：%s（错 %d / 警 %d）" % ("通过" if not errs else "不通过", len(errs), len(warns)))
    return 0 if not errs else 2


if __name__ == "__main__":
    sys.exit(main())
