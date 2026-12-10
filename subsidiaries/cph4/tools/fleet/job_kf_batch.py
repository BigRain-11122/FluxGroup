#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""job_kf_batch.py - the missing actuator for a KF production job.

One command replaces the manual sequence (stop resident LLM -> free VRAM -> start
ComfyUI lowvram -> emit/run batch -> release):
  acquire GPU lease -> ensure ComfyUI -> run mv_kf_batch -> write receipt -> release.

Usage:
  python3 job_kf_batch.py --node bm-a --prompts P.json --out D:\\...\\batch1 [--limit 30]
"""
import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime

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
sys.path.insert(0, HERE)
import gpu_lease  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--node", default="bm-a")
    ap.add_argument("--prompts", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--only", default="")
    ap.add_argument("--need-mb", type=int, default=12000)
    ap.add_argument("--keep-gpu", action="store_true")
    # 2026-11-14：卡上的命令不带模型参数时，默认名可能是别的机器的量化档
    # （本机没有 krea2_turbo_int8_convrot）-> 整批秒失败。这里透传，让卡能在任意机器落地。
    ap.add_argument("--unet", default="")
    ap.add_argument("--clip", default="")
    ap.add_argument("--width", type=int, default=0)
    ap.add_argument("--height", type=int, default=0)
    ap.add_argument("--steps", type=int, default=0)
    a = ap.parse_args()

    t0 = time.time()
    # 2026-11-14 实锚：drama kf 卡的 prompts 根本不在盘上，却先抢了 GPU 租约（TTL 2h），
    # 随后进程挂死不释放 -> 真正的 mv-kf 批被判 LEASE-BUSY 打回，整机空转。
    # 铁律：必败的任务不许碰租约。先验输入，再领卡。
    if not os.path.isfile(a.prompts):
        print("JOB-KF ABORT prompts missing: %s（未领取 GPU 租约）" % a.prompts)
        return 1
    try:
        _n = len(json.load(open(a.prompts, encoding="utf-8")))
    except Exception as e:
        print("JOB-KF ABORT prompts unreadable: %s (%s)" % (a.prompts, type(e).__name__))
        return 1
    job_id = "kf:" + os.path.basename(a.prompts) + ":" + a.out
    rc = gpu_lease.acquire(a.node, a.need_mb, True,
                           owner="job_kf_batch@%s" % a.node, job_id=job_id)
    if rc != 0:
        print("JOB-KF ABORT lease rc=%d job=%s" % (rc, job_id))
        return 1
    cmd = [sys.executable, os.path.join(ROOT, "subsidiaries", "cph4", "tools", "mv_kf_batch.py"),
           "--prompts", a.prompts, "--out", a.out, "--limit", str(a.limit)]
    for flag, val in (("--only", a.only), ("--unet", a.unet), ("--clip", a.clip),
                      ("--width", a.width), ("--height", a.height), ("--steps", a.steps)):
        if val not in ("", 0, None):
            cmd += [flag, str(val)]
    # 挂了也要放开卡：一镜按 150s 上限估，至少 10 分钟，最多 4 小时。
    tmo = max(600, min(14400, 240 + 150 * _n))
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=tmo)
        tail = "\n".join((p.stdout or "").splitlines()[-15:])
        print(tail)
        receipt = {
            "job": "kf_batch", "node": a.node, "prompts": a.prompts, "out": a.out,
            "limit": a.limit, "rc": p.returncode, "seconds": round(time.time() - t0, 1),
            "ts": datetime.now().isoformat(timespec="seconds"),
            "stdout_tail": tail,
            "stderr_tail": "\n".join((p.stderr or "").splitlines()[-10:]),
        }
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, "_job_receipt.json"), "w", encoding="utf-8") as f:
            json.dump(receipt, f, ensure_ascii=False, indent=1)
        return p.returncode
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or b"")
        if isinstance(out, bytes):
            out = out.decode("utf-8", "replace")
        receipt = {
            "job": "kf_batch", "node": a.node, "prompts": a.prompts, "out": a.out,
            "limit": a.limit, "rc": -9, "seconds": round(time.time() - t0, 1),
            "ts": datetime.now().isoformat(timespec="seconds"),
            "timeout_s": tmo,
            "stdout_tail": "\n".join(out.splitlines()[-15:]),
            "stderr_tail": "TIMEOUT after %ds" % tmo,
        }
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, "_job_receipt.json"), "w", encoding="utf-8") as f:
            json.dump(receipt, f, ensure_ascii=False, indent=1)
        return 1
    finally:
        if not a.keep_gpu:
            gpu_lease.release(a.node)


if __name__ == "__main__":
    sys.exit(main())
