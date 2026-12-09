# -*- coding: utf-8 -*-
"""m-b1-output · 自检：成文日报 3–6 句、40–220 字；--oneline 仍是一行 ≤100 字"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
FORBIDDEN = ("赋能", "闭环", "维度", "首先", "其次", "总之", "值得一提")


def run(*args):
    return subprocess.run([sys.executable, "-B", os.path.join(HERE, "make.py")] + list(args),
                          cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=60)


def sentences(t):
    return len([s for s in t.replace("！", "。").replace("？", "。").split("。") if s.strip()])


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    p = run()
    out = (p.stdout or "").strip()
    if p.returncode != 0:
        print("✗ 日报跑不出来（rc=%d）：%s" % (p.returncode, (p.stderr or "").strip()))
        return 1
    if not (40 <= len(out) <= 220):
        print("✗ 成文日报应为 40–220 字（实际 %d）" % len(out))
        return 1
    if not (3 <= sentences(out) <= 6):
        print("✗ 成文日报应为 3–6 句（实际 %d）" % sentences(out))
        return 1
    hit = [w for w in FORBIDDEN if w in out]
    if hit:
        print("✗ 出现禁词：%s" % "、".join(hit))
        return 1
    if "第" not in out or "天" not in out:
        print("✗ 缺天数")
        return 1

    one = run("--oneline")
    line = (one.stdout or "").strip()
    if one.returncode != 0 or len(line.splitlines()) != 1:
        print("✗ --oneline 应为一句话（实际 %d 行，rc=%d）"
              % (len(line.splitlines()), one.returncode))
        return 1
    if len(line) > 100 or "第" not in line or "天" not in line:
        print("✗ --oneline 格式不对（%d 字）：%s" % (len(line), line[:40]))
        return 1

    js = run("--json")
    try:
        obj = json.loads((js.stdout or "").strip())
        assert obj["text"] == out and isinstance(obj["sources"], list)
    except Exception as ex:  # noqa: BLE001
        print("✗ --json 不对：%s" % ex)
        return 1

    print("✓ 成文日报 %d 字 / %d 句：%s…" % (len(out), sentences(out), out[:36]))
    print("✓ 一行版 %d 字：%s…" % (len(line), line[:36]))
    print("✓ 机读版：第 %d 天 · 来源 %d 条" % (obj["day"], len(obj["sources"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
