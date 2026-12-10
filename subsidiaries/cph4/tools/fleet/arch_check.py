# -*- coding: utf-8 -*-
"""arch_check · 全集团分层架构机检（2026-12-09）

判据：①每个子公司至少 3 层、每层至少 1 模块；②模块路径必须真实存在
      （子公司是独立子仓、本机没克隆时，路径无从机检 → 记警不记错，否则新机 clone 后闸必红）；
      ③同一子公司内路径不重叠；④跨子公司路径不重叠；⑤LINES-v1.json 的 org 子公司必须全部登记；
      ⑥线 1 的模块数必须与 silicon-earth/modules 实际一致。
正身：subsidiaries/cph4/fleet/ARCHITECTURE-v1.json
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
ARCH = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "ARCHITECTURE-v1.json")
LINES = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "LINES-v1.json")
MIN_LAYERS = 3


def norm(p):
    return (p or "").replace("\\", "/").rstrip("/")


def overlap(a, b):
    a, b = norm(a), norm(b)
    return bool(a and b) and (a == b or a.startswith(b + "/") or b.startswith(a + "/"))


def load_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def check(arch, lines, root, strict_paths=False):
    """strict_paths=False（默认）：路径不在盘上 → 记警。独立子仓（subsidiaries/quant/subsidiaries/gaming/）
    与本地目录（subsidiaries/media/）在别的机器 clone 后本来就不在，强判等于让所有新机红。
    strict_paths=True：路径不在盘上 → 记错（给已完整配置的机器/发布前用）。"""
    errs, warns = [], []
    subs = []
    for line in arch.get("lines") or []:
        if line.get("id") == "B":
            subs = line.get("subsidiaries") or []
    if not subs:
        return ["架构里没有子公司（line B）"], warns

    # ⑤ LINES 覆盖
    try:
        org_subs = [s.get("name_cn") for l in load_json(LINES)["org"]["lines"]
                    if l.get("id") == "B" for s in (l.get("subsidiaries") or [])]
    except Exception as e:
        org_subs = []
        errs.append("LINES-v1.json 读取失败: %s" % e)
    arch_names = [s.get("name_cn") for s in subs]
    for n in org_subs:
        if n not in arch_names:
            errs.append("LINES 里的子公司 %s 未在 ARCHITECTURE 登记" % n)
    for n in arch_names:
        if org_subs and n not in org_subs:
            warns.append("ARCHITECTURE 里的 %s 不在 LINES org 中" % n)

    # ①②③④
    all_paths = []   # (sub_name, path)
    for s in subs:
        name = s.get("name_cn") or "?"
        layers = s.get("layers") or []
        if len(layers) < MIN_LAYERS:
            errs.append("%s: 只有 %d 层（至少 %d 层）" % (name, len(layers), MIN_LAYERS))
        ids = [l.get("layer") for l in layers]
        if len(ids) != len(set(ids)):
            errs.append("%s: 层 id 重复 %s" % (name, ids))
        mods_seen = set()
        for lay in layers:
            mods = lay.get("modules") or []
            if not mods:
                errs.append("%s/%s: 没有模块" % (name, lay.get("layer")))
            for m in mods:
                mid = m.get("id") or "?"
                if mid in mods_seen:
                    errs.append("%s: 模块 id 重复 %s" % (name, mid))
                mods_seen.add(mid)
                paths = m.get("paths") or []
                if not paths:
                    errs.append("%s/%s: 模块 %s 没写 paths" % (name, lay.get("layer"), mid))
                for p in paths:
                    if not os.path.exists(os.path.join(root, norm(p).replace("/", os.sep))):
                        (errs if strict_paths else warns).append(
                            "%s: 模块 %s 的路径不在盘上 %s" % (name, mid, p))
                    all_paths.append((name, p))
        # 子公司内重叠（只看本子公司，避免跨子公司重复报）
        local = [p for (sn, p) in all_paths if sn == name]
        for i in range(len(local)):
            for j in range(i + 1, len(local)):
                if overlap(local[i], local[j]):
                    errs.append("%s: 路径重叠 %s ↔ %s" % (name, local[i], local[j]))
    # 跨子公司重叠
    for i in range(len(all_paths)):
        for j in range(i + 1, len(all_paths)):
            if all_paths[i][0] != all_paths[j][0] and overlap(all_paths[i][1], all_paths[j][1]):
                errs.append("跨子公司路径重叠 %s(%s) ↔ %s(%s)"
                            % (all_paths[i][0], all_paths[i][1], all_paths[j][0], all_paths[j][1]))

    # ⑥ 线 1 模块数
    for line in arch.get("lines") or []:
        if line.get("id") != "A":
            continue
        md = os.path.join(root, line.get("modules_dir", "").replace("/", os.sep))
        actual = len([d for d in os.listdir(md)
                      if os.path.isfile(os.path.join(md, d, "module.json"))]) if os.path.isdir(md) else 0
        if line.get("module_count") != actual:
            errs.append("线 1 模块数不一致：架构 %s / 实际 %d" % (line.get("module_count"), actual))
    return errs, warns


def selftest():
    import tempfile
    ok = True
    def expect(n, c):
        nonlocal ok
        if not c:
            ok = False
            print("  ✗ " + n)
    tmp = tempfile.mkdtemp()
    os.makedirs(os.path.join(tmp, "a")); os.makedirs(os.path.join(tmp, "b"))
    good = {"lines": [{"id": "A", "modules_dir": "a", "module_count": 0},
                      {"id": "B", "subsidiaries": [
                          {"name_cn": "S", "layers": [
                              {"layer": "L0", "modules": [{"id": "m1", "paths": ["a"]}]},
                              {"layer": "L1", "modules": [{"id": "m2", "paths": ["b"]}]},
                              {"layer": "L2", "modules": [{"id": "m3", "paths": []}]}]}]}]}
    e, _ = check(good, LINES, tmp)
    expect("空路径必红", any("没写 paths" in x for x in e))
    expect("层数不足不报（3 层）", not any("至少" in x for x in e))

    # 负控：独立子仓（subsidiaries/quant/gaming）与本地目录（media）在别的机器 clone 后不在盘上，
    # 默认只能记警；strict_paths=True 时必须红（给配齐了的机器/发布前用）
    gone = {"lines": [{"id": "B", "subsidiaries": [{"name_cn": "G", "dirs": ["nogit"],
            "layers": [{"layer": "L0", "modules": [{"id": "x", "paths": ["nogit/missing"]}]},
                       {"layer": "L1", "modules": [{"id": "y", "paths": ["nogit/y"]}]},
                       {"layer": "L2", "modules": [{"id": "z", "paths": ["nogit/z"]}]}]}]}]}
    e2, w2 = check(gone, LINES, tmp)
    expect("默认：路径不在盘上 → 记警不记错", not any("不在盘上" in x for x in e2))
    expect("默认：路径不在盘上 → 必须留告警", any("不在盘上" in x for x in w2))
    e3, _ = check(gone, LINES, tmp, strict_paths=True)
    expect("--strict-paths：路径不在盘上必须红", any("不在盘上" in x for x in e3))
    print("SELFTEST " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--strict-paths", action="store_true",
                    help="路径不在盘上即判错（默认只记警：独立子仓/本地目录 clone 后不在）")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not os.path.isfile(ARCH):
        print("缺 ARCHITECTURE-v1.json", file=sys.stderr)
        return 2
    arch = load_json(ARCH)
    errs, warns = check(arch, LINES, ROOT, strict_paths=a.strict_paths)
    if a.json:
        print(json.dumps({"errors": errs, "warnings": warns}, ensure_ascii=False, indent=2))
    elif not a.check:
        print("全集团分层架构")
        for line in arch.get("lines") or []:
            print("  线 %s %s" % (line.get("id"), line.get("name_cn")))
            for s in line.get("subsidiaries") or []:
                n = sum(len(l.get("modules") or []) for l in s.get("layers") or [])
                print("     %-10s %d 层 / %d 个可并行单元  %s"
                      % (s.get("name_cn"), len(s.get("layers") or []), n, ",".join(s.get("dirs") or [])))
        for w in warns:
            print("  ! " + w)
    for e in errs:
        print("[ARCH] " + e, file=sys.stderr)
    print("架构检查：%s（错 %d / 警 %d）" % ("通过" if not errs else "不通过", len(errs), len(warns)))
    return 0 if not errs else 2


if __name__ == "__main__":
    sys.exit(main())
