# -*- coding: utf-8 -*-
"""asset_ingest.py — 自动接入 CEO 定版资产。

监视若干候选位置（Desktop / K:\Fluxgroup\inbox / subsidiaries\media\inbox）里名为「吸嘟嘟」的目录，
一旦出现就把其中的图**作为正典**接入 ASSET-CANON：
  - 图复制到 ASSET-CANON/plates/ceo-<slug>-v<n>.png
  - 写资产卡（signed_by=CEO，source=original_path）
  - 更新 registry.json 的 assets 列表
  - 写入 INGEST-LEDGER.jsonl，并把 ASSET-LOCK 解除（允许后续生产按参考图跑）

用法：python subsidiaries/cph4/tools/selfsubsidiaries/media/asset_ingest.py [--once]
"""
import argparse, hashlib, io, json, os, shutil, sys, time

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
PLATES = os.path.join(CANON, "plates")
REG = os.path.join(CANON, "registry.json")
LEDGER = os.path.join(JAY, "INGEST-LEDGER.jsonl")
LOG = os.path.join(JAY, "asset-ingest.log")

WATCH = [
    r"C:\Users\Dasheng\Desktop\吸嘟嘟",
    r"C:\Users\sjs20\Desktop\吸嘟嘟",
    r"K:\Fluxgroup\inbox\吸嘟嘟",
    r"K:\Fluxgroup\FluxGroup\subsidiaries\media\mv-album-001-jay\inbox\吸嘟嘟",
    r"K:\Fluxgroup\FluxGroup\subsidiaries\media\inbox\吸嘟嘟",
]
EXTS = (".png", ".jpg", ".jpeg", ".webp", ".psd", ".tif", ".tiff")


def log(m):
    line = time.strftime("%m-%d %H:%M:%S  ") + m
    print(line, flush=True)
    with io.open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def slug(name):
    base = os.path.splitext(os.path.basename(name))[0]
    keep = [c for c in base if c.isalnum() or c in "-_"]
    return "".join(keep)[:40] or hashlib.md5(name.encode()).hexdigest()[:8]


def ingest(root):
    os.makedirs(PLATES, exist_ok=True)
    reg = json.load(io.open(REG, encoding="utf-8")) if os.path.exists(REG) else {"assets": [], "slots": {}}
    have = {a.get("source") for a in reg["assets"]}
    n = 0
    for dp, dn, fn in os.walk(root):
        for f in sorted(fn):
            if not f.lower().endswith(EXTS):
                continue
            src = os.path.join(dp, f)
            if src in have:
                continue
            s = slug(f)
            dst = os.path.join(PLATES, "ceo-%s-v1%s" % (s, os.path.splitext(f)[1].lower()))
            try:
                shutil.copy2(src, dst)
            except Exception as e:
                log("copy fail %s: %r" % (f, e)); continue
            card = {
                "id": "ceo-" + s, "type": "ceo-defined", "version": 1,
                "plate": os.path.relpath(dst, CANON).replace("\\", "/"),
                "source": src, "signed_by": "CEO", "signed_at": time.strftime("%F %T"),
                "gate": {"kf_gate": "CEO-DEFINED", "detail": "定版件，直接作正典"},
            }
            cp = os.path.join(CANON, "ceo", "ceo-%s.json" % s)
            os.makedirs(os.path.dirname(cp), exist_ok=True)
            io.open(cp, "w", encoding="utf-8").write(json.dumps(card, ensure_ascii=False, indent=1))
            reg["assets"].append({"id": card["id"], "plate": card["plate"], "source": src, "type": "ceo-defined"})
            n += 1
            log("ingested %s -> %s" % (f, os.path.basename(dst)))
    if n:
        io.open(REG, "w", encoding="utf-8").write(json.dumps(reg, ensure_ascii=False, indent=1))
        with io.open(LEDGER, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": time.strftime("%F %T"), "root": root, "count": n}, ensure_ascii=False) + "\n")
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    while True:
        found = False
        for w in WATCH:
            if os.path.isdir(w):
                found = True
                n = ingest(w)
                if n:
                    # 资产已到位：解除资产锁，允许生产按参考图跑
                    lock = os.path.join(JAY, "ASSET-LOCK")
                    if os.path.exists(lock):
                        try: os.remove(lock)
                        except Exception: pass
                    log("CEO 定版资产接入 %d 件，ASSET-LOCK 已解除" % n)
        if not found:
            log("no 吸嘟嘟 folder yet; watching %d paths" % len(WATCH))
        if a.once:
            return
        time.sleep(120)


if __name__ == "__main__":
    main()
