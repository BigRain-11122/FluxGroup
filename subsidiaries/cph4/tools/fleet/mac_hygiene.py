#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mac_hygiene.py — 本机"干净与纯粹"体检（主控 + 内容运营机）。

为什么（CEO 2026-12-01「保持我的苹果笔记本的干净和纯粹，做为主控和内容运营机器」）：
干净不能靠记性。2026-11-30 那天实际发生过三件事，都是"没人检查"造成的：
  · 删了软件但 Dock 留着死图标、brew 还记着 casks（`brew upgrade` 会把它装回来）
  · 删了小模型，代码里 79 处还写着旧名，出稿链整条断成"0 秒返回空"
  · 同一份权重两个 tag，被当成"两个引擎"做了一场 31 分钟的假对比
所以这里的每一条都是**可机检的判据**，不是形容词。

八项检查（FAIL=当天必须处理；WARN=下次盘点给结论；REVIEW=等 CEO 定去留）：
  1 应用白名单   /Applications 里出现名单外的软件 → FAIL；watch 名单里的 → REVIEW
  2 磁盘余量     free < 30GB → FAIL；< 60GB → WARN
  3 模型有座位   实装模型不在策略 duties/mlx_alias 里 → FAIL（无座位的模型就是白占内存）
  4 缓存总量     ~/Library/Caches + ~/.cache > 8GB → WARN（列前三名）
  5 Dock 死链    指向不存在路径的图标 → FAIL
  6 自启项失效   程序已不存在的 LaunchAgent/Daemon → FAIL
  7 内存压力     swap 已用 > 4GB → WARN（本机是 32G 主控，不该靠 swap 运行）
  8 仓库体积     .git > 12GB → WARN（历史在长，该做一次盘点）

用法：
  python3 subsidiaries/cph4/tools/fleet/mac_hygiene.py              # 体检
  python3 subsidiaries/cph4/tools/fleet/mac_hygiene.py --json       # 机读
  python3 subsidiaries/cph4/tools/fleet/mac_hygiene.py --self-test  # 只验判据（不读本机）
退出码：0 无 FAIL；1 有 FAIL。
"""
from __future__ import annotations

import argparse
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
def _fg_root():
    """仓库根：向上找 .git（2026-12-09 两条线重排后不再数点点）。"""
    import subprocess as _s
    try:
        o = _s.run(["git", "rev-parse", "--show-toplevel"],
                   cwd=os.path.dirname(os.path.abspath(__file__)),
                   capture_output=True, text=True)
        if o.returncode == 0 and o.stdout.strip():
            return o.stdout.strip().replace("/", os.sep)
    except Exception:
        pass
    return os.path.dirname(os.path.abspath(__file__))
ROOT = _fg_root()
CFG = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "MAC-HYGIENE-v1.json")
POLICY = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "LOCAL-MODEL-POLICY.json")
OUT = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "state", "mac-hygiene.json")
HOME = os.path.expanduser("~")
BASE = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")

FAIL, WARN, REVIEW, OK = "FAIL", "WARN", "REVIEW", "OK"


def item(level, name, msg, detail=None):
    return {"level": level, "check": name, "msg": msg, "detail": detail or []}


# ---------------------------------------------------------------- 判据（纯函数）

def check_apps(installed, allowed, watch):
    """白名单检查：名单外=FAIL，watch 内=REVIEW，名单内但没装=INFO。"""
    out = []
    inst = set(installed)
    extra = sorted(i for i in inst if i not in allowed and i not in watch)
    for a in extra:
        out.append(item(FAIL, "应用白名单", f"名单外的软件：{a}",
                        ["要么给用途进 allowed_apps，要么卸掉——这台是主控+内容运营机"]))
    for a in sorted(i for i in inst if i in watch):
        out.append(item(REVIEW, "应用白名单", f"待定去留：{a}（{watch[a]}）"))
    missing = sorted(a for a in allowed if a not in inst)
    if missing:
        out.append(item(WARN, "应用白名单", f"白名单里已不存在的软件 {len(missing)} 个",
                        missing[:6] + (["…"] if len(missing) > 6 else [])))
    return out


def check_disk(free_gb, min_gb, warn_gb):
    if free_gb < min_gb:
        return [item(FAIL, "磁盘余量", f"可用 {free_gb:.1f}GB 低于硬线 {min_gb}GB",
                     ["先清缓存与无引用权重层，不要等系统告急"])]
    if free_gb < warn_gb:
        return [item(WARN, "磁盘余量", f"可用 {free_gb:.1f}GB 低于舒适线 {warn_gb}GB")]
    return [item(OK, "磁盘余量", f"可用 {free_gb:.1f}GB")]


def check_models(installed, seats, aliases):
    """实装模型必须有座位：duties 里点名过、或 mlx 别名表里登记过。"""
    known = set(seats) | set(aliases)
    orphan = [m for m in installed if m not in known]
    out = []
    for m in orphan:
        out.append(item(FAIL, "模型有座位", f"实装但无座位：{m}",
                        ["无座位的模型=白占内存；要么进 duties 给个职责，要么 ollama rm"]))
    if not orphan:
        out.append(item(OK, "模型有座位", f"{len(installed)} 个实装模型都有归属"))
    return out


def check_caches(total_gb, top, warn_gb):
    if total_gb > warn_gb:
        return [item(WARN, "缓存总量", f"{total_gb:.1f}GB 超过 {warn_gb}GB", top[:3])]
    return [item(OK, "缓存总量", f"{total_gb:.1f}GB")]


def check_dock(dead):
    if dead:
        return [item(FAIL, "Dock 死链", f"{len(dead)} 个图标指向不存在的路径", dead[:5])]
    return [item(OK, "Dock 死链", "0 个")]


def check_agents(dead):
    if dead:
        return [item(FAIL, "自启项失效", f"{len(dead)} 个自启项的程序已不存在", dead[:5])]
    return [item(OK, "自启项失效", "0 个")]


def check_swap(swap_gb, warn_gb):
    if swap_gb > warn_gb:
        return [item(WARN, "内存压力", f"swap 已用 {swap_gb:.1f}GB 超过 {warn_gb}GB",
                     ["32G 主控不该靠换页跑；查是不是有模型或浏览器长驻"])]
    return [item(OK, "内存压力", f"swap 已用 {swap_gb:.1f}GB")]


def check_repo(git_gb, warn_gb):
    if git_gb > warn_gb:
        return [item(WARN, "仓库体积", f".git {git_gb:.1f}GB 超过 {warn_gb}GB",
                     ["只重打包(git gc)不删历史；历史是资产"])]
    return [item(OK, "仓库体积", f".git {git_gb:.1f}GB")]


# ---------------------------------------------------------------- 采集

def installed_apps():
    d = "/Applications"
    try:
        # 点开头的包是驱动/组件载荷（如 Karabiner 的 HID 驱动），不是用户装的软件
        return sorted(x[:-4] for x in os.listdir(d)
                      if x.endswith(".app") and not x.startswith(".")
                      and os.path.isdir(os.path.join(d, x)))
    except Exception:
        return []


def free_gb():
    st = shutil.disk_usage("/System/Volumes/Data")
    return st.free / 1e9


def installed_models():
    import urllib.request
    try:
        with urllib.request.urlopen(BASE + "/api/tags", timeout=5) as r:
            d = json.loads(r.read().decode() or "{}")
        return [m["name"] for m in d.get("models", [])
                if "embedding" not in m["name"] and "bge" not in m["name"].lower()]
    except Exception:
        return []


def seat_models():
    try:
        d = json.load(open(POLICY, encoding="utf-8-sig"))
    except Exception:
        return [], []
    duties = d.get("duties") or {}
    seats = [v.get("model") for v in duties.values() if isinstance(v, dict) and v.get("model")]
    aliases = list(d.get("mlx_alias_models") or [])
    return seats, aliases


def cache_gb():
    total, tops = 0, []
    for base in (os.path.join(HOME, "Library", "Caches"), os.path.join(HOME, ".cache")):
        if not os.path.isdir(base):
            continue
        for name in os.listdir(base):
            p = os.path.join(base, name)
            try:
                sz = subprocess.run(["du", "-sk", p], capture_output=True, text=True,
                                    timeout=20).stdout.split()[0]
                kb = int(sz)
            except Exception:
                continue
            total += kb
            tops.append((kb / 1048576, os.path.join(base, name).replace(HOME, "~")))
    tops.sort(reverse=True)
    return total / 1048576, [f"{g:.1f}GB {p}" for g, p in tops[:3]]


def dock_dead():
    p = os.path.join(HOME, "Library", "Preferences", "com.apple.dock.plist")
    dead = []
    try:
        d = plistlib.load(open(p, "rb"))
    except Exception:
        return dead
    for kind in ("persistent-apps", "persistent-others"):
        for it in d.get(kind, []):
            td = it.get("tile-data") or {}
            url = (td.get("file-data") or {}).get("_CFURLString") or ""
            if not url:
                continue
            path = urllib.parse.unquote(url.replace("file://", ""))
            if path and not (os.path.exists(path) or os.path.exists("/System" + path)):
                dead.append(td.get("file-label") or path)
    return dead


def agent_dead():
    dead = []
    for d in ("/Library/LaunchAgents", "/Library/LaunchDaemons",
              os.path.join(HOME, "Library", "LaunchAgents")):
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if not f.endswith(".plist"):
                continue
            p = os.path.join(d, f)
            try:
                cfg = plistlib.load(open(p, "rb"))
            except Exception:
                continue
            prog = cfg.get("Program") or ((cfg.get("ProgramArguments") or [""])[0])
            if prog and not os.path.exists(prog):
                dead.append(f"{f} -> {prog}")
    return dead


def swap_gb():
    try:
        out = subprocess.run(["sysctl", "-n", "vm.swapusage"], capture_output=True,
                             text=True, timeout=5).stdout
        m = re.search(r"used = ([0-9.]+)M", out)
        return float(m.group(1)) / 1024 if m else 0.0
    except Exception:
        return 0.0


def git_gb():
    p = os.path.join(ROOT, ".git")
    if not os.path.isdir(p):
        return 0.0
    try:
        kb = int(subprocess.run(["du", "-sk", p], capture_output=True, text=True,
                                timeout=60).stdout.split()[0])
        return kb / 1048576
    except Exception:
        return 0.0


# ---------------------------------------------------------------- 自检

def self_test():
    errs = []
    allowed = ["Ollama", "Visual Studio Code"]
    watch = {"AnyDesk": "远程"}

    def lv(items, check):
        return [i["level"] for i in items if i["check"] == check]

    # 应用白名单：名单外必红，watch 内只 REVIEW
    got = lv(check_apps(["Ollama", "Canva"], allowed, watch), "应用白名单")
    if FAIL not in got: errs.append("名单外软件未判红")
    got = lv(check_apps(["Ollama", "AnyDesk"], allowed, watch), "应用白名单")
    if FAIL in got or REVIEW not in got: errs.append("watch 内软件被判红或未标 REVIEW")
    got = lv(check_apps(["Ollama"], allowed, watch), "应用白名单")
    if FAIL in got: errs.append("名单内软件被误判")

    # 磁盘：两档门槛
    if lv(check_disk(10, 30, 60), "磁盘余量") != [FAIL]: errs.append("磁盘 10GB 未判红")
    if lv(check_disk(45, 30, 60), "磁盘余量") != [WARN]: errs.append("磁盘 45GB 未判黄")
    if lv(check_disk(100, 30, 60), "磁盘余量") != [OK]: errs.append("磁盘 100GB 被误判")

    # 模型座位：别名表登记的也算有座位
    got = lv(check_models(["a:1b", "b:2b"], ["a:1b"], ["b:2b"]), "模型有座位")
    if got != [OK]: errs.append("别名登记被误判为无座位")
    got = lv(check_models(["a:1b", "c:3b"], ["a:1b"], []), "模型有座位")
    if got != [FAIL]: errs.append("无座位模型未判红")

    # 缓存/内存/仓库阈值
    if lv(check_caches(9, ["x"], 8), "缓存总量") != [WARN]: errs.append("缓存 9GB 未判黄")
    if lv(check_caches(3, [], 8), "缓存总量") != [OK]: errs.append("缓存 3GB 被误判")
    if lv(check_swap(5, 4), "内存压力") != [WARN]: errs.append("swap 5GB 未判黄")
    if lv(check_swap(1, 4), "内存压力") != [OK]: errs.append("swap 1GB 被误判")
    if lv(check_repo(13, 12), "仓库体积") != [WARN]: errs.append("仓库 13GB 未判黄")

    # 死链/失效自启：有就必红
    if lv(check_dock(["飞书"]), "Dock 死链") != [FAIL]: errs.append("Dock 死链未判红")
    if lv(check_dock([]), "Dock 死链") != [OK]: errs.append("Dock 干净被误判")
    if lv(check_agents(["x -> /nope"]), "自启项失效") != [FAIL]: errs.append("失效自启未判红")

    for e in errs:
        print("  FAIL", e)
    print(f"  判据自检 {'通过' if not errs else '失败'}（{len(errs)} 处不符）")
    return not errs


# ---------------------------------------------------------------- 主流程

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true", help="输出机读结果")
    ap.add_argument("--self-test", action="store_true", help="只验判据")
    ap.add_argument("--strict", action="store_true", help="WARN 也算失败")
    a = ap.parse_args()
    if a.self_test:
        return 0 if self_test() else 1

    try:
        cfg = json.load(open(CFG, encoding="utf-8"))
    except Exception as e:
        print(f"读不到配置 {CFG}: {e}")
        return 1
    th = cfg.get("thresholds") or {}
    allowed = cfg.get("allowed_apps") or []
    watch = cfg.get("watch_apps") or {}

    apps = installed_apps()
    models = installed_models()
    seats, aliases = seat_models()
    cg, tops = cache_gb()

    items = []
    items += check_apps(apps, allowed, watch)
    items += check_disk(free_gb(), th.get("min_free_gb", 30), th.get("warn_free_gb", 60))
    items += check_models(models, seats, aliases)
    items += check_caches(cg, tops, th.get("cache_warn_gb", 8))
    items += check_dock(dock_dead())
    items += check_agents(agent_dead())
    items += check_swap(swap_gb(), th.get("swap_warn_gb", 4))
    items += check_repo(git_gb(), th.get("git_warn_gb", 12))

    fails = [i for i in items if i["level"] == FAIL]
    warns = [i for i in items if i["level"] == WARN]
    reviews = [i for i in items if i["level"] == REVIEW]

    if a.json:
        print(json.dumps({"ts": __import__("time").strftime("%Y-%m-%dT%H:%M:%S"),
                          "fails": len(fails), "warns": len(warns),
                          "reviews": len(reviews), "items": items},
                         ensure_ascii=False, indent=1))
    else:
        print(f"# 本机体检（主控 + 内容运营机）· 应用 {len(apps)} 个 · 模型 {len(models)} 个\n")
        for lv, tag in ((FAIL, "✗"), (WARN, "!"), (REVIEW, "?"), (OK, "·")):
            rows = [i for i in items if i["level"] == lv]
            for i in rows:
                print(f"  {tag} [{i['check']}] {i['msg']}")
                for d in (i["detail"] or [])[:4]:
                    print(f"      {d}")
        print(f"\n合计 FAIL {len(fails)} · WARN {len(warns)} · REVIEW {len(reviews)}")
        if fails:
            print("FAIL 当天处理；REVIEW 等 CEO 定去留。")
        else:
            print("干净：没有名单外软件、没有无座位模型、没有死链。")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump({"ts": __import__("time").strftime("%Y-%m-%dT%H:%M:%S"),
               "fails": len(fails), "warns": len(warns), "reviews": len(reviews),
               "items": items}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if fails:
        return 1
    if a.strict and warns:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
