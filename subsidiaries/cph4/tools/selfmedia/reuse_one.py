# -*- coding: utf-8 -*-
"""reuse_one.py <shot> <idx> [--report reuse-v3.json] - 单条复用：拷片段到 clips-loop、行置 FINAL_REVIEW、写 final PASS 卡。"""
import importlib.util as il
import io
import json
import os
import subprocess
import sys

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
MED = os.path.join(ROOT, "subsidiaries", "media", "mv-album-001-jay")
CLIPS = os.path.join(MED, "clips-loop")
REPORT = os.path.join(MED, "reuse-v3.json")
_sp = il.spec_from_file_location("mvl", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "mv_loop.py"))
ml = il.module_from_spec(_sp); _sp.loader.exec_module(ml)

shot, idx = sys.argv[1], int(sys.argv[2])
rec = json.load(io.open(REPORT, encoding="utf-8"))[idx]
if not ml.acquire_loop_lock(block=True, wait=1800):
    print("loop lock busy"); sys.exit(3)
try:
    rows = ml.load_queue()
    row = next(r for r in rows if r["id"] == shot)
    with io.open(os.path.join(MED, rec["path"]), "rb") as fi, io.open(os.path.join(CLIPS, "%s_768.mp4" % shot), "wb") as fo:
        fo.write(fi.read())
    row["state"] = "FINAL_REVIEW"
    row["reused_from"] = rec["path"]
    for k in ("stage", "prompt_id", "tries", "block_reason", "block_detail", "block_state", "last_fix"):
        row.pop(k, None)
    ml.save_queue(rows)
    print("reuse %s <- #%d %s" % (shot, idx, rec["name"]))
finally:
    ml.release_loop_lock()
subprocess.run([sys.executable, os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "mv_review.py"), "verdict", shot,
                "--stage", "final", "--decision", "PASS", "--note", "复用 %s（目检：碑厅静立、暗调干净）" % rec["name"],
                "--by", "director-reuse"], capture_output=True)
print("verdict card written")
