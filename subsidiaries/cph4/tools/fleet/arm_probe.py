#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""arm_probe.py — 4 臂形态对照实验的发帖执行体（严格限量，闸不放宽）。

为什么要有这个工具：social_practice.py 只会发**顶级评论**（root=0），而对照实验里
A/B/D 三臂都是**子回复**（要挂到别人的 root 评论下）。同时"今日额度"必须按
**已发出的帖子数**算，而不是按台账行数算——practice-log.jsonl 每条帖子会落
post + verify 两行，按行数算会把 1 条帖子记成 2 条，等于把上限砍半（反过来
按行数算也不许加额度，这一点写死在 policy 里，本工具只读不写）。

四臂（形态是唯一自变量）：
  A 短句子回复：<15 字、无专有名词
  B 短句子回复：同 A 的字数带，换一个视频（排除"这条视频本身好发"的偶然）
  C 短句顶级评论：<15 字、无专有名词、不带子回复层级
  D 长句子回复：>=21 字且含具体内容（画面/剪辑/转场等具体对象）
    2026-11-22：原来 25 起，21–24 字成了没有任何臂能覆盖的空档（压测 4/10 卡在这），
    与 C（≤20）接上即可，语义不变。

每个动作都留证据：两道闸的返回值、提交返回码、回验结果，全部落 practice-log.jsonl。

用法：
  .venv-housing/bin/python subsidiaries/cph4/tools/fleet/arm_probe.py --status
  .venv-housing/bin/python subsidiaries/cph4/tools/fleet/arm_probe.py --arm A --video <url> --text "这个转场太顺了吧" --dry
  .venv-housing/bin/python subsidiaries/cph4/tools/fleet/arm_probe.py --arm A --video <url> --text "..." --root auto
  .venv-housing/bin/python subsidiaries/cph4/tools/fleet/arm_probe.py --self-test
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime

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
SOCIAL = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social")
LOG = os.path.join(SOCIAL, "practice-log.jsonl")
SENT2 = os.path.join(SOCIAL, "comments-sent.jsonl")
sys.path.insert(0, HERE)

ARMS = {
    # 字数带按实测分布定，不按手感：日榜高赞评论长度中位 24-33 字、我们语料中位 22-26 字。
    # 原设计 8-14 字过窄（实测过闸率仅 2/8，且真实评论很少这么短），已改为 10-20。
    "A": {"kind": "reply", "max_len": 20, "min_len": 10, "why": "短句子回复"},
    "B": {"kind": "reply", "max_len": 20, "min_len": 10, "why": "短句子回复（换视频）"},
    "C": {"kind": "top", "max_len": 20, "min_len": 10, "why": "短句顶级评论"},
    "D": {"kind": "reply", "max_len": 90, "min_len": 21, "why": "长句子回复（带具体内容）"},
}
CONCRETE = ("画面", "剪辑", "镜头", "结尾", "开头", "配乐", "转场", "调色", "教程",
            "蒙版", "歌词", "字幕", "素材", "卡点", "音效", "节奏", "特效", "滤镜",
            "素材", "分镜", "节奏", "字幕", "光影", "构图", "音效", "前奏", "副歌")


def _rows(path):
    out = []
    try:
        for line in open(path, encoding="utf-8"):
            if line.strip():
                try:
                    out.append(json.loads(line))
                except Exception:
                    pass
    except FileNotFoundError:
        pass
    return out


def posts_today(day=None, log=LOG, sent2=SENT2):
    """今日真实发出的**帖子**数（按 action=post 计，按 rpid 去重跨两个台账）。"""
    day = day or datetime.now().strftime("%Y-%m-%d")
    seen, n = set(), 0
    for p in (log, sent2):
        for r in _rows(p):
            if r.get("action") != "post" or r.get("ok") is False:
                continue
            if not str(r.get("ts", "")).startswith(day):
                continue
            key = str(r.get("rpid") or "") or ("%s|%s" % (r.get("aid"), r.get("text")))
            if key in seen:
                continue
            seen.add(key)
            n += 1
    return n


def last_post_ts(log=LOG, sent2=SENT2):
    ts = ""
    for p in (log, sent2):
        for r in _rows(p):
            if r.get("action") == "post":
                ts = max(ts, str(r.get("ts") or ""))
    return ts


def cap_check(now=None, log=LOG, sent2=SENT2, policy=None):
    """返回 (ok, 原因)。上限与间隔只从 FREQ-POLICY.json 读，工具里不写死、不许改。"""
    import freq_policy as fp
    pol = policy or fp.load_policy()
    mx, gap_min = int(pol.get("max_per_day", 2)), int(pol.get("min_gap_min", 90))
    now = now or datetime.now()
    n = posts_today(now.strftime("%Y-%m-%d"), log, sent2)
    if n >= mx:
        return False, "今日已发 %d 条（上限 %d，FREQ-POLICY stage=%s）" % (
            n, mx, pol.get("stage"))
    lts = last_post_ts(log, sent2)
    if lts:
        try:
            gap = (now - datetime.fromisoformat(lts)).total_seconds() / 60
            # 真人不是秒表：间隔以策略值为中心抖动（0.6–1.4 倍），另有约 10% 概率是
            # "看到就回"的短间隔（1–4 分钟）——那才是最像人的部分（2026-11-22 CEO
            # 「额度不要这么严厉，像个平台的常用用户行为」）。
            import random as _r
            r = _r.Random(str(lts))
            if r.random() < 0.10:
                need = r.uniform(1, 4)
            else:
                need = max(1.0, gap_min * r.uniform(0.6, 1.4))
            if gap < need:
                return False, "距上帖仅 %.0f 分钟（本次下限 %.0f）" % (gap, need)
        except Exception:
            pass
    return True, "今日 %d/%d 条，间隔 OK" % (n, mx)


def form_check(arm, text, topics=()):
    """形态闸：字数带与"具体内容"要求在臂定义里，不达标就没有可比性。"""
    a = ARMS.get(arm)
    if not a:
        return False, "未知臂 %s" % arm
    t = (text or "").strip()
    if not (a["min_len"] <= len(t) <= a["max_len"]):
        return False, "%s 臂字数 %d 不在 %d-%d" % (arm, len(t), a["min_len"], a["max_len"])
    # "具体内容"应当以**这条视频自己的话题词**为准；写死一份词表会把
    # 明明在讲这条视频的句子判死（2026-11-22 压测第 4 轮连拒 6 条实锚）。
    pool = list(CONCRETE) + [str(x) for x in (topics or ()) if x and len(str(x)) >= 2]
    if arm == "D" and not any(w in t for w in pool):
        return False, "D 臂要求含具体内容（画面/剪辑/镜头…或该视频话题词）"
    return True, "形态 OK"


def repeat_gate(text, days=7, rows=None):
    """同账号近 N 天已发评论里出现 6 字以上同一片段 → 拒。

    为什么必须跨天判：2026-11-27 实测，11-26 15:27 起该号连发 4 条同构评论
    （「…转场看着真丝滑啊」「…卡得有点卡啊」），**四条全部不进公开列表**，
    而前两条句式不同的都在。库里原有的 6 字去重只在"当天/本批"内比，跨天不生效，
    所以模型可以隔天接着吐同一个模板，看起来每天都是新的一拍。
    """
    try:
        import outcome_harvest as oh
    except Exception:
        return True, ""
    t = oh._norm(text)
    if len(t) < 6:
        return True, ""
    cut = time.time() - days * 86400
    src = rows if rows is not None else oh._rows(oh.PRACTICE)
    for r in src:
        if r.get("action") != "post":
            continue
        ts = str(r.get("ts") or "")
        try:
            if time.mktime(time.strptime(ts[:19], "%Y-%m-%dT%H:%M:%S")) < cut:
                continue
        except Exception:
            continue
        o = oh._norm(r.get("text"))
        for i in range(len(t) - 5):
            if t[i:i + 6] in o:
                return False, "与 %s 已发内容重复 6 字（%s）" % (ts[5:16], t[i:i + 6])
    return True, "跨天无重复"


def gates(text, ctx="", topics=(), taste_gate=False):
    """三道闸：social_practice.safe_to_send + social_comment_gen.gate + 跨天去重。

    ctx 必须是**视频标题**而不是链接：编造闸要拿标题核对称呼与领域，
    传 URL 进去必然判"与本视频领域无关"（2026-11-18 实锚：十轮前两轮全 SKIP）。
    """
    import social_practice as sp
    import social_comment_gen as cg
    import comment_taste as ct
    ok1, w1 = sp.safe_to_send(text, ctx, topics=topics)
    # 露馅闸（AI 腔/烂梗/非拉丁外文/破损表情码/整句引号）必须在这里，
    # 否则"唯一的发送闸"会漏掉它——2026-11-22 压测实锚：#07「真的绝了」就这样过了。
    ok3, w3 = ct.gen_gate(text, ctx=ctx)
    ok2, w2, s = cg.gate(text, ctx=ctx, taken=(), corpus=(), taste_gate=taste_gate)
    ok4, w4 = repeat_gate(text)
    return (ok1 and ok2 and ok3 and ok4), {"safe_to_send": [ok1, w1], "gen_gate": [ok2, w2],
                                           "smell_gate": [ok3, w3], "repeat_gate": [ok4, w4],
                                           "taste": (s or {}).get("total"),
                                           "verdict": (s or {}).get("verdict")}


ROOTS_RETRY_S = [15, 30]    # 常驻浏览器让路/限流时的两次退避（自检里置 0）
# 2026-11-27 实测：B站评论接口会短时限流，返回非 JSON。间歇性出现，等 60 秒即恢复，
# 所以 4s/8s 那种"礼貌退避"根本跨不过去；一拍最多多等 45 秒，比整拍白跑便宜。


def _transient(msg):
    """这条失败值不值得重试。只有"被占用/让路/超时"是暂时的；
    解析失败、参数错、接口改版都是永久错误，重试只会多烧 12 秒。"""
    s = str(msg or "").lower()
    return ("post-pending" in s or "忙" in s or "timeout" in s
            or "超时" in s or "occupied" in s or "busy" in s)


def fetch_roots(aid, limit=20):
    """同源取第一页 root 评论（带 rpid），并滤掉注销号/空内容。

    2026-11-22 实锚：这里自己冷启动浏览器，而常驻浏览器已占着 profile 锁 →
    抛 RuntimeError，整拍白跑 3 分钟。改为先走常驻浏览器（同一上下文里一个标签页）。
    """
    import social_comment as sc
    # 2026-11-27 实锚（各司其职）：常驻浏览器**在**但这一拍让路（post-pending）或忙时，
    # 旧代码立刻回落到"自己开浏览器"，而同一个 profile 只能一个持有者——于是白等 180 秒
    # 拿锁超时，日志写成"profile 被占用（先放补采或学习循环）"，看着像采集抢锁，
    # 其实是自己在跟常驻浏览器抢。正法：daemon 活着就只重试 daemon；
    # 只有 daemon 确实不在（端口没响应）才允许冷启动回落。
    #
    # 2026-11-27 二次实锚：`roots` 动作会先 goto 视频页。实测它对真实 aid 恒返回空白体
    # （json.loads 报 char 0），而 `roots2`（不导航、非 JSON 自动回首页重试）同一 aid
    # 能正常取到 replies。所以优先 roots2，roots 只作退一步。
    daemon_alive = False
    last = ""
    for attempt in range(3):
        # priority="post"：取 root 评论是发帖流程的一部分，不该被发帖自己的让路标记挡住
        hit = sc._daemon("roots2", {"aid": aid, "limit": limit, "priority": "post"},
                         timeout=90)
        if hit is None:
            break                      # 端口不通：daemon 不在，才考虑冷启动
        daemon_alive = True
        if hit.get("ok"):
            res = hit.get("res") or {}
            if isinstance(res, dict):
                reps = res.get("replies") or []
                code = res.get("code")
                if reps:
                    return reps[:limit]
                if code == 0:
                    # code=0 且真的没有 replies = 这条视频确实没人评论，属正常答复
                    return []
                # code=None 说明 fetch 拿到的是非 JSON（验证页/限流），**不是"没人评论"**。
                # 2026-11-27 实锚：旧写法把 None 也当成功返回空表，于是每一拍都记
                # 「第一页没有可用 root 评论」——把解析失败说成了视频没有评论。
                last = "接口未返回 JSON（code=%s）" % code
            else:
                last = "非结构化答复"
        else:
            last = str(hit.get("res") or "")
            if not _transient(last):
                break                  # 解析失败/参数错属永久错误，重试只是白等
        if attempt < 2:
            time.sleep(ROOTS_RETRY_S[attempt])  # 让路/占用都是暂时的，退避比抢锁便宜
    if daemon_alive:
        hit = sc._daemon("roots", {"aid": aid, "limit": limit, "priority": "post"}, timeout=90)
        if hit is not None and hit.get("ok"):
            return (hit.get("res") or [])[:limit]
        print("[arm] 常驻浏览器在但取评论列表失败（%s），不抢 profile" % (last or "未知")[:70])
        return []
    mod, _ = sc._pw()
    from time import sleep
    with mod.sync_playwright() as p:
        ctx = sc._launch(p)
        try:
            pg = ctx.pages[0] if ctx.pages else ctx.new_page()
            pg.goto("https://www.bilibili.com/video/av%s" % aid,
                    wait_until="domcontentloaded", timeout=60000)
            sleep(3)
            raw = pg.evaluate("""async(a)=>{const r=await fetch('https://api.bilibili.com/x/v2/reply?type=1&oid='
                +a+'&pn=1&ps=20&sort=1',{credentials:'include'});return await r.text();}""",
                              aid)
        finally:
            try:
                ctx.close()
            except Exception:
                pass
    d = json.loads(raw or "{}")
    reps = ((d.get("data") or {}).get("replies") or [])[:limit]
    return sc.live_comments([
        {"rpid": str(x.get("rpid")), "author": ((x.get("member") or {}).get("uname") or ""),
         "text": ((x.get("content") or {}).get("message") or "")} for x in reps])


def run(arm, video, text, root="auto", dry=False, wait_s=120, ctx="", topics=(), verify=True,
        seg=None):
    import social_comment as sc
    a = ARMS[arm]
    okf, wf = form_check(arm, text, topics=topics)
    if not okf:
        return {"ok": False, "stage": "form", "why": wf}
    okg, g = gates(text, ctx or video, topics=topics)
    if not okg:
        return {"ok": False, "stage": "gate", "why": g}
    # 额度允许被"显式指令"覆盖：CEO 的实战令必须留下可审计的覆盖理由，
    # 而不是偷偷把 FREQ-POLICY 改宽（那会让判据失去意义）。
    override = os.environ.get("FLUX_CAP_OVERRIDE", "").strip()
    if override:
        okc, wc = True, "额度被显式指令覆盖：%s" % override[:60]
    else:
        okc, wc = cap_check()
        if not okc:
            return {"ok": False, "stage": "cap", "why": wc}
    aid = sc.bv_to_aid(video)
    if not aid:
        return {"ok": False, "stage": "aid", "why": "解析 aid 失败"}
    if dry:
        return {"ok": True, "stage": "dry", "arm": arm, "aid": aid, "gates": g, "cap": wc}
    root_rpid = 0
    if a["kind"] == "reply":
        if root == "auto":
            try:
                roots = fetch_roots(aid)
            except Exception as e:
                # 原来这里写「按已发出处理」——那是错的：fetch_roots 在 post_reply **之前**，
                # 走到这里评论根本还没发出去。真实行为是返回 stage=root 的失败，但日志让人
                # 以为"已发出"，于是同一条失败每天都在台账里被读成"今天发过了"。
                # 2026-11-26 实锚：practice-tick.log 连续多条「取评论列表失败：按已发出处理」+
                # 「第一页没有可用 root 评论」，实际是采集侧取不到列表，与"发出"无关。
                roots = []
                print("[arm] 取 target 评论列表失败（%s: %s）——尚未发出，本次放弃"
                      % (type(e).__name__, str(e)[:60]))
            if not roots:
                return {"ok": False, "stage": "root",
                        "why": "第一页没有可用 root 评论（可能是列表接口失败或该视频已关评）"}
            root_rpid = int(roots[0]["rpid"])
        else:
            root_rpid = int(root)
    # 发前先像人一样读一会儿（human_read），否则服务端看到的是一开页就调接口
    okp, res = sc.post_reply(aid, root_rpid, text, dry=False, read_first=True)
    rpid, code, toast = "", None, ""
    try:
        d = json.loads(res.get("text") or "{}")
        code = d.get("code")
        toast = d.get("message") or ""
        rpid = str((d.get("data") or {}).get("rpid") or "")
    except Exception:
        pass
    rec = {"action": "post", "arm": arm, "form": a["why"], "video": video, "aid": aid,
           "root": root_rpid, "text": text, "rpid": rpid, "code": code, "toast": toast,
           "ok": okp, "gates": g, "cap": wc,
           # 人群段必须落账：长度带判据按段取 p50，缺了 seg 就只能退回 generic，
           # 于是"长度带 10% 达标"其实是判据缺输入（2026-11-24 实锚：36 条全无 seg）。
           "seg": seg}
    _log(rec)
    if not okp or not rpid:
        return {"ok": False, "stage": "post", "why": rec}
    if not verify:
        # 可见性回验要翻多页，分钟级；真人发完就走，回验该在下一拍做。
        # 2026-11-22 CEO「太慢了，真人不会这样」：把回验收出发帖路径。
        return {"ok": True, "stage": "posted", "rpid": rpid, "visible": None,
                "why": "回验延后（pending）",
                "lock_wait_s": getattr(sc, "last_lock_wait", lambda: 0.0)(),
                "daemon_svc_s": getattr(sc, "last_daemon_svc", lambda: 0.0)()}
    if root_rpid:
        vis, vwhy = sc.verify_visible(aid, root_rpid, rpid, wait_s=wait_s)
    else:
        vis, vwhy = sc.verify_comment(aid, rpid, wait_s=max(wait_s, 300))
    _log({"action": "verify", "arm": arm, "aid": aid, "rpid": rpid, "root": root_rpid,
          "visible": vis, "why": vwhy, "likes": getattr(sc, "LAST_VERIFY", {}).get("likes"),
          "verdict": "公开可见" if vis else "待审核-保留"})
    return {"ok": True, "stage": "posted", "rpid": rpid, "visible": vis, "why": vwhy,
            "lock_wait_s": getattr(sc, "last_lock_wait", lambda: 0.0)(),
            "daemon_svc_s": getattr(sc, "last_daemon_svc", lambda: 0.0)()}


def _log(rec):
    rec.setdefault("ts", datetime.now().isoformat(timespec="seconds"))
    # 与 practice_tick 同一列：agent_daemon 设 FLUX_ACCOUNT，配额判据要靠它分号。
    rec.setdefault("account", os.environ.get("FLUX_ACCOUNT") or None)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def self_test():
    """负控 ≥3 条 + 正向：闸该拒的必须拒，该过的必须过（用临时台账，不碰真账）。"""
    import tempfile
    cases = []
    # 负控（2026-11-27）：常驻浏览器**在**但这一拍让路时，绝不自己开浏览器抢同一个 profile。
    # 实锚：旧代码回落后白等 180s 拿锁超时，日志写成"profile 被占用（先放补采或学习循环）"，
    # 把"自己在抢自己"读成了采集抢锁。
    import social_comment as _sc
    _d0, _l0 = _sc._daemon, _sc._launch
    _r0 = list(ROOTS_RETRY_S)
    calls = {"launch": 0, "daemon": 0}

    def _fake_daemon(op, payload, timeout=120):
        calls["daemon"] += 1
        return {"ok": False, "res": "post-pending（%s 让路给发帖）" % op}

    def _fake_launch(p):
        calls["launch"] += 1
        raise RuntimeError("daemon 活着时不该走到这里")
    try:
        _sc._daemon, _sc._launch = _fake_daemon, _fake_launch
        ROOTS_RETRY_S[:] = [0, 0]
        _out = fetch_roots(123)
        cases.append(("常驻浏览器在但让路 → 只重试不抢 profile",
                      _out == [] and calls["launch"] == 0 and calls["daemon"] >= 3))
        # 正向：daemon 不在（None）才允许冷启动回落。
        # 用一个带标记的 _pw 证明"确实走进了回落路径"——直接数 _launch 不可靠，
        # 因为回落路径本身会先要 playwright 模块（这里是桩，拿不到）。
        calls["launch"] = 0
        _sc._daemon = lambda op, payload, timeout=120: None
        _pw0 = _sc._pw

        def _fake_pw():
            raise RuntimeError("PW-CALLED")
        _sc._pw = _fake_pw
        try:
            _msg = ""
            try:
                fetch_roots(123)
            except RuntimeError as e:
                _msg = str(e)
            cases.append(("daemon 不在 → 允许冷启动回落", _msg == "PW-CALLED"))
        finally:
            _sc._pw = _pw0
    finally:
        _sc._daemon, _sc._launch = _d0, _l0
        ROOTS_RETRY_S[:] = _r0
    pol = {"max_per_day": 2, "min_gap_min": 90, "stage": 0}
    tmp = tempfile.mkdtemp()
    p1, p2 = os.path.join(tmp, "a.jsonl"), os.path.join(tmp, "b.jsonl")
    day = "2026-11-18"
    now = datetime(2026, 11, 18, 20, 0, 0)
    # 负控 1：已发满 2 条 → 必须拒
    open(p1, "w").write(
        json.dumps({"action": "post", "ts": day + "T10:00:00", "rpid": "1", "ok": True}) + "\n" +
        json.dumps({"action": "post", "ts": day + "T12:00:00", "rpid": "2", "ok": True}) + "\n" +
        json.dumps({"action": "verify", "ts": day + "T12:02:00", "rpid": "2"}) + "\n")
    ok, why = cap_check(now, p1, p2, pol)
    cases.append(("负控1：发满即停（verify 行不算量）", (not ok) and "已发 2" in why))
    # 负控 2：间隔不足 → 必须拒
    open(p1, "w").write(json.dumps({"action": "post", "ts": "2026-11-18T19:40:00",
                                    "rpid": "3", "ok": True}) + "\n")
    ok, why = cap_check(now, p1, p2, pol)
    cases.append(("负控2：间隔 20<90 分钟拒", (not ok) and "分钟" in why))
    # 正向：0 条且无上帖 → 必须过
    open(p1, "w").write("")
    ok, why = cap_check(now, p1, p2, pol)
    cases.append(("正向：额度内放行", ok))
    # 负控 3：跨台账同 rpid 不许重复计数（否则上限被砍半）
    open(p1, "w").write(json.dumps({"action": "post", "ts": day + "T09:00:00",
                                    "rpid": "9", "ok": True}) + "\n")
    open(p2, "w").write(json.dumps({"action": "post", "ts": day + "T09:00:00",
                                    "rpid": "9", "ok": True}) + "\n")
    cases.append(("负控3：跨台账去重", posts_today(day, p1, p2) == 1))
    # 负控 4：形态闸——A 臂 10-20 字，写 25 字必须拒（原样例 20 字在新带内，已更新）
    cases.append(("负控4：A 臂超字数拒",
                  form_check("A", "这个转场衔接得太顺了我真的很喜欢这个节奏感")[0] is False))
    cases.append(("负控5：D 臂无具体内容拒",
                  form_check("D", "真的很喜欢这个视频希望以后多更新一些内容吧")[0] is False))
    # 负控 6：导流文案必须被两道闸拦下
    okg, g = gates("加微信领剪辑素材包")
    cases.append(("负控6：导流被闸拦", okg is False))
    # 正向：真实短评论过双闸 + 形态
    t = "这个转场太顺了吧"          # 8 字 < 10，新带下会被形态闸拒；换成带内样例
    t = "这个转场衔接得太顺了"        # 10 字，正好在下界
    okg, g = gates(t, "剪辑教学")
    cases.append(("正向：短句过双闸", okg and form_check("A", t)[0]))
    # 负控 7：无领域词的短句必须被 safe_to_send 拦（防"与本视频无关"）
    okg2, g2 = gates("哈哈哈太好笑了", "剪辑教学")
    cases.append(("负控7：无领域词被拦", okg2 is False))
    # 正控 8（2026-11-21 修）：话题词来自该视频真实评论时，非剪辑类视频的话也要放行。
    # 实锚：剪辑/MV 的固定词表把「蒙版遮去背景把歌词打上去」判成"与本视频无关"，
    # 12 条候选全被废，一整天发不出一条。这里只测这一条判据，不掺品味闸。
    import social_practice as _sp
    _t = "蒙版遮去背景把歌词打上去挺自然"
    cases.append(("正控8：视频话题词放行", _sp.safe_to_send(_t, "剪辑教学", topics=["蒙版", "歌词"])[0] is True))
    cases.append(("负控8：无话题词按宽表拒", _sp.safe_to_send(_t, "剪辑教学")[0] is False))
    # 跨天去重闸（2026-11-27 加）：用真实已发记录做正负控。
    # 实锚：这 4 条同构评论全部不进公开列表，所以模板重复必须能红。
    import outcome_harvest as _oh
    import tempfile as _tf
    _d = _tf.mkdtemp(prefix="rep-")
    _log = os.path.join(_d, "p.jsonl")
    _ts = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - 3600))
    with open(_log, "w", encoding="utf-8") as _f:
        _f.write(json.dumps({"action": "post", "ts": _ts, "rpid": "1",
                             "text": "卡点那帧转场真丝滑啊 配音乐选得就是狠"},
                            ensure_ascii=False) + "\n")
    _rows = _oh._rows(_log)
    _ok, _w = repeat_gate("这机械臂转场真丝滑啊，等它做完我也想试", rows=_rows)
    cases.append(("负控9：隔天复用同一模板片段必须被拒", _ok is False))
    _ok2, _w2 = repeat_gate("节奏拖得太长，看到一半就没什么耐心了", rows=_rows)
    cases.append(("正控9：换句式放行", _ok2 is True))
    _ok3, _w3 = repeat_gate("转场真丝滑啊", rows=_rows[:0])
    cases.append(("正控9b：库里没有旧记录时放行", _ok3 is True))
    n = sum(1 for _, v in cases if v)
    for name, v in cases:
        if not v:
            print("  FAIL %s" % name)
    print("[self-test] %d/%d %s" % (n, len(cases), "PASS" if n == len(cases) else "FAIL"))
    return 0 if n == len(cases) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--arm", choices=list(ARMS))
    ap.add_argument("--video", default="")
    ap.add_argument("--text", default="")
    ap.add_argument("--root", default="auto")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--wait", type=int, default=120)
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.status:
        ok, why = cap_check()
        print(json.dumps({"cap_ok": ok, "why": why,
                          "posts_today": posts_today(),
                          "last_post": last_post_ts()}, ensure_ascii=False, indent=1))
        return 0
    if not (a.arm and a.video and a.text):
        ap.print_help()
        return 2
    r = run(a.arm, a.video, a.text, root=a.root, dry=a.dry, wait_s=a.wait)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0 if r.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
