# -*- coding: utf-8 -*-
"""module_map · 硅基宇宙模块分层机检（2026-12-09）

判据：
  1. 分层：每个 module.json 必须有合法 layer / layer_name；每层至少 1 模块；写集非空（L0 除外）
  2. owner 单一真源：module.json 的 owner 必须与 PLAN.json 一致，且模块必须在 PLAN 里
     （不在 PLAN = 没有 lane/machine = 不可派单）
  3. 共享段：SHARED 只用于覆盖统计（模块 writes 优先于 shared），不作硬闸
正身：silicon-earth/ARCHITECTURE-MODULES-v1.md

用法：
  python tools/module_map.py             # 一屏：层 → 模块
  python tools/module_map.py --check     # 闸：rc 0 通过 / 2 有错
  python tools/module_map.py --selftest  # 负控（含 owner 与共享段判别对）
  python tools/module_map.py --write     # 由 module.json 重新生成 OWNERS-world.json
  python tools/module_map.py --coverage  # 报告入库文件里没人认领的路径（只报告，不拦）
"""
import argparse
import collections
import datetime
import json
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
MOD = os.path.join(ROOT, "modules")
PLAN = os.path.join(ROOT, "PLAN.json")
OWNERS_WORLD = os.path.join(ROOT, "OWNERS-world.json")
LAYERS = {"L0": "契约层", "L1": "世界内核", "L2": "居民与交互", "L3": "内容生产",
          "L4": "世界装配", "L5": "服务与验收", "L6": "商业"}

# 世界树共享段：只集成席改（engine/DIRECTORY-CANON-v2.md §五「共享段（CONTRACTS/tools/正典）只集成席改」）。
# 模块自己声明的 writes 优先于本表（tools/world_ops.py 属 m-f4-qa、tools/deliver.py 属 m-f5-onboard）。
SHARED = [
    "CONTRACTS/",
    "tools/",
    "PLAN.json",
    "PLAN-QUEUE.json",
    "OWNERS-world.json",
    "ARCHITECTURE-MODULES-v1.md",
    "PARALLEL.md",
    "CONCURRENCY.md",
    "CHARTER.md",
    "DECISIONS.md",
    "DECISION-LOG.md",
    "ROADMAP.md",
    "BACKLOG.md",
    "DOMAINS.md",
    "GOVERNANCE-7X24-v1.md",
    "WORLD-CLASS-BARS-v1.md",
    "README.md",
    "STATUS.md",
    "HANDOFF.md",
    "TASK-AUDIT-20261206.md",
    "ENVIRONMENT-IMPLEMENTATION-20261207.md",
    "DECOPYRIGHT-RECEIPT-20261208.md",
    "FLEET-PARALLEL-PLAN-20261209.md",
    "WEEKEND-20261206.md",
    "WEEKEND-RUNBOOK.md",
    "weekend.cmd",
    "weekend-hidden.vbs",
    "run.cmd",
    "loopguard.cmd",
    "loopguard-hidden.vbs",
]
SHARED_OWNER = "集成席"


def under(p, pre):
    """p 是否等于 pre 或落在 pre 之下（pre 可带尾斜杠；按 / 归一）。"""
    p = (p or "").replace("\\", "/")
    pre = (pre or "").replace("\\", "/").rstrip("/")
    if not pre:
        return False
    return p == pre or p.startswith(pre + "/")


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


def load_plan():
    try:
        with open(PLAN, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def check(mods, plan=None):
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
    if plan is None:
        warns.append("读不到 PLAN.json：owner 单一真源未校验")
    else:
        errs.extend(check_owners(mods, plan))
    return errs, warns


def check_owners(mods, plan):
    """owner 单一真源：module.json 的 owner 必须等于 PLAN.json 的 owner，且模块必须在 PLAN 里。"""
    errs = []
    rows = {r.get("id"): r for r in (plan.get("modules") or [])}
    for m in mods:
        mid = m.get("id")
        if m.get("error"):
            continue
        own = (m.get("owner") or "").strip()
        if not own or own == "未指派":
            errs.append("%s: owner 未指派（PLAN.json 是 owner 的真源）" % mid)
            continue
        r = rows.get(mid)
        if r is None:
            errs.append("%s: 不在 PLAN.json（无 lane/machine，不可派单）" % mid)
            continue
        if (r.get("owner") or "").strip() != own:
            errs.append("%s: owner 与 PLAN.json 不一致（module.json=%s / PLAN=%s）"
                        % (mid, own, (r.get("owner") or "").strip()))
    return errs


def selftest():
    ok = True

    def expect(name, cond):
        nonlocal ok
        if not cond:
            ok = False
            print("  ✗ " + name)

    good = {"id": "x", "layer": "L1", "layer_name": "世界内核", "writes": ["a/"], "duty": "d",
            "owner": "世界席"}
    plan_ok = {"modules": [{"id": "x", "owner": "世界席", "lane": "A", "machine": "公司生产力机"}]}
    e, _ = check([good], plan_ok)
    expect("合法模块应通过", not e)
    bad = dict(good)
    bad.pop("layer")
    e, _ = check([bad], plan_ok)
    expect("缺 layer 必红", any("缺 layer" in x for x in e))
    bad2 = dict(good)
    bad2["layer"] = "L9"
    e, _ = check([bad2], plan_ok)
    expect("非法层必红", any("非法" in x for x in e))
    bad3 = {"id": "y", "layer": "L1", "layer_name": "世界内核", "writes": [], "duty": "d",
            "owner": "世界席"}
    e, _ = check([bad3], {"modules": [{"id": "y", "owner": "世界席"}]})
    expect("非 L0 空写集必红", any("writes" in x for x in e))
    # owner 单一真源判别对
    e = check_owners([good], {"modules": [{"id": "x", "owner": "人席"}]})
    expect("owner 与 PLAN 不一致必红", any("不一致" in x for x in e))
    e = check_owners([good], {"modules": []})
    expect("模块不在 PLAN 必红", any("不在 PLAN" in x for x in e))
    unassigned = dict(good)
    unassigned["owner"] = "未指派"
    e = check_owners([unassigned], plan_ok)
    expect("owner 未指派必红", any("未指派" in x for x in e))
    e = check_owners([good], plan_ok)
    expect("owner 一致应通过", not e)
    # under() 判别对
    expect("子路径算在段内", under("tools/lanes.py", "tools/"))
    expect("同名前缀不算段内", not under("toolsx/a.py", "tools/"))
    expect("文件前缀精确匹配", under("PLAN.json", "PLAN.json"))
    print("SELFTEST " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 2


def build_owners_world(mods):
    feats = []
    for m in mods:
        if m.get("error"):
            continue
        feats.append({
            "module": m.get("id"),
            "layer": m.get("layer"),
            "layer_name": m.get("layer_name"),
            "owner": m.get("owner"),
            "writes": m.get("writes") or [],
        })
    return {
        "generated_by": "silicon-earth/tools/module_map.py --write",
        "source": "silicon-earth/modules/*/module.json",
        "generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "note": "派生件，禁止手改：改 module.json 后重跑 --write。"
                "features=模块写集；shared=只集成席改的共享段（模块 writes 优先于 shared）。",
        "shared_owner": SHARED_OWNER,
        "shared": [{"path": p, "owner": SHARED_OWNER} for p in SHARED],
        "features": feats,
    }


def write_owners_world(mods):
    doc = build_owners_world(mods)
    with open(OWNERS_WORLD, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("已写 %s：features %d 条 · shared %d 条 · %s"
          % (os.path.relpath(OWNERS_WORLD, ROOT), len(doc["features"]), len(doc["shared"]),
             doc["generated_at"]))
    return 0


def engine_owners():
    """engine/OWNERS.json 的 shared / frozen 段（engine 侧归属的单源）。读不到就返回空。"""
    path = os.path.join(ROOT, "engine", "OWNERS.json")
    try:
        with open(path, encoding="utf-8") as f:
            own = json.load(f)
    except Exception:
        return [], []
    shared = [e.get("path", "") for e in own.get("shared", []) if e.get("path")]
    frozen = [e.get("path", "") for e in own.get("frozen", []) if e.get("path")]
    return shared, frozen


def coverage(mods):
    """入库文件里没人认领的路径（模块 writes 与共享段都不覆盖）。只报告，不拦。

    口径：模块 writes > engine/OWNERS.json shared > 世界树 SHARED；frozen 段单列为「冻结」；
    `X.meta` 随 `X` 走（OWNERS.json 规则：meta 必须随资产一起提交）。
    """
    try:
        p = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
    except Exception as e:
        print("[COVERAGE] git 不可用：%s" % e, file=sys.stderr)
        return 2
    if p.returncode != 0:
        print("[COVERAGE] git ls-files 失败：%s" % (p.stderr or "").strip(), file=sys.stderr)
        return 2
    files = [x.strip() for x in (p.stdout or "").splitlines() if x.strip()]
    writes = []
    for m in mods:
        if m.get("error"):
            continue
        for w in (m.get("writes") or []):
            writes.append((w, m.get("id")))
    eng_shared, eng_frozen = engine_owners()
    owned = shared = frozen = 0
    unowned = []
    for f in files:
        cands = [f] + ([f[:-5]] if f.endswith(".meta") else [])
        if any(under(c, w) for c in cands for w, _ in writes):
            owned += 1
        elif any(under(c, z) for c in cands for z in eng_frozen):
            frozen += 1
        elif any(under(c, s) for c in cands for s in eng_shared) or \
                any(under(c, s) for c in cands for s in SHARED):
            shared += 1
        else:
            unowned.append(f)
    total = len(files)
    print("入库文件 %d · 模块认领 %d · 共享段 %d · 冻结 %d · 无主 %d（%.1f%%）"
          % (total, owned, shared, frozen, len(unowned),
             (100.0 * len(unowned) / total) if total else 0.0))
    buckets = collections.Counter()
    samples = {}
    for f in unowned:
        parts = f.split("/")
        key = "/".join(parts[:2]) if len(parts) > 1 else parts[0]
        buckets[key] += 1
        samples.setdefault(key, []).append(f)
    for key, n in buckets.most_common(25):
        print("  %-34s %5d   例：%s" % (key, n, "、".join(samples[key][:2])))
    if len(buckets) > 25:
        print("  …另有 %d 个桶未列出" % (len(buckets) - 25))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--coverage", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    mods = load()
    if a.write:
        return write_owners_world(mods)
    if a.coverage:
        return coverage(mods)
    errs, warns = check(mods, load_plan())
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
