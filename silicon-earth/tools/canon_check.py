
# -*- coding: utf-8 -*-
"""canon_check.py —— 模块/条线正典闸（2026-12-09，v2）

判据：
 ①每个 modules/<id>/ 有 CANON.md，且与 module.json 渲染结果逐字一致（防漂移）；
 ②modules/README.md 存在且覆盖全部模块；
 ③每个 subsidiaries/<line>/ 有 CANON.md，silicon-earth/CANON.md 存在；
 ④module.json 的 reads 路径必须实存（通配符跳过）——抓"正典承诺能读、实际没有"。
v2 修正：根目录原先错算成 silicon-earth/，导致子公司条线正典从未被检查。
用法：python silicon-earth/tools/canon_check.py [--check] [--selftest]
"""
import argparse, json, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_module_canon as gm

SE = os.path.dirname(HERE)                       # silicon-earth/
REPO = os.path.dirname(SE)                       # 仓库根
MOD = os.path.join(SE, "modules")


def check(repo=None):
    repo = repo or REPO
    se = os.path.join(repo, "silicon-earth")
    moddir = os.path.join(se, "modules")
    errs, warns = [], []
    if not os.path.isdir(moddir):
        return ["缺 silicon-earth/modules 目录"], warns
    mods = [d for d in sorted(os.listdir(moddir))
            if os.path.isfile(os.path.join(moddir, d, "module.json"))]
    if not mods:
        return ["modules 下没有 module.json"], warns
    for d in mods:
        mp = os.path.join(moddir, d, "module.json")
        cpath = os.path.join(moddir, d, "CANON.md")
        j = json.load(open(mp, encoding="utf-8"))
        if not os.path.isfile(cpath):
            errs.append("模块缺正典: silicon-earth/modules/%s/CANON.md" % d)
        elif open(cpath, encoding="utf-8").read() != gm.render(j):
            errs.append("正典落后于 module.json（跑 gen_module_canon.py）: modules/%s" % d)
        for r in j.get("reads") or []:
            if any(ch in r for ch in "*?[]") and not r.startswith("?"):
                continue
            if r.startswith("?"):      # 约定：? 前缀 = 运行时生成，允许当前不存在
                continue
            target = os.path.join(se, r.replace("/", os.sep))
            if not os.path.exists(target):
                errs.append("reads 指向不存在的路径（%s）: %s" % (d, r))
    idx = os.path.join(moddir, "README.md")
    if not os.path.isfile(idx):
        errs.append("缺模块索引: silicon-earth/modules/README.md")
    else:
        text = open(idx, encoding="utf-8").read()
        missing = [d for d in mods if d not in text]
        if missing:
            errs.append("模块索引漏登记: %s" % ", ".join(missing))
    subs = os.path.join(repo, "subsidiaries")
    if os.path.isdir(subs):
        for line in sorted(os.listdir(subs)):
            if not os.path.isdir(os.path.join(subs, line)):
                continue
            if not os.path.isfile(os.path.join(subs, line, "CANON.md")):
                errs.append("子公司缺条线正典: subsidiaries/%s/CANON.md" % line)
    if not os.path.isfile(os.path.join(se, "CANON.md")):
        errs.append("线 A 缺正典: silicon-earth/CANON.md")
    return errs, warns


def selftest():
    import shutil, tempfile
    ok = True
    def expect(name, cond):
        nonlocal ok
        if not cond:
            ok = False
            print("  x " + name)
    tmp = tempfile.mkdtemp()
    os.makedirs(os.path.join(tmp, "silicon-earth", "modules", "m-x"))
    os.makedirs(os.path.join(tmp, "subsidiaries", "quant"))
    open(os.path.join(tmp, "silicon-earth", "CANON.md"), "w", encoding="utf-8").write("x")
    mp = os.path.join(tmp, "silicon-earth", "modules", "m-x", "module.json")
    j = {"id": "m-x", "name": "X", "layer": "L1", "layer_name": "l", "writes": ["a/"],
         "reads": ["modules/m-x/nope.json"]}
    json.dump(j, open(mp, "w", encoding="utf-8"))
    e, _ = check(tmp)
    expect("缺模块正典必红", any("缺正典" in x for x in e))
    open(os.path.join(tmp, "silicon-earth", "modules", "m-x", "CANON.md"), "w", encoding="utf-8").write(gm.render(j))
    open(os.path.join(tmp, "silicon-earth", "modules", "README.md"), "w", encoding="utf-8").write("m-x")
    e2, _ = check(tmp)
    expect("reads 悬空必红", any("reads 指向不存在" in x for x in e2))
    expect("子公司缺条线正典必红（v2 修正项）", any("subsidiaries/quant" in x for x in e2))
    open(os.path.join(tmp, "silicon-earth", "modules", "m-x", "CANON.md"), "a", encoding="utf-8").write("\n改一行")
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
