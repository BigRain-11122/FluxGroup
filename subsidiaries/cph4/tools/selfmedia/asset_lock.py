# -*- coding: utf-8 -*-
"""asset_lock.py — 设定锁定器：把选中的板登进 ASSET-CANON；签名必须是有人看过之后的显式动作。

用法：
  python subsidiaries/cph4/tools/selfsubsidiaries/media/asset_lock.py build   --spec <ASSET-SPECS-v2.json>
  python subsidiaries/cph4/tools/selfsubsidiaries/media/asset_lock.py status  --spec <...>
  python subsidiaries/cph4/tools/selfsubsidiaries/media/asset_lock.py sign    --spec <...> <id,id|all|unsigned> --by director --note "目检 时间：结论"
  python subsidiaries/cph4/tools/selfsubsidiaries/media/asset_lock.py unsign  --spec <...> <id,id> --note "为什么作废"
  python subsidiaries/cph4/tools/selfsubsidiaries/media/asset_lock.py registry --spec <...>
规则：
  - build 只登记 + 机器体检（曝光/对比/色温线），不签名
  - 板换了（内容哈希变了）= 这张卡的签名作废，必须重新目检
  - registry.json 的槽位由 spec 决定；引擎的资产闸只认"每个槽位都有人签 + 镜头引用的资产都已签"
  - 签名记录写谁签、何时、看到了什么（--note 必填）
"""
import argparse, hashlib, io, json, os, sys, time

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
JAY = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "mv-album-001-jay")
CANON = os.path.join(JAY, "ASSET-CANON")
KINDS = ("character", "location", "prop", "scene")
import importlib.util as _il

_spec = _il.spec_from_file_location("kf_gate_lib", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "kf_gate.py"))
kg = _il.module_from_spec(_spec); _spec.loader.exec_module(kg)


def now():
    return time.strftime("%F %T")


def sha(path):
    return hashlib.sha256(io.open(path, "rb").read()).hexdigest()[:16]


def load_spec(p):
    return json.load(io.open(p, encoding="utf-8"))


def card_path(a):
    return os.path.join(CANON, a["type"] + "s", a["id"] + ".json")


def load_card(a):
    try:
        return json.load(io.open(card_path(a), encoding="utf-8"))
    except Exception:
        return {}


def save_card(c, a):
    os.makedirs(os.path.dirname(card_path(a)), exist_ok=True)
    io.open(card_path(a), "w", encoding="utf-8").write(json.dumps(c, ensure_ascii=False, indent=1))


def ingest_plate(a, rel, tag):
    """把选中的板转成 JPEG(q92) 放进 ASSET-CANON/plates；返回 (仓内相对路径, 源文件哈希)。"""
    from PIL import Image
    src = os.path.join(ROOT, rel)
    if not os.path.exists(src):
        raise SystemExit("plate missing: %s" % src)
    name = "%s-v%s%s.jpg" % (a["id"], a.get("version", 1), ("-" + tag) if tag else "")
    dst_rel = "plates/" + name
    dst = os.path.join(CANON, dst_rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    h = sha(src)
    old = load_card(a)
    if not (os.path.exists(dst) and old.get("plate_sha", {}).get(tag or "main") == h):
        with Image.open(src) as im:
            im = im.convert("RGB")
            if im.size != (1344, 768):
                im = im.resize((1344, 768), Image.LANCZOS)
            im.save(dst, "JPEG", quality=92, optimize=True)
    return dst_rel, h


def cmd_build(a):
    spec = load_spec(a.spec)
    for s in spec["assets"]:
        old = load_card(s)
        c = {"id": s["id"], "type": s["type"], "version": s.get("version", 1), "name": s.get("name", ""),
             "look": s.get("look", ""), "wardrobe": s.get("wardrobe") or {}, "light": s.get("light", ""),
             "palette": s.get("palette", ""), "gen": s.get("gen") or {}, "notes": s.get("notes", []),
             "film": spec.get("film", ""), "line": s.get("line", ""), "signed_by": None, "signed_at": None, "sign_note": ""}
        for k in ("window", "locations", "characters", "props", "action", "purpose", "light_key", "era_rules"):
            if k in s:
                c[k] = s[k]
        shas = {}
        if s.get("plate"):
            rel, h = ingest_plate(s, s["plate"], "")
            c["plate"] = rel; shas["main"] = h
            for tag, prel in (s.get("plates") or {}).items():
                if tag == "main":
                    continue
                r2, h2 = ingest_plate(s, prel, tag)
                c.setdefault("plates", {})[tag] = r2; shas[tag] = h2
            kind = {"location": "place", "prop": "macro", "character": "face"}.get(s["type"], "place")
            cal = kg.load_cal(spec.get("film", ""))
            r = kg.check(os.path.join(CANON, c["plate"]), 1344, 768, kind, s.get("line", ""), cal)
            c["gate"] = {"verdict": r["verdict"], "fails": r["fails"], "ruler": r["ruler"],
                         "luma": r["checks"]["曝光"]["detail"], "warmth": r["checks"]["色温"]["detail"],
                         "hot": r["checks"]["高光占比"]["detail"], "blobs": r["checks"]["亮点团"]["detail"]}
        c["plate_sha"] = shas
        # 板没换、词面没换、之前签过 -> 签名保留；板/look/wardrobe（服装句·分线灯光句）/version 任一变了 -> 作废（必须重新目检）
        if (old.get("signed_by") and old.get("plate_sha") == shas and old.get("look") == c["look"]
                and old.get("wardrobe") == c["wardrobe"] and old.get("version") == c["version"]):
            c["signed_by"], c["signed_at"], c["sign_note"] = old["signed_by"], old["signed_at"], old.get("sign_note", "")
        else:
            c["signed_by"], c["signed_at"], c["sign_note"] = None, None, ""
            if old.get("signed_by"):
                print("SIGNATURE VOIDED (plate/look/version changed): %s" % s["id"])
        save_card(c, s)
        print("%-22s %-9s v%s  gate=%-4s %s" % (s["id"], s["type"], c["version"], (c.get("gate") or {}).get("verdict", "-"),
                                                c.get("warmth", "") if not c.get("gate") else c["gate"]["warmth"]))
    cmd_registry(a)
    return 0


def cmd_status(a):
    spec = load_spec(a.spec)
    signed = 0
    for s in spec["assets"]:
        c = load_card(s)
        g = c.get("gate") or {}
        print("%-22s %-9s v%s  %-8s %s  %s" % (s["id"], s["type"], c.get("version", "?"), c.get("signed_by") or "UNSIGNED",
                                               g.get("verdict", "-"), ("; ".join(g.get("fails") or [])) if g else ""))
        signed += 1 if c.get("signed_by") else 0
    print("signed %d / %d" % (signed, len(spec["assets"])))
    return 0


def cmd_sign(a):
    spec = load_spec(a.spec)
    if not a.note or len(a.note.strip()) < 6:
        print("a signature must say what was seen (--note)"); return 2
    ids = [s["id"] for s in spec["assets"]]
    if a.ids != "all":
        if a.ids == "unsigned":
            ids = [s["id"] for s in spec["assets"] if not load_card(s).get("signed_by")]
        else:
            ids = [x.strip() for x in a.ids.split(",") if x.strip()]
    n = 0
    for i in ids:
        s = next((x for x in spec["assets"] if x["id"] == i), None)
        if not s:
            print("no such asset:", i); continue
        c = load_card(s)
        if s.get("plate") and not c.get("plate"):
            print("not built yet:", i); continue
        c.update(signed_by=a.by, signed_at=now(), sign_note=a.note.strip())
        save_card(c, s); n += 1
    print("signed %d by %s" % (n, a.by))
    cmd_registry(a)
    return 0


def cmd_unsign(a):
    spec = load_spec(a.spec)
    for i in [x.strip() for x in a.ids.split(",") if x.strip()]:
        s = next((x for x in spec["assets"] if x["id"] == i), None)
        if not s:
            continue
        c = load_card(s)
        c.update(signed_by=None, signed_at=None, sign_note="VOIDED: " + a.note)
        save_card(c, s)
        print("unsigned", i)
    cmd_registry(a)
    return 0


def cmd_registry(a):
    spec = load_spec(a.spec)
    reg = {"policy": "资产先行：未签名的资产不得进镜头表；镜头只引用资产 id（CEO 2026-12-03 令）",
           "film": spec.get("film", ""), "updated": now(), "spec": os.path.relpath(a.spec, ROOT).replace("\\", "/"),
           "assets": [], "slots": {}}
    for s in spec["assets"]:
        c = load_card(s)
        reg["slots"].setdefault(s["type"] + "s", []).append(s["id"])
        reg["assets"].append({"id": s["id"], "type": s["type"], "version": c.get("version"), "signed_by": c.get("signed_by"),
                              "signed_at": c.get("signed_at"), "plate": c.get("plate", "")})
    io.open(os.path.join(CANON, "registry.json"), "w", encoding="utf-8").write(json.dumps(reg, ensure_ascii=False, indent=1))
    n = sum(1 for x in reg["assets"] if x["signed_by"])
    print("registry: %d/%d signed; slots %s" % (n, len(reg["assets"]), {k: len(v) for k, v in reg["slots"].items()}))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd")
    for name in ("build", "status", "registry"):
        p = sub.add_parser(name); p.add_argument("--spec", required=True)
    p = sub.add_parser("sign"); p.add_argument("--spec", required=True); p.add_argument("ids"); p.add_argument("--by", default="director"); p.add_argument("--note", default="")
    p = sub.add_parser("unsign"); p.add_argument("--spec", required=True); p.add_argument("ids"); p.add_argument("--note", default="")
    a = ap.parse_args()
    return {"build": cmd_build, "status": cmd_status, "sign": cmd_sign, "unsign": cmd_unsign, "registry": cmd_registry}[a.cmd](a) or 0


if __name__ == "__main__":
    sys.exit(main())
