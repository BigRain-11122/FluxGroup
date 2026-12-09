# -*- coding: utf-8 -*-
"""module_map · 硅基宇宙模块分层机检（2026-12-09）

判据：每个 module.json 必须有合法 layer；每层至少 1 模块；写集非空（L0 除外）。
正身：silicon-earth/ARCHITECTURE-MODULES-v1.md
"""
import argparse, json, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
MOD = os.path.join(ROOT, "modules")
LAYERS = {"L0": "契约层", "L1": "世界内核", "L2": "居民与交互", "L3": "内容生产",
          "L4": "世界装配", "L5": "服务与验收", "L6": "商业"}


def load():
    out = []
    if not os.path.isdir(MOD):
        return out
    for name in sorted(os.listdir(MOD)):
        mj = os.path.join(MOD, name, "module.json")
        if not os.path.isfile(mj):
            continue
        try:
            d = json.load(open(mj, encoding="utf-8"))
        except Exception as e:
            out.append({"id": name, "error": str(e)})
            continue
        d.setdefault("id", name)
        d["_dir"] = name
        out.append(d)
    return out


def check(mods):
    errs, warns = [], []
    if not mods:
        return ["modules 目录为空或不存在"], warns
    seen = set()
    for m in mods:
        mid = m.get("id")
        if m.get("error"):
            errs.append("%s: module.json 解析失败 %s" % (mid, m["error"]))
            continue
        if mid in seen:
            errs.append("模块 id 重复: %s" % mid)
        if m.get("_dir") and mid != m["_dir"]:
            errs.append("%s: module.json 的 id 与目录名不一致（目录 %s）" % (mid, m["_dir"]))
        seen.add(mid)
        lay = (m.get("layer") or "").strip()
        if not lay:
            errs.append("%s: 缺 layer 字段（见 ARCHITECTURE-MODULES-v1.md）" % mid)
        elif lay not in LAYERS:
            errs.append("%s: layer 非法 %r（只许 L0~L6）" % (mid, lay))
        elif (m.get("layer_name") or "") != LAYERS[lay]:
            errs.append("%s: layer_name 与 %s 不符（应为 %s）" % (mid, lay, LAYERS[lay]))
        writes = m.get("writes") or []
        if lay != "L0" and not writes:
            errs.append("%s: 非 L0 模块必须声明 writes（否则无法判并行）" % mid)
        if not (m.get("duty") or "").strip():
            warns.append("%s: 缺 duty（一句话职责）" % mid)
    used = {m.get("layer") for m in mods if m.get("layer") in LAYERS}
    for lay in LAYERS:
        if lay not in used:
            warns.append("层 %s（%s）没有任何模块" % (lay, LAYERS[lay]))
    return errs, warns


def selftest():
    ok = True
    def expect(name, cond):
        nonlocal ok
        if not cond:
            ok = False
            print("  ✗ " + name)
    good = {"id": "x", "layer": "L1", "layer_name": "世界内核", "writes": ["a/"], "duty": "d"}
    e, _ = check([good])
    expect("合法模块应通过", not e)
    bad = dict(good); bad.pop("layer")
    e, _ = check([bad])
    expect("缺 layer 必红", any("缺 layer" in x for x in e))
    bad2 = dict(good); bad2["layer"] = "L9"
    e, _ = check([bad2])
    expect("非法层必红", any("非法" in x for x in e))
    bad3 = {"id": "y", "layer": "L1", "layer_name": "世界内核", "writes": [], "duty": "d"}
    e, _ = check([bad3])
    expect("非 L0 空写集必红", any("writes" in x for x in e))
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
    mods = load()
    errs, warns = check(mods)
    if a.json:
        print(json.dumps({"errors": errs, "warnings": warns,
                          "modules": [{"id": m.get("id"), "layer": m.get("layer")} for m in mods]},
                         ensure_ascii=False, indent=2))
    elif not a.check:
        print("硅基宇宙 · 层 → 模块")
        for lay in LAYERS:
            rows = [m for m in mods if m.get("layer") == lay]
            print("  %s %-8s %2d 个  %s" % (lay, LAYERS[lay], len(rows),
                                            " ".join(m.get("id", "?") for m in rows)))
        for w in warns:
            print("  ! " + w)
    for e in errs:
        print("[MODULE-MAP] " + e, file=sys.stderr)
    print("分层检查：%s（错 %d / 警 %d）" % ("通过" if not errs else "不通过", len(errs), len(warns)))
    return 0 if not errs else 2


if __name__ == "__main__":
    sys.exit(main())
