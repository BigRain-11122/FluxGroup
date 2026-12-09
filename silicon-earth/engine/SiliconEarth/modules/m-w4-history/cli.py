# -*- coding: utf-8 -*-
"""
m-w4-history · 纪年 CLI

用法：
  python modules/m-w4-history/cli.py eras                 # 人类可读
  python modules/m-w4-history/cli.py eras --json          # 规范化 JSON
  python modules/m-w4-history/cli.py eras --json --out modules/m-w4-history/data/history.json
可选：
  --events PATH   事件流（默认先找 modules/m-w2-clock/data/events.jsonl，缺失则退回模块内快照）
  --out PATH      把结果写进这个文件（相对 silicon-earth 根解析）
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import history  # noqa: E402


def _resolve(path):
    return path if os.path.isabs(path) else os.path.join(ROOT, path)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    ap = argparse.ArgumentParser(description="硅基地球 · 纪年：用一件大事给年代命名（确定性、零模型）")
    sub = ap.add_subparsers(dest="cmd")
    eras = sub.add_parser("eras", help="算出年代列表")
    eras.add_argument("--json", action="store_true", help="输出规范化 JSON")
    eras.add_argument("--events", default=None, help="事件流 jsonl（默认 m-w2-clock 的 events.jsonl，缺失退回快照）")
    eras.add_argument("--out", default=None, help="把结果写到这个文件（相对 silicon-earth 根）")
    args = ap.parse_args(argv)

    if args.cmd != "eras":
        ap.print_help()
        return 2

    events = history.load_events(_resolve(args.events) if args.events else None)
    result = history.compute(events)

    text = history.dumps(result) if args.json else history.render(result)
    print(text)

    if args.out:
        path = _resolve(args.out)
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write((history.dumps(result) if args.json else text).rstrip("\n") + "\n")
        print("✓ 已写入 %s（%d 个年代 · %d 条事件）" % (
            os.path.relpath(path, ROOT).replace("\\", "/"), result["era_count"], result["event_count"]),
            file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
