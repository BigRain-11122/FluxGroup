# -*- coding: utf-8 -*-
"""vendor_boundary_check · 存储层/发行层边界闸（2026-12-10，CEO 纠正后的 ADR-2）

CEO 2026-12-10 定谳：付费资产**可以入库暂存**（含 Public 仓），硬红线只有一条——
**不得进自研游戏包体/发行物**。本闸把这条红线做成机检。

判据：
  B1 [错] 出货面（engine/Build、engine/Builds、Assets/StreamingAssets）不得出现路径含
         _External 的件；出货面的文本清单里也不得出现 _External 关键字
  B2 [错] 入库的 _External 文件只允许「代码/说明」类扩展名（防止大件与素材被顺手提交）
  B3 [警] 每个 _External/Vendor/<组>/<资产> 必须能在 Assets/_External/SOURCES.md 里登记到

用法：python silicon-earth/tools/vendor_boundary_check.py [--check] [--json] [--selftest]
rc=0 通过 / 1 有违反 / 2 环境错误
"""
import argparse
import json
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))

ENGINE = "silicon-earth/engine"
EXTERNAL = ENGINE + "/Assets/_External"
SHIP_DIRS = [ENGINE + "/Build", ENGINE + "/Builds", ENGINE + "/Assets/StreamingAssets"]
ALLOWED_EXT = (".cs", ".asmdef", ".txt", ".md", ".json", ".meta", ".shader", ".hlsl", ".cginc")
TEXT_EXT = (".json", ".txt", ".md", ".xml", ".asset", ".unity", ".prefab")


def root():
    r = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=HERE,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("不在 git 仓库内", file=sys.stderr)
        sys.exit(2)
    return r.stdout.strip().replace("/", os.sep)


def tracked(repo, prefix):
    r = subprocess.run(["git", "ls-files", "-z", prefix], cwd=repo,
                       capture_output=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        return []
    return [x for x in r.stdout.split(chr(0)) if x]


def check(repo):
    errs, warns = [], []
    # B1 出货面
    ship_files = 0
    for d in SHIP_DIRS:
        p = os.path.join(repo, d.replace("/", os.sep))
        if not os.path.isdir(p):
            continue
        for dirpath, _dirs, files in os.walk(p):
            for fn in files:
                ship_files += 1
                rel = os.path.relpath(os.path.join(dirpath, fn), repo).replace(os.sep, "/")
                if "_External" in rel:
                    errs.append("B1 出货面出现外部素材路径：%s" % rel)
                    continue
                if fn.lower().endswith(TEXT_EXT):
                    try:
                        with open(os.path.join(dirpath, fn), "rb") as fh:
                            blob = fh.read(2 * 1024 * 1024)
                    except OSError:
                        continue
                    if b"_External" in blob:
                        errs.append("B1 出货面清单引用了 _External：%s" % rel)
    # B2 入库白名单
    ext_files = tracked(repo, EXTERNAL)
    bad = [f for f in ext_files if not f.lower().endswith(ALLOWED_EXT)]
    if bad:
        errs.append("B2 _External 里有 %d 个非代码/说明件入库（示例 %s）—— 素材与大件必须留盘"
                    % (len(bad), bad[0]))
    # B3 来源登记
    src = os.path.join(repo, (EXTERNAL + "/SOURCES.md").replace("/", os.sep))
    text = ""
    if os.path.isfile(src):
        with open(src, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    vendor_root = os.path.join(repo, (EXTERNAL + "/Vendor").replace("/", os.sep))
    groups = 0
    if os.path.isdir(vendor_root):
        for group in sorted(os.listdir(vendor_root)):
            gp = os.path.join(vendor_root, group)
            if not os.path.isdir(gp):
                continue
            for asset in sorted(os.listdir(gp)):
                ap = os.path.join(gp, asset)
                if not os.path.isdir(ap):
                    continue
                groups += 1
                if asset.lower() not in text.lower():
                    warns.append("B3 未在 SOURCES.md 登记：Vendor/%s/%s" % (group, asset))
    return errs, warns, {"ship_files": ship_files, "external_tracked": len(ext_files),
                         "vendor_assets": groups}


def selftest():
    ok = True

    def expect(name, cond):
        nonlocal ok
        if not cond:
            ok = False
            print("  x " + name)

    expect("代码扩展名放行", ".cs" in ALLOWED_EXT and ".asmdef" in ALLOWED_EXT)
    expect("图片扩展名拦截", ".png" not in ALLOWED_EXT)
    expect("视频扩展名拦截", ".mp4" not in ALLOWED_EXT)
    print("SELFTEST " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 2


def check_receipt(path):
    """B4：读编辑器出包回执（VendorBuildGuard 写的 vendor-boundary-receipt.json）。"""
    errs = []
    if not os.path.isfile(path):
        return ["B4 回执不存在：%s" % path]
    try:
        with open(path, encoding="utf-8-sig") as fh:
            r = json.load(fh)
    except Exception as e:  # noqa: BLE001 - 回执坏了就要报出来
        return ["B4 回执不是合法 JSON：%s" % e]
    if int(r.get("rc", 1)) != 0:
        errs.append("B4 回执 rc=%s（玩家包体含外部素材）" % r.get("rc"))
    hits = r.get("vendor_hits") or []
    if hits:
        errs.append("B4 回执列出 %d 个外部素材入包，首个 %s" % (len(hits), hits[0]))
    if int(r.get("used_assets", 0)) == 0:
        errs.append("B4 used_assets=0：出包未开 DetailedBuildReport，回执不能作判据")
    return errs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--receipt", default=None, help="编辑器出包回执 json（VendorBuildGuard 产出）")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    errs, warns, stat = check(root())
    if a.receipt:
        errs += check_receipt(a.receipt)
    if a.json:
        print(json.dumps({"errors": errs, "warnings": warns, "stats": stat}, ensure_ascii=False, indent=2))
    for e in errs:
        print("[VENDOR-BOUNDARY] " + e, file=sys.stderr)
    for w in warns:
        print("[VENDOR-BOUNDARY] WARN " + w, file=sys.stderr)
    print("外部素材边界检查：%s（错 %d / 警 %d / 入库 %d 件 / 出货面 %d 件）"
          % ("通过" if not errs else "不通过", len(errs), len(warns),
             stat["external_tracked"], stat["ship_files"]))
    return 0 if not errs else 1


if __name__ == "__main__":
    sys.exit(main())
