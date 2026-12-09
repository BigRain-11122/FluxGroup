# -*- coding: utf-8 -*-
"""prune_daily · 日报归档只留最近 60 天，防止无限增长"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
OUT = os.path.join(ROOT, "REPORTS", "DAILY")
KEEP = 60


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not os.path.isdir(OUT):
        print("✓ 没有日报归档，跳过")
        return 0
    files = sorted(f for f in os.listdir(OUT) if f.endswith(".md"))
    drop = files[:-KEEP] if len(files) > KEEP else []
    for f in drop:
        os.remove(os.path.join(OUT, f))
    print(f"✓ 日报归档 {len(files)} → {len(files)-len(drop)}（删 {len(drop)}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
