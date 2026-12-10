# -*- coding: utf-8 -*-
"""doc_map · 文档总表与机器分工机检（2026-12-09）"""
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
DOC = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "DOC-MAP-v1.json")
MAC = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "MACHINES-v1.json")
MOD = os.path.join(ROOT, "silicon-earth", "modules")
ROOT_MD_ALLOW = {"README.md", "REPO-MAP.md", "CODELY.md", "NOW.md", "AI.md", "BRAND.md", "RULES.md"}


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def check(doc, mac, root):
    errs, warns = [], []
    cats = set((doc.get("categories") or {}).keys())
    stats = set(doc.get("statuses") or [])
    machines = set()
    for m in mac.get("machines") or []:
        machines.add(m.get("id")); machines.add(m.get("name_cn"))
    ids, paths = set(), set()
    for e in doc.get("entries") or []:
        eid, path = e.get("id"), e.get("path")
        if not eid or not path:
            errs.append("条目缺 id/path: %r" % (e,)); continue
        if eid in ids:
            errs.append("id 重复: %s" % eid)
        ids.add(eid)
        if path in paths:
            errs.append("path 重复: %s" % path)
        paths.add(path)
        if e.get("category") not in cats:
            errs.append("%s: category 非法 %r" % (eid, e.get("category")))
        if e.get("status") not in stats:
            errs.append("%s: status 非法 %r" % (eid, e.get("status")))
        if e.get("machine") not in machines:
            errs.append("%s: 归属机器不存在 %r" % (eid, e.get("machine")))
        if not os.path.exists(os.path.join(root, path.replace("/", os.sep))):
            errs.append("%s: 路径不存在 %s" % (eid, path))
    owner = {}
    for m in mac.get("machines") or []:
        # 2026-12-10：MACHINES 的 modules 改名 can_take_modules（能力面）；两字段都认
        for mid in (m.get("can_take_modules") or m.get("modules") or []):
            owner.setdefault(mid, []).append(m.get("id"))
    if os.path.isdir(MOD):
        on_disk = {d for d in os.listdir(MOD) if os.path.isfile(os.path.join(MOD, d, "module.json"))}
        for mid in sorted(on_disk):
            if mid not in owner:
                errs.append("模块未分配机器: %s" % mid)
            elif len(owner[mid]) > 1:
                errs.append("模块归属多台机器: %s -> %s" % (mid, owner[mid]))
        for mid in owner:
            if mid not in on_disk:
                warns.append("MACHINES 里的模块不存在: %s" % mid)
    loose = {}
    for rel in (".", "silicon-earth", "cph4"):
        d = os.path.join(root, rel.replace("/", os.sep))
        if not os.path.isdir(d):
            continue
        for f in os.listdir(d):
            if not f.lower().endswith(".md"):
                continue
            full = os.path.join(d, f)
            if not os.path.isfile(full):
                continue
            r = (f if rel == "." else rel + "/" + f)
            if rel == "." and f in ROOT_MD_ALLOW:
                continue
            if r in paths or (rel != "." and f == "README.md"):
                continue
            loose.setdefault(rel, 0)
            loose[rel] += 1
    allow = doc.get("loose_allow") or {}
    for rel, n in loose.items():
        lim = allow.get(rel, 0)
        if n > lim:
            warns.append("%s 根级散落 .md 超登记: %d 个（已登记 %d）" % (rel, n, lim))
    return errs, warns


def render(doc, mac):
    L = ["# 文档总表 v1（2026-12-09）\n",
         "> 由 subsidiaries/cph4/tools/fleet/doc_map.py --render 从 DOC-MAP-v1.json 生成，不要手改。\n",
         "> 判据：一个文档只有一个身份（类别 + 归属线 + 归属机器 + 状态）。\n",
         "\n## 一、文档清单\n",
         "| 类别 | id | 标题 | 路径 | 归属线 | 机器 | 状态 |",
         "|---|---|---|---|---|---|---|"]
    for e in doc.get("entries") or []:
        L.append("| %s | %s | %s | %s | %s | %s | %s |"
                 % (e.get("category"), e.get("id"), e.get("title"), e.get("path"),
                    e.get("line"), e.get("machine"), e.get("status")))
    L.append("\n## 二、类别定义\n")
    for k, v in (doc.get("categories") or {}).items():
        L.append("- **%s**：%s" % (k, v))
    L.append("\n## 三、机器分工\n")
    L.append("| 机器 | 角色 | 可做 | 禁做 | 锁 | 归属模块 |")
    L.append("|---|---|---|---|---|---|")
    for m in mac.get("machines") or []:
        L.append("| %s（%s） | %s | %s | %s | %s | %s |"
                 % (m.get("name_cn"), m.get("name_en"), m.get("role"),
                    "、".join(m.get("can") or []), "、".join(m.get("cannot") or []),
                    "、".join(m.get("locks") or []), "、".join(m.get("modules") or [])))
    L.append("\n## 四、机器规则\n")
    for r in mac.get("rules") or []:
        L.append("- " + r)
    return "\n".join(L) + "\n"


def selftest():
    ok = True
    def expect(n, c):
        nonlocal ok
        if not c:
            ok = False
            print("  ✗ " + n)
    import tempfile
    tmp = tempfile.mkdtemp()
    os.makedirs(os.path.join(tmp, "a"))
    open(os.path.join(tmp, "a", "x.md"), "w", encoding="utf-8").write("x")
    doc = {"categories": {"org": ""}, "statuses": ["live"],
           "entries": [{"id": "x", "path": "a/x.md", "category": "org", "status": "live", "machine": "m1"}]}
    mac = {"machines": [{"id": "m1", "name_cn": "M", "modules": []}]}
    e, _ = check(doc, mac, tmp)
    expect("合法条目应通过", not any("路径不存在" in x or "非法" in x for x in e))
    doc2 = json.loads(json.dumps(doc)); doc2["entries"][0]["path"] = "a/missing.md"
    e, _ = check(doc2, mac, tmp)
    expect("路径不存在必红", any("路径不存在" in x for x in e))
    doc3 = json.loads(json.dumps(doc)); doc3["entries"][0]["category"] = "nope"
    e, _ = check(doc3, mac, tmp)
    expect("类别非法必红", any("category 非法" in x for x in e))
    doc4 = json.loads(json.dumps(doc)); doc4["entries"][0]["machine"] = "ghost"
    e, _ = check(doc4, mac, tmp)
    expect("机器不存在必红", any("归属机器不存在" in x for x in e))
    print("SELFTEST " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--render", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    doc, mac = load(DOC), load(MAC)
    if a.render:
        md = render(doc, mac)
        open(os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "DOC-MAP-v1.md"), "w", encoding="utf-8", newline="").write(md)
        print("rendered DOC-MAP-v1.md")
        L = ["# 机器分工正典 v1（2026-12-09）\n",
             "> 由 subsidiaries/cph4/tools/fleet/doc_map.py --render 从 MACHINES-v1.json 生成，不要手改。\n",
             "\n## 规则\n"]
        for r in mac.get("rules") or []:
            L.append("- " + r)
        L.append("\n## 机器\n")
        L.append("| 机器 | 英文 | 角色 | 可做 | 禁做 | 锁 | 归属模块 |")
        L.append("|---|---|---|---|---|---|---|")
        for m in mac.get("machines") or []:
            L.append("| %s | %s | %s | %s | %s | %s | %s |"
                     % (m.get("name_cn"), m.get("name_en"), m.get("role"),
                        "、".join(m.get("can") or []), "、".join(m.get("canot") or m.get("cannot") or []),
                        "、".join(m.get("locks") or []), "、".join(m.get("modules") or [])))
        open(os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "MACHINES-v1.md"), "w", encoding="utf-8", newline="").write("\n".join(L) + "\n")
        print("rendered MACHINES-v1.md")
    errs, warns = check(doc, mac, ROOT)
    if a.json:
        print(json.dumps({"errors": errs, "warnings": warns}, ensure_ascii=False, indent=2))
    elif not a.check:
        print("文档 %d 条 · 机器 %d 台" % (len(doc.get("entries") or []), len(mac.get("machines") or [])))
        for w in warns:
            print("  ! " + w)
    for e in errs:
        print("[DOC] " + e, file=sys.stderr)
    print("文档检查：%s（错 %d / 警 %d）" % ("通过" if not errs else "不通过", len(errs), len(warns)))
    return 0 if not errs else 2


if __name__ == "__main__":
    sys.exit(main())
