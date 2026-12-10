
# -*- coding: utf-8 -*-
"""canon_check.py —— 模块/条线正典闸（2026-12-09）

判据：
 ①每个 modules/<id>/ 有 CANON.md，且与 module.json 渲染结果一致（防漂移）；
 ②modules/README.md 存在且覆盖全部模块；
 ③每个 subsidiaries/<line>/ 有 CANON.md；
 ④silicon-earth/CANON.md 存在。
用法：python silicon-earth/tools/canon_check.py [--check] [--selftest]
"""
import argparse, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_module_canon as gm

ROOT = os.path.dirname(HERE)


def check(root=None):
    root = root or ROOT
    moddir = os.path.join(root, "modules")
    errs, warns = [], []
    if not os.path.isdir(moddir):
        return ["缺 modules 目录"], warns
    mods = [d for d in sorted(os.listdir(moddir))
            if os.path.isfile(os.path.join(moddir, d, "module.json"))]
    if not mods:
        return ["modules 下没有 module.json"], warns
    for d in mods:
        cpath = os.path.join(moddir, d, "CANON.md")
        if not os.path.isfile(cpath):
            errs.append("模块缺正典: modules/%s/CANON.md" % d)
            continue
        import json
        j = json.load(open(os.path.join(moddir, d, "module.json"), encoding="utf-8"))
        want = gm.render(j)
        have = open(cpath, encoding="utf-8").read()
        if want != have:
            errs.append("正典落后于 module.json（跑 gen_module_canon.py）: modules/%s/CANON.md" % d)
    idx = os.path.join(moddir, "README.md")
    if not os.path.isfile(idx):
        errs.append("缺模块索引: modules/README.md")
    else:
        text = open(idx, encoding="utf-8").read()
        missing = [d for d in mods if d not in text]
        if missing:
            errs.append("模块索引漏登记: %s" % ", ".join(missing))
    subs = os.path.join(root, "subsidiaries")
    if os.path.isdir(subs):
        for line in sorted(os.listdir(subs)):
            p = os.path.join(subs, line)
            if not os.path.isdir(p):
                continue
            if not os.path.isfile(os.path.join(p, "CANON.md")):
                errs.append("子公司缺条线正典: subsidiaries/%s/CANON.md" % line)
    if not os.path.isfile(os.path.join(root, "CANON.md")):
        errs.append("线 A 缺正典: silicon-earth/CANON.md")
    return errs, warns


def selftest():
    import json, shutil, tempfile
    ok = True
    def expect(name, cond):
        nonlocal ok
        if not cond:
            ok = False
            print("  x " + name)
    tmp = tempfile.mkdtemp()
    os.makedirs(os.path.join(tmp, "modules", "m-x"))
    os.makedirs(os.path.join(tmp, "subsidiaries", "quant"))
    open(os.path.join(tmp, "CANON.md"), "w", encoding="utf-8").write("x")
    json.dump({"id": "m-x", "name": "X", "layer": "L1", "layer_name": "l", "writes": ["a/"]},
              open(os.path.join(tmp, "modules", "m-x", "module.json"), "w", encoding="utf-8"))
    e, _ = check(tmp)
    expect("缺模块正典必红", any("缺正典" in x for x in e))
    gm_mod = gm
    j = json.load(open(os.path.join(tmp, "modules", "m-x", "module.json")))
    open(os.path.join(tmp, "modules", "m-x", "CANON.md"), "w", encoding="utf-8").write(gm_mod.render(j))
    open(os.path.join(tmp, "modules", "README.md"), "w", encoding="utf-8").write("m-x")
    e2, _ = check(tmp)
    expect("补正典后模块不红", not any("modules/m-x" in x for x in e2))
    expect("子公司缺条线正典必红", any("subsidiaries/quant" in x for x in e2))
    open(os.path.join(tmp, "modules", "m-x", "CANON.md"), "a", encoding="utf-8").write("\n改一行")
    e3, _ = check(tmp)
    expect("正典手改漂移必红", any("落后于 module.json" in x for x in e3))
    print("SELFTEST " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    errs, warns = check()
    for e in errs:
        print("[CANON] " + e, file=sys.stderr)
    print("正典检查：%s（错 %d / 警 %d）" % ("通过" if not errs else "不通过", len(errs), len(warns)))
    return 0 if not errs else 2


if __name__ == "__main__":
    sys.exit(main())
