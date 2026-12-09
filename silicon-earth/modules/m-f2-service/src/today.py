# -*- coding: utf-8 -*-
"""世界当日只读视图（B5 · /today）。

给客户端/外部一个「当天世界」的只读快照，摊平成一份可直接读的 JSON：
  {day, seq, regions:[{id,name,state,positivity}],
   events_today:[{id,type,text,region_id}],
   counts:{events,regions,growing,stalled},
   generated_from:{time_sha8,state_sha8}}

数据来源（全部只读，一个字节都不写回世界）：
  time.json    —— modules/m-w2-clock/data/time.json    （day / seq）
  events.jsonl —— modules/m-w2-clock/data/events.jsonl（只取 day == 今天 的行）
  state.json   —— modules/m-w3-settle/data/state.json （九区 positivity / state）

铁律：today() 是纯函数——只读、无副作用、同输入同输出（没有时间戳）。数据缺失或
损坏时返回 {"error": "..."}，绝不抛栈（调用方永远拿到一份可解析的 JSON）。

用法：
  python modules/m-f2-service/src/today.py               # 打印 JSON（默认）
  python modules/m-f2-service/src/today.py --json        # 同上
  python modules/m-f2-service/src/today.py --serve --port 8765
      只读 HTTP：GET /today → 200 JSON（Cache-Control: no-store）；
                其余路径 404；非 GET 方法 405。绑定 127.0.0.1，只读、不落盘。
  --root <dir>  指定世界根目录（默认项目根；测试用临时副本）。
"""
import argparse
import hashlib
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys

HERE = Path(__file__).resolve()
PROJECT_ROOT = HERE.parents[3]  # .../silicon-earth （src → m-f2-service → modules → 根）
TIME_REL = Path("modules") / "m-w2-clock" / "data" / "time.json"
EVENTS_REL = Path("modules") / "m-w2-clock" / "data" / "events.jsonl"
STATE_REL = Path("modules") / "m-w3-settle" / "data" / "state.json"


def _sha8(raw):
    """整份文件字节的 sha256 前 8 位十六进制，用来标记「这份视图是从哪版数据算出来的」。"""
    return hashlib.sha256(raw).hexdigest()[:8]


def _event_day(event):
    """事件所属日（int）。坏行/缺字段 → None（不参与当日筛选，也不崩）。"""
    try:
        return int(event.get("day"))
    except (TypeError, ValueError, AttributeError):
        return None


def _read_events(path):
    """逐行读事件流；坏行跳过（当日视图不该被一行脏数据拖垮）。缺文件由调用方转 error。"""
    events = []
    with path.open(encoding="utf-8-sig") as stream:
        for line in stream:
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if isinstance(record, dict):
                events.append(record)
    return events


def today(root=None):
    """只读的世界当日视图。root 默认项目根；测试可指向临时副本。

    只读、确定性（无时间戳，同输入两次逐字节一致）。任何缺件/坏数据都返回
    {"error": "..."} 而不抛栈。
    """
    base = Path(root) if root else PROJECT_ROOT
    time_path = base / TIME_REL
    events_path = base / EVENTS_REL
    state_path = base / STATE_REL

    # 1) 时钟与结算：缺件即 error（没有它们就谈不上「当日」）
    try:
        time_raw = time_path.read_bytes()
        state_raw = state_path.read_bytes()
    except OSError as exc:
        return {"error": "缺少世界数据：%s" % exc}
    try:
        time_doc = json.loads(time_raw.decode("utf-8-sig"))
        state_doc = json.loads(state_raw.decode("utf-8-sig"))
    except (ValueError, UnicodeDecodeError) as exc:
        return {"error": "世界数据解析失败：%s" % exc}

    try:
        day = int(time_doc["day"])
        seq = int(time_doc["seq"])
        regions = [
            {
                "id": region["id"],
                "name": region["name"],
                "state": region["state"],
                "positivity": region["positivity"],
            }
            for region in state_doc["regions"]
        ]
    except (KeyError, TypeError, ValueError) as exc:
        return {"error": "世界数据结构不符：%s" % exc}

    # 2) 事件流：缺件即 error（时钟在跑却没有事件流 = 世界不自洽）
    try:
        events = _read_events(events_path)
    except OSError as exc:
        return {"error": "缺少事件流：%s" % exc}

    events_today = [
        {
            "id": event.get("id"),
            "type": event.get("type"),
            "text": event.get("text"),
            "region_id": event.get("region_id"),
        }
        for event in events
        if _event_day(event) == day
    ]

    return {
        "day": day,
        "seq": seq,
        "regions": regions,
        "events_today": events_today,
        "counts": {
            "events": len(events_today),
            "regions": len(regions),
            "growing": sum(1 for region in regions if region["state"] == "growing"),
            "stalled": sum(1 for region in regions if region["state"] == "stalled"),
        },
        "generated_from": {
            "time_sha8": _sha8(time_raw),
            "state_sha8": _sha8(state_raw),
        },
    }


def _payload(root=None):
    """紧凑、键有序的 UTF-8 安全 JSON 串（确定性：同输入逐字节一致）。"""
    return json.dumps(today(root), ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _make_handler(root):
    """只读 HTTP 处理器：GET /today 之外一律拒绝，且全程 Cache-Control: no-store。"""

    class Handler(BaseHTTPRequestHandler):
        def _send(self, code, body):
            data = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)

        def do_GET(self):
            if self.path.split("?", 1)[0] == "/today":
                self._send(200, _payload(root))
            else:
                self._send(404, json.dumps({"error": "not found"}, ensure_ascii=False))

        def _method_not_allowed(self):
            self._send(405, json.dumps({"error": "method not allowed"}, ensure_ascii=False))

        # 只读：除 GET 外的任何方法都 405（含 HEAD/OPTIONS/PUT/DELETE/PATCH）。
        do_POST = do_PUT = do_DELETE = do_PATCH = do_HEAD = do_OPTIONS = _method_not_allowed

        def log_message(self, *args):  # 静音访问日志，别把只读服务刷成噪声
            pass

    return Handler


def _serve(port, root):
    """绑定 127.0.0.1 起只读 HTTP。port=0 时由系统分配随机端口，实际端口打到 stderr。"""
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    httpd = ThreadingHTTPServer(("127.0.0.1", port), _make_handler(root))
    host, actual_port = httpd.server_address[0], httpd.server_address[1]
    print("SERVING http://%s:%d/today" % (host, actual_port), file=sys.stderr, flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="世界当日只读视图（/today）")
    parser.add_argument("--json", action="store_true", help="打印 JSON（默认行为）")
    parser.add_argument("--serve", action="store_true", help="起只读 HTTP 服务")
    parser.add_argument("--port", type=int, default=8765, help="HTTP 端口（0=随机；默认 8765）")
    parser.add_argument("--root", default=None, help="世界根目录（默认项目根；测试用）")
    args = parser.parse_args(argv)

    if args.serve:
        return _serve(args.port, args.root)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    view = today(args.root)
    sys.stdout.write(json.dumps(view, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
    return 1 if "error" in view else 0


if __name__ == "__main__":
    raise SystemExit(main())
