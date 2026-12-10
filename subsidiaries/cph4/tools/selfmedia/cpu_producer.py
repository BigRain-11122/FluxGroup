# -*- coding: utf-8 -*-
"""cpu_producer.py — CPU 常驻生产者：永远有活干，且只干有价值的活。

循环：
  1) 补新产物（enqueue --auto）
  2) 队列空 -> 造"维护批"：
       library-sheet-<组>  整库按目录分组出接触板（人眼快速过素材）
       proxy1080-<clip>    loop 片段出 1080p 代理（审片/送审用）
       preview             把已完成片段重拼预览
       audit-<song>        逐曲 BPM/节拍网格（多曲排产要用）
  3) 用 N 个 worker 排干
  4) sleep 30 再来
"""
import io, json, os, subprocess, sys, time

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
sys.path.insert(0, os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia"))
import importlib.util as il

spec = il.spec_from_file_location("cp", os.path.join(ROOT, "subsidiaries", "cph4", "tools", "selfmedia", "cpu_pool.py"))
cp = il.module_from_spec(spec); spec.loader.exec_module(cp)

MED = r"K:\Fluxgroup\FluxGroup\subsidiaries\media\mv-album-001-jay"
SONGS = {"stone": r"K:\Fluxgroup\FluxGroup\subsidiaries\cph4\fleet\mv0001-handover\audio\mv001_source_320k.mp3"}


def log(m):
    line = time.strftime("[%H:%M:%S] ") + m
    print(line, flush=True)
    with io.open(r"K:\Fluxgroup\FluxGroup\subsidiaries\cph4\fleet\mv-album-001-jay\cpu-producer.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def open_jobs():
    return [r for r in cp.load_q() if r.get("state") == "OPEN"]


def add(row):
    rows = cp.load_q()
    if any(r["id"] == row["id"] for r in rows):
        return False
    rows.append(row); cp.save_q(rows); return True


def make_work():
    n = 0
    # a) 整库接触板（按目录分组，每 12 段一张）
    for d in getattr(cp, "LIB_DIRS", []):
        if not os.path.isdir(d):
            continue
        clips = [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith(".mp4")]
        for i in range(0, len(clips), 12):
            jid = "libsheet:%s:%02d:%d" % (os.path.basename(d), i // 12, int(time.time() // 120))
            if add({"id": jid, "type": "sheet", "frames": clips[i:i + 12], "state": "OPEN", "tries": 0}):
                n += 1
    # b) loop 片段的 1080p 代理
    cl = os.path.join(MED, "clips-loop")
    if os.path.isdir(cl):
        for f in sorted(os.listdir(cl)):
            if f.endswith("_768.mp4"):
                p = os.path.join(cl, f)
                jid = "proxy1080:" + f[:-4]
                if add({"id": jid, "type": "proxy", "path": p, "state": "OPEN", "tries": 0}):
                    n += 1
    # c) 逐镜 60fps 补帧（重活，分桶可重产）
    if os.path.isdir(cl):
        for f in sorted(os.listdir(cl)):
            if f.endswith("_768.mp4"):
                jid = "interp60:%s:%d" % (f[:-4], int(time.time() // 120))
                if add({"id": jid, "type": "interp60", "path": os.path.join(cl, f),
                        "state": "OPEN", "tries": 0}):
                    n += 1
    # d) 预览重编
    if os.path.isdir(cl) and any(f.endswith("_768.mp4") for f in os.listdir(cl)):
        if add({"id": "preview4k:loop:%d" % int(time.time() // 120), "type": "preview4k", "state": "OPEN", "tries": 0}):
            n += 1
    log("made work: +%d" % n)
    return n


def main():
    hours = float(sys.argv[1]) if len(sys.argv) > 1 else 12.0
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    end = time.time() + hours * 3600
    log("PRODUCER start (%.1fh, %d workers)" % (hours, workers))
    while time.time() < end:
        cp.enqueue_auto()
        if not open_jobs():
            make_work()
        if open_jobs():
            cp.run(workers)
        else:
            log("no work available; sleep")
            time.sleep(5)
        time.sleep(2)
    log("PRODUCER end")


if __name__ == "__main__":
    main()
