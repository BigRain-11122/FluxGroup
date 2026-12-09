# -*- coding: utf-8 -*-
"""B9 验收：入籍 / 命名（admit / rename）

判据：
  A1 admit 出来的人七面齐全，role 按 function · guild 拼
  A2 id 续号：现有最大 +1，格式 P%05d
  A3 枚举合法：host / species / alignment / memory_span / origin / earth_link 都在契约枚举里
     （枚举独立从 CONTRACTS/world.schema.json 读，不调被测实现）
  A4 落盘后：人口 +1、户籍 +1，原有行一个字节没变
  A5 「未了的事」同区不重复：故意给一条已存在的，必须被换成别的，且全区无重复
  A6 幂等：同一 request_id 再 admit 不造第二个人（回执只有一行）
  A7 dry-run 不写盘（两个文件字节不变）
  A8 rename：id 不变、新称呼生效、旧称呼在同区彻底消失
  A9 rename 同区重名被拒，且给了候选
  A10 rename 只改姓名也走同一条路，id 不变
  A11 契约拒：host 不在枚举（越界字段不许落盘）
  A12 契约拒：region_id 不存在
  A13 原子写：replace 中途失败，people.json / regions.json 原字节完好，不留 .tmp
  A14 `python tools/world_ops.py validate` 绿（subprocess 真跑一次）

跑法：python modules/m-p1-resident/tests/test_admit.py
rc=0 全过 / 1 失败。
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import shutil
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(MODULE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(MODULE, "src"))
sys.path.insert(0, os.path.join(MODULE, "src", "census"))

import admit as A  # noqa: E402
from harness import Suite, cleanup, fresh_dir  # noqa: E402

PEOPLE_KEYS = ("species", "host", "function", "guild", "vital", "needs", "memory_span", "unfinished")


# ---------------- 夹具 ----------------

def _row(pid, rid, called, alignment, unfinished, function):
    return {
        "id": pid, "called": called, "name": None, "region_id": rid,
        "role": "%s · 值夜" % function, "unfinished": unfinished,
        "host": "机源", "function": function, "guild": "值夜",
        "vital": ["感知", "协作"], "needs": ["温度", "算力"], "memory_span": "三年",
        "species": "silicon", "power": "封存" if rid == "R07" else "产能方", "org": "值夜",
        "alignment": alignment, "generation": 2, "parent": None,
        "origin": "本城", "earth_link": "无",
    }


def seed_world(tmp, n_home=4, n_bad=3):
    people, n = [], 1
    for i in range(n_home):
        people.append(_row("P%05d" % n, "R01", "甲%d" % i, "核心", "原有一%d。" % i, "干活"))
        n += 1
    for i in range(n_bad):
        people.append(_row("P%05d" % n, "R07", "乙%d" % i, "烂地", "原有二%d。" % i, "值夜"))
        n += 1
    regions = [
        {"id": "R01", "name": "甲洲", "kind": "home", "population": n_home, "note": ""},
        {"id": "R07", "name": "裂谷", "kind": "badland", "population": n_bad, "note": ""},
    ]
    paths = {
        "people": os.path.join(tmp, "people.json"),
        "regions": os.path.join(tmp, "regions.json"),
        "log": os.path.join(tmp, "admit-log.jsonl"),
    }
    with open(paths["people"], "w", encoding="utf-8") as f:
        json.dump({"version": "3.3", "people": people}, f, ensure_ascii=False, indent=1)
    with open(paths["regions"], "w", encoding="utf-8") as f:
        json.dump({"version": "1.1", "regions": regions}, f, ensure_ascii=False, indent=2)
    return paths, people, regions


def jload(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def digest(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def schema_enums():
    p = os.path.join(ROOT, "CONTRACTS", "world.schema.json")
    with open(p, encoding="utf-8") as f:
        props = json.load(f)["definitions"]["person"]["properties"]
    return {k: v["enum"] for k, v in props.items() if "enum" in v}


def spec_for(**over):
    base = {"called": "查验", "region_id": "R07", "power": "封锁区", "org": "关卡",
            "function": "查验", "guild": "关卡", "request_id": "REQ-A"}
    base.update(over)
    return base


def run_admit(paths, spec, apply=True):
    return A.admit(spec, people_path=paths["people"], regions_path=paths["regions"],
                   log_path=paths["log"], apply=apply)


def run_rename(paths, pid, **kw):
    return A.rename(pid, people_path=paths["people"], apply=kw.pop("apply", True), **kw)


# ---------------- 验收 ----------------

def main():
    s = Suite("B9 入籍 / 命名")
    tmp_a = fresh_dir("admit-a-")
    tmp_b = fresh_dir("admit-b-")
    tmp_c = fresh_dir("admit-c-")
    try:
        # === 世界 A：入籍 → 幂等 → dry-run → 改名 ===
        paths, people0, regions0 = seed_world(tmp_a)
        h_people0 = digest(paths["people"])
        h_regions0 = digest(paths["regions"])

        # A7 ▸ dry-run 先跑：不写盘
        dry = run_admit(paths, spec_for(request_id="REQ-DRY"), apply=False)
        s.check("dry-run 不写盘（两文件字节不变）",
                digest(paths["people"]) == h_people0 and digest(paths["regions"]) == h_regions0
                and dry["dry_run"] and dry["id"] == "P00008",
                "dry id=%s" % dry.get("id"))

        got = run_admit(paths, spec_for())
        person = got["person"]

        # A1 ▸ 七面齐全
        seven = {k: person.get(k) for k in PEOPLE_KEYS}
        s.check("七面齐全（族源/宿主/职能/体征/需求/记忆跨度/未了的事）",
                all(seven[k] not in (None, "", [], {}) for k in PEOPLE_KEYS)
                and person["role"] == "查验 · 关卡",
                json.dumps({k: seven[k] for k in ("species", "host", "vital", "memory_span")},
                           ensure_ascii=False))

        # A2 ▸ id 续号
        nxt = "P%05d" % (max(int(p["id"][1:]) for p in people0) + 1)
        after = jload(paths["people"])["people"]
        s.check("id 续号（现有最大 +1）", person["id"] == nxt and after[-1]["id"] == nxt,
                "%s → %s" % (people0[-1]["id"], person["id"]))

        # A3 ▸ 枚举合法（独立读契约）
        enums = schema_enums()
        bad = {k: person.get(k) for k, allowed in enums.items()
               if k in person and person.get(k) not in allowed}
        s.check("枚举合法（host/species/alignment/memory_span/origin/earth_link）",
                not bad, bad and json.dumps(bad, ensure_ascii=False) or "全部在册")

        # A4 ▸ 人口 +1、户籍 +1、原有行未动
        regions_after = jload(paths["regions"])["regions"]
        r01 = next(r for r in regions_after if r["id"] == "R01")
        r07 = next(r for r in regions_after if r["id"] == "R07")
        s.check("人口 +1、户籍 +1、原有行逐字未变",
                len(after) == len(people0) + 1 and r07["population"] == 4 and r01["population"] == 4
                and after[:len(people0)] == people0,
                "R07 %d→%d 共 %d 人" % (regions0[1]["population"], r07["population"], len(after)))

        # A5 ▸ 同区 unfinished 不重复（故意撞一句已存在的）
        clash = "原有二0。"
        got2 = run_admit(paths, spec_for(request_id="REQ-CLASH", called="复查", unfinished=clash))
        region_unf = [p["unfinished"] for p in jload(paths["people"])["people"] if p["region_id"] == "R07"]
        s.check("同区 unfinished 撞车被换掉、全区不重复",
                got2["person"]["unfinished"] != clash
                and got2["replaced_unfinished"] == clash
                and len(region_unf) == len(set(region_unf)),
                "换成了：%s" % got2["person"]["unfinished"])

        # A6 ▸ 幂等
        n_before = len(jload(paths["people"])["people"])
        again = run_admit(paths, spec_for())
        n_after = len(jload(paths["people"])["people"])
        ledger = [json.loads(x) for x in open(paths["log"], encoding="utf-8") if x.strip()]
        s.check("同 request_id 不造第二个人（回执一行）",
                again["idempotent"] and again["id"] == got["id"] and n_after == n_before
                and len([x for x in ledger if x["request_id"] == "REQ-A"]) == 1,
                "人数 %d→%d" % (n_before, n_after))

        # A8 ▸ rename：id 不变、旧称呼消失
        target = next(p for p in jload(paths["people"])["people"] if p["region_id"] == "R07"
                      and p["called"] == "乙0")
        ren = run_rename(paths, target["id"], called="查验九")
        now = jload(paths["people"])["people"]
        me = next(p for p in now if p["id"] == target["id"])
        s.check("rename 后 id 不变、新称呼生效、旧称呼消失",
                ren["id"] == target["id"] and me["called"] == "查验九"
                and not any(p["called"] == "乙0" for p in now)
                and len(now) == len(people0) + 2,
                "%s：乙0 → 查验九" % target["id"])

        # A9 ▸ 重名被拒 + 候选
        other = next(p for p in now if p["region_id"] == "R07" and p["called"] == "乙1")
        dup_msg, cands = None, []
        try:
            run_rename(paths, other["id"], called="查验九")
        except A.ObjectWithCandidates as e:
            dup_msg, cands = e.as_dict(), e.candidates
        taken = {p["called"] for p in now if p["region_id"] == "R07"}
        s.check("同区重名被拒，且给了可用候选",
                dup_msg is not None and cands and all(c not in taken for c in cands),
                "候选：%s" % "、".join(cands or []))

        # A10 ▸ 只改姓名，id 不变
        name_ren = run_rename(paths, other["id"], name="周小满")
        me2 = next(p for p in jload(paths["people"])["people"] if p["id"] == other["id"])
        s.check("rename(name=) 只换姓名，id 与称呼不动",
                me2["id"] == other["id"] and me2["name"] == "周小满" and me2["called"] == "乙1"
                and name_ren["changed"],
                "%s 姓名 → 周小满" % other["id"])

        # === 世界 B：契约拒绝（不许落盘） ===
        paths_b, people_b, _ = seed_world(tmp_b)
        hb = digest(paths_b["people"])
        host_rej = None
        try:
            run_admit(paths_b, spec_for(host="工坊", request_id="REQ-B1"))
        except A.Rejected as e:
            host_rej = e.problems
        s.check("契约拒：host 越界（工坊 不在 自立/机源/人源）",
                host_rej and any("host" in x for x in host_rej) and digest(paths_b["people"]) == hb,
                (host_rej or ["没拒"])[0])

        region_rej = None
        try:
            run_admit(paths_b, spec_for(region_id="R99", request_id="REQ-B2"))
        except A.Rejected as e:
            region_rej = e.problems
        s.check("契约拒：region_id 不存在",
                region_rej and any("R99" in x for x in region_rej) and digest(paths_b["people"]) == hb,
                (region_rej or ["没拒"])[0])

        # === 世界 C：原子写（replace 中途失败） ===
        paths_c, people_c, _ = seed_world(tmp_c)
        h_people = digest(paths_c["people"])
        h_regions = digest(paths_c["regions"])
        boom = None
        try:
            with mock.patch("os.replace", side_effect=RuntimeError("磁盘满")):
                run_admit(paths_c, spec_for(request_id="REQ-C"))
        except Exception as e:                                  # noqa: BLE001
            boom = "%s: %s" % (type(e).__name__, e)
        leftovers = [n for n in os.listdir(tmp_c) if n.endswith(".tmp") or n.endswith(".rb")]
        s.check("原子写：replace 失败 → 两个文件原样、无半截残留",
                boom is not None and digest(paths_c["people"]) == h_people
                and digest(paths_c["regions"]) == h_regions and not leftovers
                and not os.path.exists(paths_c["log"]),
                "%s；残留 %s" % (boom, leftovers or "无"))
        s.check("失败后户籍仍可读、人数不变",
                len(jload(paths_c["people"])["people"]) == len(people_c))

        # === A14：世界级体检（读真数据，只读不写） ===
        p = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "world_ops.py"), "validate"],
                           cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        tail = (p.stdout or p.stderr or "").strip().splitlines()
        s.check("world_ops validate 绿（真实数据只读）", p.returncode == 0,
                tail[-1] if tail else "无输出")
    finally:
        cleanup(tmp_a)
        cleanup(tmp_b)
        cleanup(tmp_c)

    return s.done()


if __name__ == "__main__":
    sys.exit(main())
