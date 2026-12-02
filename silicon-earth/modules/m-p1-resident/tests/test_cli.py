# -*- coding: utf-8 -*-
"""CLI 冒烟测试（D11：过去整条命令面没有任何测试）。

跑法：python modules/m-p1-resident/tests/test_cli.py

原则：**只读真实 data/**。任何可能落盘的命令一律把输出指到临时目录：
  · behavior 用 --out 写到临时文件，绝不写 data/behavior/；
  · 会改户籍的命令（derive/merge/split/import/gen/...）这里**只查入口存在**，不真跑；
  · coverage 是真只读的，可以直接跑并断言返回码。

覆盖：帮助与错误码、census 八模块可 import 且入口可调用、
      coverage 门槛、behavior --out、list 限流（默认 50 / --all 全量）。
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(MODULE, "src"))

CLI = os.path.join(MODULE, "cli.py")
PY = sys.executable

from harness import Suite, cleanup, fresh_dir  # noqa: E402

# 户籍生产的八个模块：入口名（run / main / merge+split）
CENSUS_MODULES = {
    "parts": ("merge", "split"),
    "import_census": ("run",),
    "gen_residents": ("main",),
    "gen_wave2": ("main",),
    "gen_silicon_life": ("main",),
    "assign_powers": ("run",),
    "coverage": ("run",),
    "grow": ("run",),
}


def run_cli(*args, timeout=180):
    p = subprocess.run([PY, CLI] + list(args), capture_output=True,
                       text=True, encoding="utf-8", errors="replace",
                       timeout=timeout)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def main():
    s = Suite("CLI 冒烟")
    tmp = fresh_dir("resident-cli-")
    try:
        # ---------- 1 帮助与错误码 ----------
        rc, out = run_cli("--help")
        s.check("--help 返回 0 且给出用法", rc == 0 and "cli.py" in out, "rc=%d" % rc)
        rc, _ = run_cli()
        s.check("无参数返回 2（用法错误）", rc == 2, "rc=%d" % rc)
        rc, out = run_cli("没有这个命令")
        s.check("未知命令返回 2 且不崩", rc == 2 and "不认识的命令" in out, "rc=%d" % rc)
        rc, out = run_cli("show")
        s.check("show 缺参数不误跑（返回 2）", rc == 2, "rc=%d" % rc)
        rc, out = run_cli("show", "P9999")
        s.check("查无此人返回 1", rc == 1 and "没有这个人" in out, "rc=%d" % rc)

        # ---------- 2 census 八模块可 import、入口可调用 ----------
        # 只查「可导入 + 入口是函数」，不真调用——真调用会改户籍源数据。
        import importlib
        missing, not_callable = [], []
        for mod_name, entries in CENSUS_MODULES.items():
            try:
                mod = importlib.import_module("census." + mod_name)
            except Exception as e:  # noqa: BLE001
                missing.append("%s:%s" % (mod_name, type(e).__name__))
                continue
            for fn in entries:
                if not callable(getattr(mod, fn, None)):
                    not_callable.append("%s.%s" % (mod_name, fn))
        s.check("census 8 个模块可导入", not missing, "、".join(missing))
        s.check("各模块 run/main/merge/split 入口可调用", not not_callable, "、".join(not_callable))

        # ---------- 3 coverage 只读 + 门槛返回码 ----------
        ids_before = _snapshot_hash(os.path.join(MODULE, "data", "people.json"))
        rc, out = run_cli("coverage", "--min", "100")
        s.check("coverage --min 100 返回 1（当前覆盖率不可能 100%）",
                rc == 1 and "覆盖率" in out, "rc=%d" % rc)
        rc, _ = run_cli("coverage", "--min", "0")
        s.check("coverage --min 0 返回 0（门槛放到 0 就该过）", rc == 0, "rc=%d" % rc)
        s.check("coverage 全程只读（people.json 哈希不变）",
                _snapshot_hash(os.path.join(MODULE, "data", "people.json")) == ids_before)

        # ---------- 4 behavior 写临时目录 ----------
        real_dir = os.path.join(MODULE, "data", "behavior")
        before_files = set(os.listdir(real_dir)) if os.path.isdir(real_dir) else set()
        out_path = os.path.join(tmp, "behavior", "685.json")
        rc, out = run_cli("behavior", "--day", "685", "--out", out_path)
        s.check("behavior --day 685 --out 临时目录 返回 0", rc == 0, "rc=%d" % rc)
        s.check("临时目录里真生成了文件", os.path.exists(out_path))
        if os.path.exists(out_path):
            doc = json.load(open(out_path, encoding="utf-8"))
            s.check("清单结构合法（day + 12661 条 behaviors）",
                    doc.get("day") == 685 and len(doc.get("behaviors", [])) == 12661,
                    "%d 条" % len(doc.get("behaviors", [])))
        rc, _ = run_cli("behavior", "--day", "685", "--out", os.path.join(tmp, "bad.txt"))
        s.check("--out 非 .json 拒绝（返回 2）", rc == 2, "rc=%d" % rc)
        rc, _ = run_cli("behavior")
        s.check("behavior 缺 --day 返回 2", rc == 2, "rc=%d" % rc)
        after_files = set(os.listdir(real_dir)) if os.path.isdir(real_dir) else set()
        s.check("--out 未污染真实 data/behavior（目录文件集合不变）",
                after_files == before_files,
                "新增 " + "、".join(sorted(after_files - before_files)) if after_files - before_files else "")

        # ---------- 5 list 限流 ----------
        rc, out = run_cli("list")
        body = [x for x in out.splitlines() if x.startswith("  P")]
        s.check("list 默认只打 50 人（12661 人不再刷屏）",
                rc == 0 and len(body) == 50, "%d 行" % len(body))
        s.check("list 默认提示另有未显示的人", "另有 12611 人未显示" in out)
        rc, out = run_cli("list", "5")
        body5 = [x for x in out.splitlines() if x.startswith("  P")]
        s.check("list 5 只打 5 人", rc == 0 and len(body5) == 5, "%d 行" % len(body5))
        rc, out = run_cli("list", "--all")
        body_all = [x for x in out.splitlines() if x.startswith("  P")]
        s.check("list --all 打全量 12661 人",
                rc == 0 and len(body_all) == 12661, "%d 行" % len(body_all))
    finally:
        cleanup(tmp)

    # ---------- 6 show / next / stats 三条主命令可用 ----------
    rc, out = run_cli("stats")
    s.check("stats 返回 0 且给出总账", rc == 0 and "实质被记住" in out, "rc=%d" % rc)
    rc, out = run_cli("next", "P0101")
    s.check("next 返回 0 且只有一句话", rc == 0 and out.strip() and "\n" not in out.strip(),
            out.strip()[:20])
    return s.done()


def _snapshot_hash(path):
    import hashlib
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
