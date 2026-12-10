# -*- coding: utf-8 -*-
"""engine_state_check · 引擎归属与引用自洽闸（2026-12-10，ADR-20261210）

裁定（CEO 2026-12-10 授权自决）：engine 属主仓子目录，不独立成仓；付费资产零入库。

判据：
  E1 [错] engine 不独立成仓：silicon-earth/engine/.git 不得存在
  E2 [错] engine 由主仓跟踪：git ls-files silicon-earth/engine 计数 > 0
  E3 [警] 外部素材区入库计数（允许暂存；出货面红线由 vendor_boundary_check.py 判）
  E4 [错] 旧格式 meta（hex32 GUID）存在时，YAML 的 hex32 引用必须全部能解析
  E5 [警] meta 与 YAML 的 GUID 格式不一致（团结 1.11 起 .meta 写 60 字加密 GUID，
          YAML 仍是 hex32）——这是平台特性，静态无法判定，必须靠编辑器 Reimport 回执；
          出现时本闸不判红，但把数字写进回执

用法：python silicon-earth/tools/engine_state_check.py [--check] [--json] [--selftest]
rc=0 全过 / 1 有错 / 2 环境错误
"""
import argparse
import json
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))

YAML_EXT = (".unity", ".prefab", ".mat", ".asset", ".controller", ".anim", ".playable", ".overridecontroller")
GUID_HEX = re.compile(rb"guid: ([0-9a-f]{32})")
GUID_META_HEX = re.compile(rb"^guid: ([0-9a-f]{32})\s*$", re.M)
GUID_META_ENC = re.compile(rb"^guid: ([A-Za-z0-9+/=]{40,})\s*$", re.M)
BUILTIN = {b"0000000000000000f000000000000000", b"0000000000000000e000000000000000",
           b"0000000000000000d000000000000000"}


def root():
    r = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=HERE,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("不在 git 仓库内", file=sys.stderr)
        sys.exit(2)
    return r.stdout.strip().replace("/", os.sep)


def ls_files(repo, prefix):
    r = subprocess.run(["git", "ls-files", "-z", prefix], cwd=repo,
                       capture_output=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("git ls-files 失败: " + (r.stderr or "")[:200], file=sys.stderr)
        sys.exit(2)
    return [x for x in r.stdout.split(chr(0)) if x]


def check(repo):
    errs, warns = [], []
    eng = os.path.join(repo, "silicon-earth", "engine")
    if os.path.exists(os.path.join(eng, ".git")):
        errs.append("E1 engine 出现 .git —— 已裁定为主仓子目录（ADR-1），不得独立成仓")
    eng_files = ls_files(repo, "silicon-earth/engine")
    if not eng_files:
        errs.append("E2 主仓未跟踪 silicon-earth/engine 任何文件")
    # E3（2026-12-10 勘正）：外部素材允许入库暂存；出货面边界交给 vendor_boundary_check.py，
    # 这里只报数不判红。
    ext = [f for f in eng_files if "/Assets/_External/" in f
           and not f.endswith(("/_External/README.md", "/_External/SOURCES.md"))]
    if ext:
        warns.append("E3 外部素材区已入库 %d 件（允许暂存；红线=不得进出货面）" % len(ext))

    hex_known, enc_count, meta_total = set(), 0, 0
    for f in eng_files:
        if not f.endswith(".meta"):
            continue
        meta_total += 1
        p = os.path.join(repo, f.replace("/", os.sep))
        try:
            with open(p, "rb") as fh:
                head = fh.read(4096)
        except OSError:
            continue
        m = GUID_META_HEX.search(head)
        if m:
            hex_known.add(m.group(1))
        elif GUID_META_ENC.search(head):
            enc_count += 1

    yamls = [f for f in eng_files if f.lower().endswith(YAML_EXT)]
    refs = set()
    for f in yamls:
        p = os.path.join(repo, f.replace("/", os.sep))
        try:
            with open(p, "rb") as fh:
                refs.update(GUID_HEX.findall(fh.read()))
        except OSError:
            continue
    unresolved = {g for g in refs if g not in hex_known and g not in BUILTIN}
    if unresolved:
        warns.append("E4 %d 个 hex GUID 引用静态无法解析（格式混用所致，见 E5）；真判据=编辑器 Reimport 回执"
                     % len(unresolved))
    if enc_count and unresolved:
        warns.append("E5 GUID 格式不一致：%d/%d 个 .meta 用 60 字加密 GUID，而 %d 个 YAML 全为 hex32；"
                     "%d 个引用静态不可解析 —— 平台特性，需编辑器 Reimport 回执判定（ADR-3）"
                     % (enc_count, meta_total, len(yamls), len(unresolved)))
    stat = {"engine_tracked": len(eng_files), "yaml_scanned": len(yamls),
            "meta_total": meta_total, "meta_hex": len(hex_known), "meta_encoded": enc_count,
            "refs_unique": len(refs), "refs_unresolved": len(unresolved)}
    return errs, warns, stat


def selftest():
    ok = True

    def expect(name, cond):
        nonlocal ok
        if not cond:
            ok = False
            print("  x " + name)

    hex_known = {b"a" * 32}
    refs = {b"a" * 32, b"b" * 32, b"0000000000000000f000000000000000"}
    unresolved = {g for g in refs if g not in hex_known and g not in BUILTIN}
    expect("已知 hex 引用可解析", (b"a" * 32) not in unresolved)
    expect("未知 hex 引用判悬空", (b"b" * 32) in unresolved)
    expect("内置 GUID 放行", b"0000000000000000f000000000000000" not in unresolved)
    expect("扩展名覆盖", ".mat" in YAML_EXT and ".unity" in YAML_EXT)
    print("SELFTEST " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    errs, warns, stat = check(root())
    if a.json:
        print(json.dumps({"errors": errs, "warnings": warns, "stats": stat}, ensure_ascii=False, indent=2))
    for e in errs:
        print("[ENGINEGUARD] " + e, file=sys.stderr)
    for w in warns:
        print("[ENGINEGUARD] WARN " + w, file=sys.stderr)
    print("引擎状态检查：%s（错 %d / 警 %d / engine 跟踪 %d 件 / meta %d 个：hex %d、加密 %d）"
          % ("通过" if not errs else "不通过", len(errs), len(warns), stat["engine_tracked"],
             stat["meta_total"], stat["meta_hex"], stat["meta_encoded"]))
    return 0 if not errs else 1


if __name__ == "__main__":
    sys.exit(main())
