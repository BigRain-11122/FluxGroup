# -*- coding: utf-8 -*-
"""
presence · 在场登记（B37 第 1 件，2026-12-05）

一句话：**谁此刻在城里、在哪一区**。两名真人同区时，这张表是"谁该替谁做"的唯一依据。

只做三件事，别的一概不管：
  check_in(player_id, region_id, day)  → 到场（同日重复 = 原样覆盖，内容逐字节一致）
  check_out(player_id, day)            → 离场（状态转 away，留最后在线日）
  present(region_id, day)              → 该区此刻在场的玩家 id 列表（按 id 升序）

存储：`modules/m-v3-interact/data/presence.json`
  {"version": "1.0",
   "players": {"P0101": {"player_id": "P0101", "region_id": "R01",
                         "last_day": 5, "status": "present"}}}

边界（同 DOMAINS §四 / m-b4-billing）：
  · 只写自己的 data/presence.json（tmp + os.replace 原子写，断电不会留下半份表）
  · 不写 events.jsonl（在场不是世界事件）、不接真实登录态、不管账号
  · 没有"自动离场"：status 只由 check_out 改。day 只记录最后在线日，并给 present/away 做"别问过去"的边界

用法：
  from presence import check_in, check_out, present
  check_in("P0101", "R01", 5); check_out("P0101", 5); present("R01", 5)   # → ["P0102"]
  python modules/m-v3-interact/src/presence.py check-in --player P0101 --region R01 --day 5
  python modules/m-v3-interact/src/presence.py check-out --player P0101 --day 5
  python modules/m-v3-interact/src/presence.py present --region R01 --day 5
"""
import json
import os
import sys

__all__ = ["check_in", "check_out", "present", "get", "away", "load", "PRESENCE", "VERSION"]

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, ".."))                 # modules/m-v3-interact
DATA = os.path.join(MOD, "data")
PRESENCE = os.path.join(DATA, "presence.json")
VERSION = "1.0"
STATUSES = ("present", "away")


# ---------------------------------------------------------------- 读写（原子）
def _empty():
    return {"version": VERSION, "players": {}}


def load(path=None):
    """读在场表；文件不存在 / 坏掉 → 空表（不编人，也不抛栈）。"""
    p = path or PRESENCE
    if not os.path.exists(p):
        return _empty()
    try:
        with open(p, encoding="utf-8-sig") as f:
            obj = json.load(f)
    except (OSError, ValueError):
        return _empty()
    if not isinstance(obj, dict) or not isinstance(obj.get("players"), dict):
        return _empty()
    obj.setdefault("version", VERSION)
    return obj


def _save(state, path=None):
    """原子写：先写 .tmp 再 os.replace。半份表比别人读到更难查，这里不留这个口子。"""
    p = path or PRESENCE
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(state, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)


# ---------------------------------------------------------------- 参数
def _day(day):
    try:
        d = int(day)
    except (TypeError, ValueError):
        raise ValueError("day 必须是整数（世界公开日）：%r" % (day,))
    if d < 0:
        raise ValueError("day 不能为负：%d" % d)
    return d


def _id(value, what):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("%s 必须是非空字符串：%r" % (what, value))
    return value.strip()


# ---------------------------------------------------------------- 三个入口
def check_in(player_id, region_id, day, path=None):
    """到场：登记玩家所在区与最后在线日，状态置 present。同日重复 = 幂等（内容一致）。"""
    pid = _id(player_id, "player_id")
    rid = _id(region_id, "region_id")
    d = _day(day)
    state = load(path)
    state["players"][pid] = {"player_id": pid, "region_id": rid, "last_day": d, "status": "present"}
    _save(state, path)
    return dict(state["players"][pid])


def check_out(player_id, day, path=None):
    """离场：状态转 away，区域保留（回来还对得上账）。没登记过 → None（先 check_in 再说）。"""
    pid = _id(player_id, "player_id")
    d = _day(day)
    state = load(path)
    rec = state["players"].get(pid)
    if rec is None:
        return None
    rec["status"] = "away"
    rec["last_day"] = max(int(rec.get("last_day") or 0), d)
    state["players"][pid] = rec
    _save(state, path)
    return dict(rec)


def present(region_id, day, path=None):
    """该区此刻在场的玩家 id（按 id 升序）。"在场"= 状态 present、就在这一区、且最后在线日不晚于 day。"""
    rid = _id(region_id, "region_id")
    d = _day(day)
    state = load(path)
    out = [pid for pid, rec in (state.get("players") or {}).items()
           if isinstance(rec, dict)
           and rec.get("status") == "present"
           and rec.get("region_id") == rid
           and int(rec.get("last_day") or 0) <= d]
    return sorted(out)


# ---------------------------------------------------------------- 旁路（给 delegate 用）
def get(player_id, path=None):
    """取一条在场记录；没登记过 → None。"""
    if not isinstance(player_id, str) or not player_id.strip():
        return None
    return (load(path).get("players") or {}).get(player_id.strip())


def away(player_id, day, path=None):
    """此刻是否算离场：登记过、状态 away、且离场不晚于 day。没登记过 → False（没人替他做）。"""
    rec = get(player_id, path)
    if not rec or rec.get("status") != "away":
        return False
    return int(rec.get("last_day") or 0) <= _day(day)


# ---------------------------------------------------------------- 命令行
def _main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    import argparse
    ap = argparse.ArgumentParser(description="在场登记（只写 presence.json）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("check-in")
    a.add_argument("--player", required=True)
    a.add_argument("--region", required=True)
    a.add_argument("--day", type=int, required=True)
    b = sub.add_parser("check-out")
    b.add_argument("--player", required=True)
    b.add_argument("--day", type=int, required=True)
    c = sub.add_parser("present")
    c.add_argument("--region", required=True)
    c.add_argument("--day", type=int, required=True)
    for p in (a, b, c):
        p.add_argument("--path", default=None, help="（测试用）presence.json 路径")
    ns = ap.parse_args(argv)

    if ns.cmd == "check-in":
        print(json.dumps(check_in(ns.player, ns.region, ns.day, ns.path), ensure_ascii=False))
        return 0
    if ns.cmd == "check-out":
        rec = check_out(ns.player, ns.day, ns.path)
        if rec is None:
            print("✗ %s 没有在场登记（先 check-in）" % ns.player, file=sys.stderr)
            return 1
        print(json.dumps(rec, ensure_ascii=False))
        return 0
    print("、".join(present(ns.region, ns.day, ns.path)) or "（没有人在场）")
    return 0


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
