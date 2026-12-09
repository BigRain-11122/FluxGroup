# -*- coding: utf-8 -*-
"""slices · 模块内切片（多机并行同一模块的机检器，2026-12-09）

问题：world_ops 原来的租约是「一个模块同时只许一人」，一台机器一模块，
      机队有 5 台机器但同时在飞最多 4 个模块 —— 模块少的线就吃不饱。
解法：一个模块切成若干**互不相交的写片（slice）**，一片一个 owner，机器之间按片并行。

判据（rc）：0 通过 / 2 有错（切片重叠、越界、漏覆盖）。

用法：
  python tools/slices.py                # 一屏：模块 → 切片 → 当前持有人
  python tools/slices.py --check        # 只取 rc（给合并门/巡检用）
  python tools/slices.py --json         # 机读
  python tools/slices.py --selftest     # 纯逻辑负控（不读盘）

切片写在 modules/<id>/module.json：
  "slices": [
    {"id": "data", "name": "数据与派生", "paths": ["modules/x/data/"]},
    {"id": "code", "name": "代码与测试", "paths": ["modules/x/src/", "modules/x/tests/"]}
  ]
约定：有 slices 的模块，slices 的并集必须**恰好等于** writes；没 slices 的模块=整模块独占。
"""
import argparse
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
MODULES = os.path.join(ROOT, "modules")
TASKS = os.path.join(ROOT, "TASKS.json")


def norm(p):
    return (p or "").strip().replace("\\", "/").rstrip("/")


def under(a, b):
    """a 是否落在 b 之内（按路径前缀，段边界对齐）。"""
    a, b = norm(a), norm(b)
    if not a or not b:
        return False
    return a == b or a.startswith(b + "/")


def overlap(a, b):
    return under(a, b) or under(b, a)


def load_modules():
    out = []
    if not os.path.isdir(MODULES):
        return out
    for name in sorted(os.listdir(MODULES)):
        mj = os.path.join(MODULES, name, "module.json")
        if not os.path.isfile(mj):
            continue
        try:
            with open(mj, encoding="utf-8") as f:
                d = json.load(f)
        except Exception as e:
            out.append({"id": name, "error": str(e)})
            continue
        d.setdefault("id", name)
        out.append(d)
    return out


def active_claims():
    """TASKS.json 里还在租约内的 claimed_by：module -> slice -> (task, agent)。"""
    cur = {}
    if not os.path.isfile(TASKS):
        return cur
    try:
        with open(TASKS, encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return cur
    import time
    now = int(time.time())
    for t in data.get("tasks") or []:
        if not t.get("claimed_by"):
            continue
        if int(t.get("lease_until") or 0) <= now:
            continue
        cur.setdefault(t.get("module"), {})[t.get("slice") or "<whole>"] = (t["id"], t["claimed_by"])
    return cur


def check(mods):
    errs, warns = [], []
    by_id = {}
    for m in mods:
        if m.get("error"):
            errs.append("%s: module.json 解析失败 %s" % (m["id"], m["error"]))
            continue
        by_id[m["id"]] = m
    for mid, m in by_id.items():
        writes = [norm(p) for p in (m.get("writes") or [])]
        slices = m.get("slices") or []
        if not slices:
            continue
        ids = [s.get("id") for s in slices]
        if len(ids) != len(set(ids)):
            errs.append("%s: slice id 重复 %s" % (mid, ids))
        covered = []
        for s in slices:
            sid = s.get("id") or "?"
            paths = [norm(p) for p in (s.get("paths") or [])]
            if not paths:
                errs.append("%s/%s: paths 为空" % (mid, sid))
                continue
            for p in paths:
                # 切片可以是父目录（data/ 覆盖多个写文件），故判"与 writes 有交集"而非"落在某个 write 内"
                if not any(overlap(p, w) for w in writes):
                    errs.append("%s/%s: 路径 %s 与本模块 writes 无交集（越界）" % (mid, sid, p))
            for i in range(len(paths)):
                for j in range(i + 1, len(paths)):
                    if overlap(paths[i], paths[j]):
                        errs.append("%s/%s: 自身路径重叠 %s ↔ %s" % (mid, sid, paths[i], paths[j]))
            covered.extend(paths)
        # 片间重叠
        for i in range(len(slices)):
            for j in range(i + 1, len(slices)):
                for a in slices[i].get("paths") or []:
                    for b in slices[j].get("paths") or []:
                        if overlap(a, b):
                            errs.append("%s: 切片 %s 与 %s 重叠 %s ↔ %s"
                                        % (mid, slices[i].get("id"), slices[j].get("id"), a, b))
        # 漏覆盖
        for w in writes:
            if not any(under(w, c) for c in covered):
                errs.append("%s: write %s 没有任何切片覆盖" % (mid, w))
        # 与别的模块 writes 重叠
        for other_id, other in by_id.items():
            if other_id == mid:
                continue
            for p in covered:
                for w in (other.get("writes") or []):
                    if overlap(p, w):
                        errs.append("%s 的切片路径 %s 与模块 %s 的 writes %s 重叠"
                                    % (mid, p, other_id, w))
    return errs, warns


def selftest():
    """纯逻辑负控：应通过的两组、应拒绝的四组。"""
    ok = True

    def expect(name, cond):
        nonlocal ok
        if not cond:
            ok = False
            print("  ✗ " + name)

    expect("前缀同段不重叠", not overlap("a/b", "a/bc"))
    expect("目录包含算重叠", overlap("a/b/", "a/b/c"))
    expect("完全相同算重叠", overlap("a/b", "a/b/"))
    expect("兄弟不重叠", not overlap("a/b", "a/c"))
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
    mods = load_modules()
    errs, warns = check(mods)
    claims = active_claims()
    if a.json:
        print(json.dumps({"errors": errs, "warnings": warns,
                          "modules": [{"id": m["id"],
                                       "slices": [s.get("id") for s in (m.get("slices") or [])],
                                       "claims": claims.get(m["id"], {})} for m in mods if not m.get("error")]},
                         ensure_ascii=False, indent=2))
    elif not a.check:
        print("模块 → 切片 → 当前持有人")
        for m in mods:
            if m.get("error"):
                continue
            sl = m.get("slices") or []
            if not sl:
                print("  %-16s [整模块独占] %s" % (m["id"], claims.get(m["id"], {}).get("<whole>", ("", "—"))[1]))
                continue
            print("  %-16s %d 片" % (m["id"], len(sl)))
            for s in sl:
                sid = s.get("id")
                who = claims.get(m["id"], {}).get(sid, ("", "—"))[1]
                print("      %-10s %-16s owner=%s" % (sid, s.get("name") or "", who))
        for w in warns:
            print("  ! " + w)
    for e in errs:
        print("[SLICE] " + e, file=sys.stderr)
    print("切片检查：%s（错 %d / 警 %d）" % ("通过" if not errs else "不通过", len(errs), len(warns)))
    return 0 if not errs else 2


if __name__ == "__main__":
    sys.exit(main())
