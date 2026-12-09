# -*- coding: utf-8 -*-
"""B9 · 入籍 / 命名：admit() 与 rename()

缺口（2026-12-05）：13,977 人的户籍只能靠 gen_wave3 整波补，单个新人没有官方的登记口子；
改名只能手改 JSON，改错 id 就等于换了一个人。

本脚本给两个函数 + 一个 CLI：
  admit(spec)   按 spec 生成一名完整七面居民，id 续号（现有最大 +1），落盘前跑契约检查
  rename(pid)   只改 called / name，**id 不变**；同区重名拒绝并给候选

纪律：
  · 契约只有一个源：CONTRACTS/world.schema.json。检查直接用 tools/world_ops.py 的
    _check_obj（同一份代码，不是抄一份），host / species / gender / alignment / memory_span
    等枚举一个都不放过；
  · 「未了的事」同区不重复：撞了就按 gen_wave3.build_unfinished 的方式换一条（人话组合，
    不用裸序数——下游模型会把序数抄进台词）；
  · 写盘走「临时文件 + fsync + os.replace」：people.json 与 regions.json 先在临时件里
    写好并 fsync，再逐个 replace；中途失败回滚已替换的，读者永远看不到半截户籍；
  · 幂等：spec 带 request_id，重复提交返回同一个人，不重复造人（回执在 data/census/admit-log.jsonl）；
  · 默认 dry-run，--apply 才落盘。

用法：
  python modules/m-p1-resident/src/census/admit.py --spec '{"called":"查验","region_id":"R07",
      "power":"封锁区","org":"关卡","function":"查验","guild":"关卡","request_id":"REQ-1"}'
  python modules/m-p1-resident/src/census/admit.py --rename P23951 --called 查验二 [--apply]
  （测试用 --people / --regions / --log 指到临时副本，不碰真实户籍）
"""
import argparse
import importlib.util
import json
import os
import random
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, "..", ".."))
ROOT = os.path.dirname(os.path.dirname(MOD))
SRC = os.path.join(MOD, "src")
sys.path.insert(0, SRC)

import store  # noqa: E402
from census import gen_wave3  # noqa: E402

PEOPLE = os.path.join(MOD, "data", "people.json")
REGIONS = os.path.join(ROOT, "modules", "m-w1-regions", "data", "regions.json")
SCHEMA = os.path.join(ROOT, "CONTRACTS", "world.schema.json")
LEDGER = os.path.join(MOD, "data", "census", "admit-log.jsonl")

# 七面：族源 species / 宿主 host / 职能 function+guild / 体征 vital / 需求 needs /
#       记忆跨度 memory_span / 未了的事 unfinished
DRIVES = ("species", "host", "function", "guild", "vital", "needs", "memory_span", "unfinished")
REQUIRED = ("called", "region_id", "power", "org", "function", "guild")

# spec 里允许出现的键（多一个都算拼错，宁可拒绝也别静默丢掉）
ALLOWED = set(REQUIRED) | set(DRIVES) | {
    "request_id", "name", "role", "alignment", "gender", "age",
    "generation", "parent", "origin", "earth_link",
}

DEFAULT_SPECIES = "silicon"      # 城里主流是硅基（wave3 口径 72/28）
DEFAULT_HOST = "机源"            # 人源留给地球侧入籍者，要显式写
DEFAULT_VITAL = ["感知", "协作"]
DEFAULT_NEEDS = ["温度", "算力"]
DEFAULT_SPAN = "三年"
DEFAULT_ORIGIN = "新来"          # 新登记的人，来处就是"新来"
DEFAULT_EARTH = "无"
NAME_SUFFIX = ("二", "三", "四", "五")


class Rejected(Exception):
    """契约 / 规则不过：带 problems 列表，CLI 打印后 rc=1。"""

    def __init__(self, problems):
        if isinstance(problems, str):
            problems = [problems]
        self.problems = list(problems)
        super(Rejected, self).__init__("；".join(self.problems))


# ---------------- 契约 ----------------

_CONTRACT = {}


def _contract():
    """tools/world_ops.py 的 _check_obj + 契约里 person 的定义。同一套检查，不另抄。"""
    if not _CONTRACT:
        with open(SCHEMA, encoding="utf-8") as f:
            schema = json.load(f)
        spec = importlib.util.spec_from_file_location(
            "world_ops_contract", os.path.join(ROOT, "tools", "world_ops.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _CONTRACT["check"] = mod._check_obj
        _CONTRACT["person"] = schema["definitions"]["person"]
    return _CONTRACT


def contract_problems(person):
    """按契约查一遍。_check_val 只查 minimum，所以 maximum 在这里补上。"""
    c = _contract()
    problems = []
    c["check"](person, c["person"], "admit", problems)
    for key, sub in c["person"].get("properties", {}).items():
        v = person.get(key)
        cap = sub.get("maximum")
        if isinstance(cap, int) and isinstance(v, int) and not isinstance(v, bool) and v > cap:
            problems.append("admit.%s: %r 超过上限 %d" % (key, v, cap))
    return problems


# ---------------- 读写 ----------------

def _load_world(people_path, regions_path):
    doc = store.load_json(people_path, None)
    if not doc or not isinstance(doc.get("people"), list):
        raise Rejected("读不到户籍：%s" % people_path)
    reg = store.load_json(regions_path, None)
    if not reg or not isinstance(reg.get("regions"), list):
        raise Rejected("读不到区域：%s" % regions_path)
    return doc, reg


def _region_people(people, rid):
    return [p for p in people if p.get("region_id") == rid]


def _used_unfinished(people, rid):
    return {p.get("unfinished") for p in _region_people(people, rid) if p.get("unfinished")}


def _next_id(people):
    return "P%05d" % (max(int(p["id"][1:]) for p in people) + 1)


def _load_ledger(log_path):
    rows = []
    if not os.path.exists(log_path):
        return rows
    with open(log_path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:                                   # noqa: BLE001
                continue
            if isinstance(obj, dict) and obj.get("request_id"):
                rows.append(obj)
    return rows


def _append_ledger(log_path, row):
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


# ---------------- 原子写 ----------------

def _stage_json(path, obj, indent):
    """写进同目录的唯一临时件并 fsync；返回临时路径（还没覆盖目标）。"""
    d = os.path.dirname(path)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=os.path.basename(path) + ".", suffix=".tmp", dir=d)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=indent)
            f.flush()
            os.fsync(f.fileno())
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    return tmp


def _read_bytes(path):
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        return f.read()


def _restore_bytes(path, blob):
    if blob is None:
        return
    d = os.path.dirname(path)
    fd, tmp = tempfile.mkstemp(prefix=os.path.basename(path) + ".", suffix=".rb", dir=d)
    with os.fdopen(fd, "wb") as f:
        f.write(blob)
        f.flush()
        os.fsync(f.fileno())
    store._replace_with_retry(tmp, path)


def _commit_files(pairs):
    """pairs = [(path, obj, indent)]：先全部 stage（写+fsync），再逐个 replace。
    任何一个 replace 失败，把已经换上去的恢复成原字节，然后原样抛出——不留半套。"""
    staged = []
    originals = {}
    try:
        for path, obj, indent in pairs:
            originals[path] = _read_bytes(path)
            staged.append((_stage_json(path, obj, indent), path))
        done = []
        try:
            for tmp, path in staged:
                store._replace_with_retry(tmp, path)
                done.append(path)
        except BaseException:
            for path in done:
                try:
                    _restore_bytes(path, originals[path])
                except Exception:                               # noqa: BLE001
                    pass
            raise
    finally:
        for tmp, _ in staged:
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except OSError:
                    pass


# ---------------- 造人 ----------------

def _req_str(spec, key):
    v = spec.get(key)
    if not isinstance(v, str) or not v.strip():
        raise Rejected("spec.%s 必须是非空字符串（现在：%r）" % (key, v))
    return v.strip()


def _str_list(spec, key):
    v = spec.get(key)
    if v is None:
        return None
    if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
        raise Rejected("spec.%s 必须是字符串数组（现在：%r）" % (key, v))
    return list(v)


def _resolve_unfinished(rid, given, used, rng, home):
    """同区不重复。给了就用给的（没撞的话）；撞了就按 gen_wave3 的方式换一条。
    返回 (最终文本, 被换掉的原文或 None)。"""
    if given and given not in used:
        used.add(given)
        return given, None
    try:
        pick = gen_wave3.build_unfinished(rid, used, rng, home=home)
    except RuntimeError:
        # gen_wave3 的池子（每区约 300 条 + 地点×物件 350 条）不够一个上万人的区用；
        # 按同一手法把组合展开（起头 × 事 × 地点 × 物件），仍是人话、仍无裸序数。
        pick = _wide_unfinished(rid, used, home)
    return pick, given


def _wide_unfinished(rid, used, home):
    bases = gen_wave3.HOME_UNFINISHED if home else gen_wave3.UNFINISHED[rid]
    for base in bases:
        core = base.rstrip("。")
        for head in ("想", "答应过要", "一直想", "还惦记着要", "打算"):
            stem = core
            for h0 in ("想", "答应过", "记得", "手里有"):
                if stem.startswith(h0):
                    stem = stem[len(h0):]
                    break
            for place in gen_wave3.PLACES:
                for detail in gen_wave3.DETAILS:
                    cand = "%s%s，在%s那边也提过%s。" % (head, stem, place, detail)
                    if cand not in used:
                        used.add(cand)
                        return cand
    raise RuntimeError("unfinished 池耗尽：%s" % rid)


def _build_person(spec, pid, rid, region, used, rng):
    fn = _req_str(spec, "function")
    guild = _req_str(spec, "guild")
    given_name = spec.get("name")
    if given_name is not None and not isinstance(given_name, str):
        raise Rejected("spec.name 必须是字符串或 null（现在：%r）" % (given_name,))

    person = {
        "id": pid,
        "called": _req_str(spec, "called"),
        "name": (given_name or None),
        "region_id": rid,
        "role": spec.get("role") or "%s · %s" % (fn, guild),
        "unfinished": None,                     # 下面单独解析（要同区唯一）
        "host": spec.get("host") or DEFAULT_HOST,
        "function": fn,
        "guild": guild,
        "vital": _str_list(spec, "vital") if spec.get("vital") is not None else list(DEFAULT_VITAL),
        "needs": _str_list(spec, "needs") if spec.get("needs") is not None else list(DEFAULT_NEEDS),
        "memory_span": spec.get("memory_span") or DEFAULT_SPAN,
        "species": spec.get("species") or DEFAULT_SPECIES,
        "power": _req_str(spec, "power"),
        "org": _req_str(spec, "org"),
        "alignment": spec.get("alignment") or ("烂地" if region.get("kind") == "badland" else "核心"),
        "generation": int(spec.get("generation") or 1),
        "parent": spec.get("parent"),
        "origin": spec.get("origin") or DEFAULT_ORIGIN,
        "earth_link": spec.get("earth_link") or DEFAULT_EARTH,
    }
    for extra in ("gender", "age"):
        if spec.get(extra) is not None:
            person[extra] = spec[extra]
    if not isinstance(person["role"], str):
        raise Rejected("spec.role 必须是字符串（现在：%r）" % (person["role"],))

    home = region.get("kind") == "home"
    person["unfinished"], replaced = _resolve_unfinished(
        rid, (spec.get("unfinished") or "").strip() or None, used, rng, home)
    return person, replaced


# ---------------- 入籍 ----------------

def admit(spec, people_path=None, regions_path=None, log_path=None, apply=True):
    """登记一名新居民。返回 dict（dry_run=True 时只算不写）。

    幂等：spec 带同一个 request_id，第二次调用返回同一个人，不重复造人。
    """
    people_path = people_path or PEOPLE
    regions_path = regions_path or REGIONS
    log_path = log_path or LEDGER

    spec = dict(spec or {})
    unknown = sorted(k for k in spec if k not in ALLOWED)
    if unknown:
        raise Rejected("spec 里有不认识的字段：%s（允许：%s）"
                       % ("、".join(unknown), "、".join(sorted(ALLOWED))))
    missing = [k for k in REQUIRED if not (isinstance(spec.get(k), str) and spec[k].strip())]
    if missing:
        raise Rejected("spec 缺必填：%s" % "、".join(missing))

    doc, reg = _load_world(people_path, regions_path)
    people = doc["people"]
    by_id = {r["id"]: r for r in reg["regions"]}
    rid = spec["region_id"].strip()
    if rid not in by_id:
        raise Rejected("region_id %r 不存在（在册：%s）" % (rid, "、".join(sorted(by_id))))

    request_id = spec.get("request_id")
    if request_id is not None and not isinstance(request_id, str):
        raise Rejected("spec.request_id 必须是字符串（现在：%r）" % (request_id,))

    # 幂等：同一 request_id 已经登记过、且人还在户籍里 → 直接返回，不再造人
    if request_id:
        hit = next((r for r in _load_ledger(log_path) if r.get("request_id") == request_id), None)
        if hit:
            old = next((p for p in people if p.get("id") == hit.get("id")), None)
            if old is not None:
                return {
                    "ok": True, "action": "admit", "dry_run": not apply, "idempotent": True,
                    "id": old["id"], "person": old,
                    "region": {"id": rid, "population": by_id[rid].get("population")},
                    "request_id": request_id, "ledger": log_path,
                }

    region = by_id[rid]
    used = _used_unfinished(people, rid)
    rng = random.Random("admit|%s|%s|%s" % (request_id or "", rid, spec.get("called") or ""))

    # id 续号：现有最大 +1（同一份户籍算一次，重复调用不会跳号）
    pid = _next_id(people)
    person, replaced = _build_person(spec, pid, rid, region, used, rng)

    problems = contract_problems(person)
    if person["region_id"] not in by_id:
        problems.append("admit.region_id: %s 不存在" % person["region_id"])
    if person["unfinished"] in _used_unfinished(people, rid):
        problems.append("admit.unfinished: 与同区已有的人重复：%s" % person["unfinished"])
    if problems:
        raise Rejected(problems)

    population_after = int(region.get("population") or 0) + 1
    result = {
        "ok": True, "action": "admit", "dry_run": not apply, "idempotent": False,
        "id": pid, "person": person,
        "region": {"id": rid, "population": population_after},
        "replaced_unfinished": replaced,
        "request_id": request_id, "ledger": log_path,
    }
    if not apply:
        return result

    doc["people"] = people + [person]
    region["population"] = population_after
    _commit_files([(people_path, doc, 1), (regions_path, reg, 2)])
    if request_id:
        _append_ledger(log_path, {
            "request_id": request_id, "id": pid, "called": person["called"],
            "region_id": rid, "at": _now(),
        })
    return result


# ---------------- 改名 ----------------

def rename(pid, called=None, name=None, people_path=None, apply=True):
    """只改称呼 / 姓名，id 不变。同区 called 重名拒绝，并给候选。"""
    people_path = people_path or PEOPLE
    if called is None and name is None:
        raise Rejected("rename 至少要给 called 或 name 之一")
    if called is not None and (not isinstance(called, str) or not called.strip()):
        raise Rejected("called 必须是非空字符串（现在：%r）" % (called,))
    if name is not None and not isinstance(name, str):
        raise Rejected("name 必须是字符串或 null（现在：%r）" % (name,))

    doc = store.load_json(people_path, None)
    if not doc or not isinstance(doc.get("people"), list):
        raise Rejected("读不到户籍：%s" % people_path)
    people = doc["people"]
    who = next((p for p in people if p.get("id") == pid), None)
    if who is None:
        raise Rejected("%s 不在户籍里" % pid)

    old = {"called": who.get("called"), "name": who.get("name")}
    new_called = called.strip() if called is not None else None
    people_in_region = _region_people(people, who.get("region_id"))
    old_id = who["id"]

    if new_called is not None and new_called != who.get("called"):
        taken = {p.get("called") for p in people_in_region if p.get("id") != old_id}
        if new_called in taken:
            cands = _candidates(new_called, taken, who.get("function"))
            raise ObjectWithCandidates(
                "%s 区已经有人叫「%s」——同区重名会把两个人说成一个人"
                % (who.get("region_id"), new_called), cands)

    changed = (new_called is not None and new_called != who.get("called")) or \
              (name is not None and name != who.get("name"))

    result = {
        "ok": True, "action": "rename", "dry_run": not apply, "id": old_id,
        "region_id": who.get("region_id"), "changed": changed,
        "old": old,
        "new": {"called": new_called if new_called is not None else old["called"],
                "name": name if name is not None else old["name"]},
    }
    if not apply or not changed:
        return result

    who["called"] = new_called if new_called is not None else who.get("called")
    if name is not None:
        who["name"] = name
    problems = contract_problems(who)
    if problems:
        # 理论上到不了；到了说明户籍里本来就有坏行，别把坏行写回去
        raise Rejected(problems)
    store.dump_json(people_path, doc, indent=1)
    return result


def _candidates(called, taken, function=None):
    out = []
    if function and function != called and function not in taken:
        out.append(function)
    for suf in NAME_SUFFIX:
        cand = called + suf
        if cand not in taken and cand not in out:
            out.append(cand)
    return out[:4]


class ObjectWithCandidates(Rejected):
    """重名拒绝：除 problems 外还带候选（CLI 会一起打印）。"""

    def __init__(self, message, candidates):
        super(ObjectWithCandidates, self).__init__([message])
        self.candidates = list(candidates)
        self.message = message

    def as_dict(self):
        return {"ok": False, "problems": self.problems, "candidates": self.candidates}


def _now():
    import datetime
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ---------------- CLI ----------------

def main(argv=None):
    ap = argparse.ArgumentParser(description="入籍 / 命名（默认 dry-run）")
    ap.add_argument("--spec", help="入籍 spec（JSON 字符串）")
    ap.add_argument("--rename", metavar="PID", help="要改名的人，如 P23951")
    ap.add_argument("--called", help="新称呼（--rename 用）")
    ap.add_argument("--name", help="新姓名（--rename 用，可空字符串）")
    ap.add_argument("--apply", action="store_true", help="真落盘（默认只试算）")
    ap.add_argument("--people", help="people.json 路径（测试指到临时副本）")
    ap.add_argument("--regions", help="regions.json 路径（测试指到临时副本）")
    ap.add_argument("--log", help="入籍回执 admit-log.jsonl 路径（测试指到临时副本）")
    a = ap.parse_args(argv)

    if not a.spec and not a.rename:
        ap.print_usage(sys.stderr)
        print("要给 --spec 或 --rename 之一", file=sys.stderr)
        return 2

    try:
        if a.spec:
            try:
                spec = json.loads(a.spec)
            except Exception as e:                              # noqa: BLE001
                print(json.dumps({"ok": False, "problems": ["--spec 不是合法 JSON：%s" % e]},
                                 ensure_ascii=False, indent=1))
                return 1
            out = admit(spec, people_path=a.people, regions_path=a.regions,
                        log_path=a.log, apply=a.apply)
        else:
            out = rename(a.rename, called=a.called, name=a.name,
                         people_path=a.people, apply=a.apply)
    except ObjectWithCandidates as e:
        print(json.dumps(e.as_dict(), ensure_ascii=False, indent=1))
        return 1
    except Rejected as e:
        print(json.dumps({"ok": False, "problems": e.problems}, ensure_ascii=False, indent=1))
        return 1

    print(json.dumps(out, ensure_ascii=False, indent=1))
    if out.get("dry_run"):
        print("（试算，未写盘。加 --apply 落盘）", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
