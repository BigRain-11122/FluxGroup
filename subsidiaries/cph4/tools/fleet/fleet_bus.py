#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fleet_bus.py - 主控侧常驻订阅：把机队发上总线的状态落成本机可读文件。

为什么（2026-11-05 实测）：机队每 45 秒确实在发（60 秒窗口收到 8 条
$KV.FLEET_STATE.lane.result.* 与 state.*），但主控侧读回（JetStream DIRECT.GET）
是坏的——写进去不落库、读出来为空。于是"机队在报"和"主控收不到"同时成立，
主控只能看到卡标 RUNNING。正法不是修那条坏读腿，而是让主控自己订阅：
普通 pub/sub 实测可用，收到即落盘。

落盘：
  state/lane-status/<node>.json   ← lane.result.<node>   (job/elapsed/out_bytes)
  state/node-state/<node>.json    ← state.<node>          (机器自身状态)

用法：
  python3 subsidiaries/cph4/tools/fleet/fleet_bus.py            # 常驻（launchd KeepAlive）
  python3 subsidiaries/cph4/tools/fleet/fleet_bus.py --once 30  # 只订 30 秒（自检用）
"""
import argparse
import json
import os
import socket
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
ST = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "state")
sys.path.insert(0, HERE)
import fleet_lane as fl  # noqa: E402

BUCKET = fl.KV_BUCKET
RECV_LOG = os.path.join(ST, "fleet-bus.jsonl")


def _write(subject, payload):
    key = subject.split("$KV.%s." % BUCKET, 1)[-1] if BUCKET in subject else subject
    try:
        data = json.loads(payload.decode("utf-8", "replace"))
    except Exception:
        return None
    ts = datetime.now().isoformat(timespec="seconds")
    data.setdefault("received_at", ts)
    # 完工回执单独落盘：状态件会被后续 IDLE 覆盖，回执必须留得住。
    if data.get("job") and data.get("rc") is not None:
        try:
            rd = os.path.join(ST, "remote-receipts")
            os.makedirs(rd, exist_ok=True)
            rp = os.path.join(rd, "%s-%s.json" % (data.get("job"), data.get("node") or "?"))
            with open(rp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=1)
        except Exception:
            pass
    if key.startswith("lane.result."):
        node = key.split(".", 2)[-1]
        d = os.path.join(ST, "lane-status")
        os.makedirs(d, exist_ok=True)
        data["node"] = data.get("node") or node
        p = os.path.join(d, node + ".json")
    elif key.startswith("state."):
        node = key.split(".", 1)[-1]
        d = os.path.join(ST, "node-state")
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, node + ".json")
    else:
        return None
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, p)
    return p


def run(seconds=None):
    s = fl._nats_connect(fl.HUB_DEFAULT, fl.PORT_DEFAULT, 10.0)
    s.sendall(("SUB $KV.%s.> 200\r\nPING\r\n" % BUCKET).encode())
    deadline = time.time() + seconds if seconds else None
    buf = b""
    n = 0
    while True:
        if deadline and time.time() > deadline:
            break
        try:
            s.settimeout(5)
            chunk = s.recv(65536)
        except socket.timeout:
            continue
        except Exception:
            # 连接级错误（对端关闭/网断）交给重连分支，别原地空转。
            chunk = b""
        if not chunk:
            s.close()
            if deadline:
                break
            time.sleep(2)
            s = fl._nats_connect(fl.HUB_DEFAULT, fl.PORT_DEFAULT, 10.0)
            s.sendall(("SUB $KV.%s.> 200\r\nPING\r\n" % BUCKET).encode())
            buf = b""
            continue
        buf += chunk
        # NATS 服务端会周期性发 PING；两次不回 PONG 就断链。本订阅只认 MSG，
        # 之前把 PING 当噪声清掉 → 每 ~4 分钟被服务器踢一次，靠重连勉强活着。
        if b"PING\r\n" in buf:
            s.sendall(b"PONG\r\n")
            buf = buf.replace(b"PING\r\n", b"")
        # 拆 MSG <subject> <sid> <bytes>\r\n<payload>\r\n
        while True:
            i = buf.find(b"MSG ")
            if i < 0:
                buf = b""
                break
            j = buf.find(b"\r\n", i)
            if j < 0:
                break
            head = buf[i:j].split()
            # MSG <subject> <sid> [reply-to] <#bytes>：带 reply 主题时长度在第 5 段，
            # 2026-11-05 实测这里按第 4 段取长度会 TypeError/ValueError 崩掉常驻订阅。
            if len(head) < 4:
                buf = buf[j + 2:]
                continue
            try:
                size = int(head[-1])
            except Exception:
                buf = buf[j + 2:]
                continue
            subj = head[1].decode("utf-8", "replace")
            start = j + 2
            if len(buf) < start + size + 2:
                break
            payload = buf[start:start + size]
            buf = buf[start + size + 2:]
            try:
                if _write(subj, payload):
                    n += 1
            except Exception:
                pass
    s.close()
    return n


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", type=float, default=None)
    a = ap.parse_args(argv)
    n = run(a.once)
    print("[fleet-bus] wrote %d status file(s)%s" % (n, "" if a.once else " (resident)"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
