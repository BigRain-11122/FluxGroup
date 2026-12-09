# -*- coding: utf-8 -*-
"""行为派生单测（D3：让 intent 有契约、可被消费、但不越界写世界）。

跑法：python modules/m-p1-resident/tests/test_behavior.py

覆盖：幂等、全量覆盖、不写 events.jsonl、同输入同输出、参数校验、真实数据验收、
快照工具只读路由（print/diff 不落盘，dump 是唯一写盘入口）。
真实事件流只读（前后 sha 必须一致）。
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import agent  # noqa: E402
import behavior  # noqa: E402
import paths  # noqa: E402
from harness import Suite, cleanup, fresh_dir, sha  # noqa: E402

# 2026-12-08 修编码假红：Windows 子进程默认 GBK 输出中文 text，
# 测试用 utf-8 解码 → 乱码 + print|diff 自比对失败。强制子进程用 utf-8。
_ENV = dict(os.environ)
_ENV["PYTHONIOENCODING"] = "utf-8"

CODES = {r["code"] for r in agent.RULES}


def world(tmp):
    """一个可控小世界，写在临时目录里；不碰真实 data/。

    记忆/关系落在第 40 天，清单出在第 50 天：last_day 40 >= 50-30，
    所以 P0002 仍该被派去还 P0001 的人情（时间基准是清单自己的 day）。
    """
    people = [{"id": "P%04d" % i, "called": "人%d" % i, "region_id": "R01",
               "role": "守望", "unfinished": "第 %d 件事。" % i, "block": "东一街",
               "needs": [], "memory_span": "全部"} for i in range(1, 6)]
    memories = [{"id": "M0001", "person_id": "P0002", "day": 40, "kind": "kept",
                 "text": "有人帮过我。", "event_id": None, "unrecognized": None}]
    bonds = [{"a": "P0001", "b": "P0002", "helped": 1, "taught": 0, "breached": 0,
              "last_day": 40, "last_event": None}]
    return people, memories, bonds


def main():
    s = Suite("行为派生")
    tmp = fresh_dir("resident-beh-")
    try:
        people, memories, bonds = world(tmp)
        out1 = os.path.join(tmp, "behavior", "50.json")

        r1 = behavior.derive(50, out_path=out1, people=people, memories=memories, bonds=bonds)
        doc = json.load(open(out1, encoding="utf-8"))
        rows = doc["behaviors"]

        s.check("顶层结构 = {day, behaviors}", set(doc.keys()) == {"day", "behaviors"}
                and doc["day"] == 50, "键 %s" % sorted(doc.keys()))
        s.check("一人一条 · 全量覆盖", len(rows) == len(people), "%d 条" % len(rows))
        s.check("person_id 唯一且真实",
                sorted(r["person_id"] for r in rows) == sorted(p["id"] for p in people))
        s.check("每条字段 = {day, person_id, code, text}",
                all(set(r.keys()) == {"day", "person_id", "code", "text"} for r in rows))
        s.check("day 透传到每条", all(r["day"] == 50 for r in rows))
        s.check("code 全部 ∈ 规则表", all(r["code"] in CODES for r in rows),
                "、".join(sorted({r["code"] for r in rows})))
        s.check("text 全部非空", all(r["text"].strip() for r in rows))
        s.check("按 person_id 升序（确定序）",
                [r["person_id"] for r in rows] == sorted(r["person_id"] for r in rows))

        # repay 方向核对：P0002 欠 P0001，intent 应指向去找 P0001
        r_p2 = next(r for r in rows if r["person_id"] == "P0002")
        s.check("欠人情者 intent 指向给出方",
                r_p2["code"] == "repay" and "人1" in r_p2["text"], r_p2["text"])

        # 幂等
        h1 = sha(out1)
        behavior.derive(50, out_path=out1, people=people, memories=memories, bonds=bonds)
        s.check("同 day 重跑字节一致（幂等）", sha(out1) == h1)

        # 同输入同输出（另一路径重建）
        out2 = os.path.join(tmp, "other", "50.json")
        behavior.derive(50, out_path=out2, people=people, memories=memories, bonds=bonds)
        s.check("同输入 → 同输出（换路径无环境依赖）", sha(out2) == h1)

        # 删掉可重建
        os.remove(out1)
        behavior.derive(50, out_path=out1, people=people, memories=memories, bonds=bonds)
        s.check("删掉可重建", sha(out1) == h1)

        # 不同 day 只改 day 字段，规则结论不变
        out3 = os.path.join(tmp, "behavior", "51.json")
        behavior.derive(51, out_path=out3, people=people, memories=memories, bonds=bonds)
        rows3 = json.load(open(out3, encoding="utf-8"))["behaviors"]
        s.check("换 day 只改 day，code/text 不变",
                [(r["person_id"], r["code"], r["text"]) for r in rows3]
                == [(r["person_id"], r["code"], r["text"]) for r in rows])

        # 参数校验
        s.check("main 缺 --day 返回 2", behavior.main([]) == 2)
        s.check("main 非整数 day 返回 2", behavior.main(["--day", "abc"]) == 2)

        # ---------- 快照工具：只读路由不落盘（AD-001） ----------
        SNAP = os.path.join(HERE, "behavior_snapshot.py")
        PY = sys.executable

        def data_fingerprint():
            """数据区指纹：behavior/ 逐个文件哈希 + 源数据 seed 哈希。"""
            bdir = paths.BEHAVIOR
            exists = os.path.isdir(bdir)
            fp = {"behavior_directory_exists": exists}
            for name in sorted(os.listdir(bdir)) if exists else ():
                p = os.path.join(bdir, name)
                if os.path.isfile(p):
                    fp[name] = sha(p)
            fp["seed.json"] = sha(paths.SEED)
            return fp

        fp_before = data_fingerprint()

        r_print = subprocess.run([PY, SNAP, "print"], stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, env=_ENV)
        snap_text = r_print.stdout.decode("utf-8")
        snap_lines = [l for l in snap_text.splitlines() if l.strip()]
        n_all = len(agent.load_all()[0])
        s.check("print rc=0", r_print.returncode == 0)
        s.check("print 输出行数 = 当前人数",
                len(snap_lines) == n_all, "%d 行" % len(snap_lines))
        parsed = [json.loads(l) for l in snap_lines]
        s.check("print 每行含 id/code/text",
                all({"id", "code", "text"} <= set(r) for r in parsed))
        s.check("print 按 id 升序确定序",
                [r["id"] for r in parsed] == sorted(r["id"] for r in parsed))

        r_diff_stdin = subprocess.run([PY, SNAP, "diff", "--against", "-"],
                                      input=r_print.stdout,
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=_ENV)
        out_diff = r_diff_stdin.stdout.decode("utf-8")
        s.check("print | diff --against - rc=0", r_diff_stdin.returncode == 0)
        s.check("自比对结果为无变化", "行为改变 0 人" in out_diff,
                out_diff.strip().splitlines()[-1] if out_diff.strip() else "")

        baseline = os.path.join(paths.BEHAVIOR, "_t6_baseline.jsonl")
        if os.path.exists(baseline):
            r_diff_file = subprocess.run([PY, SNAP, "diff", "--against", baseline],
                                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=_ENV)
            s.check("diff --against 文件 rc=0", r_diff_file.returncode == 0)

        s.check("print/diff 全程未写数据区（指纹不变）",
                data_fingerprint() == fp_before)

        # dump 仍是唯一写盘入口，且与 print 逐字节一致
        dump_path = os.path.join(tmp, "snap", "_t.jsonl")
        r_dump = subprocess.run([PY, SNAP, "dump", "--out", dump_path],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=_ENV)
        s.check("dump --out 临时目录 rc=0", r_dump.returncode == 0)
        s.check("dump 结果与 print 逐字节一致",
                os.path.exists(dump_path)
                and open(dump_path, "rb").read() == r_print.stdout)

        # 缺基线：rc=2，且提示只读取法、不再引导 dump
        missing = os.path.join(tmp, "nope.jsonl")
        r_miss = subprocess.run([PY, SNAP, "diff", "--against", missing],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=_ENV)
        out_miss = r_miss.stdout.decode("utf-8")
        s.check("缺基线 rc=2", r_miss.returncode == 2)
        s.check("缺基线提示不再引导先跑 dump", "先跑 dump" not in out_miss)
        s.check("缺基线提示给出只读取法", "print" in out_miss and "diff" in out_miss)

        # 源码静态闸：写盘 API 只允许出现在 dump 内
        src = open(SNAP, encoding="utf-8").read()
        m = re.search(r"def dump\(.*?(?=\ndef |\Z)", src, re.S)
        outside = src[: m.start()] + src[m.end():] if m else src
        leaks = [api for api in ("makedirs", "os.replace", 'open(', '"w"')
                 if api in outside.replace("open(path, encoding", "")]
        s.check("写盘 API 仅存在于 dump 函数内", not leaks, "、".join(leaks))

    finally:
        cleanup(tmp)

    # ---------- 真实数据：只读验收 + 绝不写事件流 ----------
    try:
        before = sha(paths.EVENTS)
        people, memories, bonds, _ = agent.load_all()
        rows = behavior.build(685, people=people, memories=memories, bonds=bonds)
        s.check("真实数据 12661 人全量出 intent",
                len(rows) == len(people), "%d 条" % len(rows))
        s.check("真实数据 code 合法且 text 非空",
                all(r["code"] in CODES and r["text"].strip() for r in rows))
        s.check("真实数据 person_id 唯一",
                len({r["person_id"] for r in rows}) == len(rows))
        s.check("build 不改入参记忆", len(memories) == len(agent.load_memories(paths.MEMORY)))
        s.check("全程未写 events.jsonl（sha 不变）", sha(paths.EVENTS) == before)
    except Exception as e:  # noqa: BLE001
        s.check("真实数据行为派生", False, "%s: %s" % (type(e).__name__, e))

    return s.done()


if __name__ == "__main__":
    sys.exit(main())
