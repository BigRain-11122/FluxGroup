# -*- coding: utf-8 -*-
"""resync_rows.py - 按分镜正身重置队列行（导演席改词面/改底图后的标准动作）。

用法：
  python subsidiaries/cph4/tools/selfsubsidiaries/media/resync_rows.py stone-S008,stone-S014 [NEW|KF_GATE|BURN480] [--film stone]
规则：
  - 持 loop 锁再读写队列（引擎在跑也不会被同一刻写覆盖）
  - 从 SHOTLIST-<film>-v4.json 取该镜的最新字段（词面/底图/强度/字形/运动…），行 id = <film>-<shot>
  - 清掉 tries / block_* / prompt_id / stage / last_fix / qc_fails，按给定状态重新进入状态机
    （NEW=从关键帧重出；KF_GATE=只拿现有帧重跑闸，用于"阈值重标/误杀"）
"""
import importlib.util as il
import io
import json
import os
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
JAY = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "mv-album-001-jay")
_sp = il.spec_from_file_location("mvl", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "mv_loop.py"))
ml = il.module_from_spec(_sp)
_sp.loader.exec_module(ml)

FIELDS = ("kfA", "kfB", "motion", "denoise", "denoise_b", "gate_type", "init", "dur", "src_s",
          "edl", "move", "size", "crowd", "glyph", "asset_refs", "char", "line", "lyric", "beat", "scene")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    ids = sys.argv[1].split(",")
    state = sys.argv[2] if len(sys.argv) > 2 else "NEW"
    film = "stone"
    if "--film" in sys.argv:
        film = sys.argv[sys.argv.index("--film") + 1]
    sl = json.load(io.open(os.path.join(JAY, "SHOTLIST-%s-v4.json" % film), encoding="utf-8"))
    shots = dict((x["id"], x) for x in sl["shots"])
    if not ml.acquire_loop_lock(block=True, wait=1800):
        print("loop lock busy after 30min; try again")
        return 3
    try:
        rows = ml.load_queue()
        n = 0
        for r in rows:
            if r["id"] not in ids:
                continue
            sid = r["id"][len(film) + 1:] if r["id"].startswith(film + "-") else r["id"]
            s = shots.get(sid)
            if not s:
                print("no such shot in shotlist: %s" % sid)
                continue
            for k in FIELDS:
                if k in s:
                    r[k] = s[k]
            r["state"] = state
            for k in ("stage", "prompt_id", "since", "tries", "kf_round", "burn_salt", "test_round",
                      "block_reason", "block_detail", "block_state", "last_fix", "qc_fails", "revisions", "reburns"):
                r.pop(k, None)
            n += 1
            print("resync %s -> %s (init=%s denoise=%s)" % (r["id"], state, r.get("init"), r.get("denoise")))
        ml.save_queue(rows)
        print("done %d row(s)" % n)
        return 0
    finally:
        ml.release_loop_lock()


if __name__ == "__main__":
    sys.exit(main())
