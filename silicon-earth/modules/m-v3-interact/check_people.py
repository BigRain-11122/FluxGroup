# -*- coding: utf-8 -*-
"""m-v3-interact · 人物页自检：文件存在、含真人、体积合理"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PAGE = os.path.join(HERE, "dist", "people.html")
PEOPLE = os.path.join(ROOT, "modules", "m-p1-resident", "data", "people.json")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not os.path.exists(PAGE):
        print("✗ 没有 people.html，先跑 build_people.py")
        return 1
    html = open(PAGE, encoding="utf-8").read()
    people = json.load(open(PEOPLE, encoding="utf-8"))["people"]
    sample = [p["name"] for p in people[:3] if p.get("name")]
    missing = [n for n in sample if n not in html]
    mb = os.path.getsize(PAGE) / 1048576.0
    if missing or mb > 15:
        print(f"✗ 缺样本名 {missing} · 体积 {mb:.1f}MB")
        return 1
    print(f"✓ people.html {mb:.1f}MB · 含 {len(people)} 人")
    return 0


if __name__ == "__main__":
    sys.exit(main())
