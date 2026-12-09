# -*- coding: utf-8 -*-
"""CLI 冒烟测试（D11：过去整条命令面没有任何测试）。

跑法：python modules/m-p1-resident/tests/test_cli.py

原则：**只读真实 data/**。任何可能落盘的命令一律把输出指到临时目录：
  · behavior 用 --out 写到临时文件，绝不写 data/behavior/；
  · census 的 merge/split 把 paths.PARTS / paths.PEOPLE 改道临时目录后真跑，
    验证往返等价（AD-002），真实 data/ 只读、前后哈希必须一致；
  · 其余会改户籍的命令（derive/import/gen/...）这里**只查入口存在**，不真跑；
  · coverage 是真只读的，可以直接跑并断言返回码。

覆盖：帮助与错误码、census 八模块可 import 且入口可调用、census merge/split
      端到端往返等价（合成数据 + 真实分区各一轮）、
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
from store import dump_json, load_json  # noqa: E402

# 真值口径（2026-12-08 修"断言写快照"假红）：人数与公共日随世界演进而变，
# 断言一律从真实数据读，不写死 12661 / 685 / 12611。数据扩编后测试不应误报。
_REAL_PEOPLE = load_json(os.path.join(MODULE, "data", "people.json"), {})
N_PEOPLE = len(_REAL_PEOPLE.get("people", []))
_T = load_json(os.path.join(MODULE, "data", "time.json"), {})
DAY = int(_T.get("day", 0))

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


def _p(pid, rid):
    """合成一个最小居民记录（census 端到端专用，不碰真实数据）。"""
    return {"id": pid, "region_id": rid, "name": "测试-" + pid,
            "power": {"money": 1, "info": 2, "time": 3},
            "asset": {"home": 100.0, "cash": 50.0}}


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
        rc, out = run_cli("show", "P0101")
        s.check("show 成功路径返回 0 且含身份/记忆/今天最该做",
                rc == 0 and "未了的事" in out and "今天最该做" in out, "rc=%d" % rc)

        # ---------- 2b derive/bonds --out 端到端（AD-009：命令级可测）----------
        # 派生改道到临时目录，与真实 memory/bonds 逐字节等价；真实 data/ 哈希不变。
        data_before = _dir_hash(os.path.join(MODULE, "data"))
        mem_out = os.path.join(tmp, "derive", "mem.json")
        rc, out = run_cli("derive", "--out", mem_out)
        bonds_out = os.path.join(tmp, "derive", "mem.bonds.json")
        s.check("derive --out 返回 0 且生成两份派生",
                rc == 0 and os.path.exists(mem_out) and os.path.exists(bonds_out), "rc=%d" % rc)
        s.check("derive --out 的记忆与真实 memory.json 逐字节等价",
                _snapshot_hash(mem_out) == _snapshot_hash(
                    os.path.join(MODULE, "data", "memory.json")))
        s.check("derive --out 的关系与真实 bonds.json 逐字节等价",
                _snapshot_hash(bonds_out) == _snapshot_hash(
                    os.path.join(MODULE, "data", "bonds.json")))
        rc, out = run_cli("derive", "--out", os.path.join(tmp, "derive", "bad.txt"))
        s.check("derive --out 非 .json 拒绝（返回 2）", rc == 2, "rc=%d" % rc)
        s.check("derive --out 全程未写真实 data/（目录哈希不变）",
                _dir_hash(os.path.join(MODULE, "data")) == data_before)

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
        out_path = os.path.join(tmp, "behavior", "%d.json" % DAY)
        rc, out = run_cli("behavior", "--day", str(DAY), "--out", out_path)
        s.check("behavior --day %d --out 临时目录 返回 0" % DAY, rc == 0, "rc=%d" % rc)
        s.check("临时目录里真生成了文件", os.path.exists(out_path))
        if os.path.exists(out_path):
            doc = json.load(open(out_path, encoding="utf-8"))
            s.check("清单结构合法（day + %d 条 behaviors）" % N_PEOPLE,
                    doc.get("day") == DAY and len(doc.get("behaviors", [])) == N_PEOPLE,
                    "%d 条" % len(doc.get("behaviors", [])))
        rc, _ = run_cli("behavior", "--day", str(DAY), "--out", os.path.join(tmp, "bad.txt"))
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
        s.check("list 默认只打 50 人（%d 人不再刷屏）" % N_PEOPLE,
                rc == 0 and len(body) == 50, "%d 行" % len(body))
        s.check("list 默认提示另有未显示的人", "另有 %d 人未显示" % (N_PEOPLE - 50) in out)
        rc, out = run_cli("list", "5")
        body5 = [x for x in out.splitlines() if x.startswith("  P")]
        s.check("list 5 只打 5 人", rc == 0 and len(body5) == 5, "%d 行" % len(body5))
        rc, out = run_cli("list", "--all")
        body_all = [x for x in out.splitlines() if x.startswith("  P")]
        s.check("list --all 打全量 %d 人" % N_PEOPLE,
                rc == 0 and len(body_all) == N_PEOPLE, "%d 行" % len(body_all))

        # ---------- 6 migrate-needs（T8 迁移脚本的安全闸门）----------
        # 只验「默认预演不写盘」和「缺 --yes 拒绝写盘」两条安全语义；
        # 真正写盘会改 data/regions 源数据，属人工批准范围，测试里绝不触发。
        parts_dir = os.path.join(MODULE, "data", "regions")
        parts_before = _dir_hash(parts_dir)
        rc, out = run_cli("migrate-needs", "--ratio", "0.10")
        s.check("migrate-needs 默认预演返回 0 且明说未写盘",
                rc == 0 and "预演模式" in out and "未写任何文件" in out, "rc=%d" % rc)
        s.check("预演给出兜底预估（unfinished 人数）", "unfinished" in out)
        rc, out = run_cli("migrate-needs", "--ratio", "0.10", "--apply")
        s.check("--apply 缺 --yes 拒绝写盘（返回 2）",
                rc == 2 and "拒绝写盘" in out, "rc=%d" % rc)
        rc, out = run_cli("migrate-needs", "--ratio", "abc")
        s.check("--ratio 非法返回 2", rc == 2, "rc=%d" % rc)
        rc, out = run_cli("migrate-needs", "--ratio", "0")
        s.check("--ratio 为 0 拒绝（返回 2）", rc == 2, "rc=%d" % rc)
        rc, out = run_cli("migrate-needs", "--revert")
        s.check("--revert 默认预演返回 0 且不写盘",
                rc == 0 and "预演模式" in out, "rc=%d" % rc)
        rc, out = run_cli("migrate-needs", "--revert", "--apply")
        s.check("--revert --apply 缺 --yes 拒绝（返回 2）",
                rc == 2 and "拒绝写盘" in out, "rc=%d" % rc)
        s.check("以上全部未改动 regions 源数据（目录哈希不变）",
                _dir_hash(parts_dir) == parts_before)

        # ---------- 7 census merge/split 端到端（AD-002 + AD-008 新语义）----------
        # split/merge 支持显式 --parts-dir/--parts-out/--people-out 与 --apply --yes：
        # 测试全程用显式参数把读写改道到临时目录，真实 data/ 只读，不再 monkeypatch。
        from census import parts as _parts
        real_people = os.path.join(MODULE, "data", "people.json")
        real_regions = os.path.join(MODULE, "data", "regions")
        people_sha_before = _snapshot_hash(real_people)
        regions_before = _dir_hash(real_regions)
        try:
            # 7.1 合成小数据：3 区乱序 → split 写盘 → merge 按 id 升序还原
            fake = [_p("P0003", "R01"), _p("P0001", "R02"), _p("P0002", "R01"),
                    _p("P0009", "R03"), _p("P0005", "R02")]
            t2 = fresh_dir("census-synth-")
            p2 = os.path.join(t2, "people.json")
            r2 = os.path.join(t2, "regions")
            import paths as _paths
            _saved_people = _paths.PEOPLE
            _paths.PEOPLE = os.path.join(t2, "no-such-people.json")
            s.check("没有 people.json 时 split 返回 1", _parts.split(["--parts-out", r2]) == 1)
            _paths.PEOPLE = p2
            dump_json(p2, {"version": "3.1", "people": fake})
            rc_dry = _parts.split(["--parts-out", r2])
            s.check("split 默认预演返回 0 且不写文件",
                    rc_dry == 0 and not os.path.isdir(r2))
            rc_no = _parts.split(["--parts-out", r2, "--apply"])
            s.check("split --apply 缺 --yes 返回 2 且不写文件",
                    rc_no == 2 and not os.path.isdir(r2))
            rc_s = _parts.split(["--parts-out", r2, "--apply", "--yes"])
            s.check("split --apply --yes 返回 0 且拆出 3 个分区文件",
                    rc_s == 0
                    and sorted(n for n in os.listdir(r2) if n.endswith(".json"))
                    == ["R01.json", "R02.json", "R03.json"])
            r01 = load_json(os.path.join(r2, "R01.json"), {})
            s.check("分片内容正确（R01 含 2 人、count=2、region 标注对）",
                    r01.get("count") == 2 and r01.get("region") == "R01"
                    and sorted(p["id"] for p in r01["people"]) == ["P0002", "P0003"])
            rc_m = _parts.merge(["--parts-dir", r2, "--people-out", p2])
            back = load_json(p2, {})
            s.check("merge 返回 0 且人数还原", rc_m == 0 and len(back["people"]) == 5)
            s.check("merge 按 id 数字升序还原",
                    [p["id"] for p in back["people"]]
                    == ["P0001", "P0002", "P0003", "P0005", "P0009"])
            s.check("往返内容无损（每人字段逐条一致）",
                    sorted(back["people"], key=lambda p: p["id"])
                    == sorted(fake, key=lambda p: p["id"]))
            cleanup(t2)

            # 7.2 真实数据往返（只读真实 data/，全在临时目录）
            t3 = fresh_dir("census-real-")
            r3 = os.path.join(t3, "regions")
            p3 = os.path.join(t3, "people.json")
            _paths.PEOPLE = p3
            os.makedirs(r3)
            import shutil
            for name in os.listdir(real_regions):
                if name.endswith(".json"):
                    shutil.copy2(os.path.join(real_regions, name),
                                 os.path.join(r3, name))
            rc_m2 = _parts.merge(["--parts-dir", r3, "--people-out", p3])
            merged = load_json(p3, {})
            orig = load_json(real_people, {})
            s.check("真实分区 merge 返回 0 且人数 = %d" % N_PEOPLE,
                    rc_m2 == 0 and len(merged.get("people", [])) == N_PEOPLE,
                    "%d 人" % len(merged.get("people", [])))
            s.check("merge 结果与真实 people.json 逐人一致",
                    merged.get("people") == orig.get("people"))
            rc_s2 = _parts.split(["--parts-out", r3, "--apply", "--yes"])
            rc_m3 = _parts.merge(["--parts-dir", r3, "--people-out", p3])
            s.check("split→merge 往返等价（二次 merge 与一次 merge 逐字段一致）",
                    rc_s2 == 0 and rc_m3 == 0
                    and load_json(p3, {}).get("people") == merged["people"])
            cleanup(t3)
        finally:
            _paths.PEOPLE = _saved_people
        s.check("census 端到端全程未写真实 data/（people.json 与 regions 哈希不变）",
                _snapshot_hash(real_people) == people_sha_before
                and _dir_hash(real_regions) == regions_before)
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


def _dir_hash(dirpath):
    """整个目录内容的合并哈希（文件名+字节），用于证明源数据未被触碰。"""
    import hashlib
    h = hashlib.sha256()
    for name in sorted(os.listdir(dirpath)):
        if name.endswith(".json"):
            h.update(name.encode("utf-8"))
            with open(os.path.join(dirpath, name), "rb") as f:
                h.update(f.read())
    return h.hexdigest()


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
