#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""browser_daemon.py — 常驻浏览器：一个已登录上下文，采集/发评/弹幕共用。

为什么要它（CEO 2026-11-22「快点弄好」）：每次发评论都 `new` 一个 Chromium，
冷启动约 30 秒——一拍里一半时间是开机器的钱，不是干活的钱。真人不会为了
说一句话先打开一个浏览器再登录。常驻之后：同一个上下文里开一个标签页，
3–5 秒发完就走。

设计（刻意做小）：
  · 单线程 HTTP 服务（127.0.0.1:8791），Playwright sync API 线程亲和，不并发。
  · 每个账号一个 context（profile 隔离），空闲 60 分钟自动关掉。
    为什么不是 10 分钟：关掉之后下一次要冷启动 ~20 秒，而一个 Chromium 只占 ~500MB；
    白天统一内存余量 >8GB，留着比"每次都冷启"划算（2026-11-22 实测 19.7s → 3.6s）。
  · 只做三件事：browse / post / danmaku（其余仍走原路径）。
  · 任何异常都不退出进程：记日志、返回 {ok:false}，调用方回落冷启动。

用法
  python3 subsidiaries/cph4/tools/fleet/browser_daemon.py                 # 前台（launchd 用）
  python3 subsidiaries/cph4/tools/fleet/browser_daemon.py --once browse --url <u> [--account acct1]
  python3 subsidiaries/cph4/tools/fleet/browser_daemon.py --state
  python3 subsidiaries/cph4/tools/fleet/browser_daemon.py --self-test
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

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
sys.path.insert(0, HERE)

PORT = int(os.environ.get("FLUX_BROWSERD_PORT") or 8791)
IDLE_S = int(os.environ.get("FLUX_BROWSERD_IDLE_S") or 3600)

_PW = {"mod": None, "browser": None, "ctx": {}, "last": {}, "started": 0}


def _pw():
    if _PW["mod"] is None:
        import social_comment as sc
        mod, _stealth = sc._pw()
        _PW["mod"] = mod
        _PW["started"] = time.time()
    return _PW["mod"]


def ctx_for(account, profile=None):
    """取（或建）该账号的常驻上下文；空闲超时先关掉旧的。

    一个进程只持有一个 profile 的上下文；两个号就是两个 key（profile 不同）。
    """
    import social_comment as sc
    # 键必须是**规范化后的 profile 路径**：同一 profile 两个 key 会开两个上下文，
    # 第二个必然 ProcessSingleton 失败（2026-11-22 实锚）。
    key = profile or getattr(sc, "PROF", "") or account or "default"
    old = _PW["ctx"].get(key)
    if old is not None and (time.time() - _PW["last"].get(key, 0)) > IDLE_S:
        try:
            old.close()
        except Exception:
            pass
        _PW["ctx"].pop(key, None)
    cur = _PW["ctx"].get(key)
    if cur is None:
        mod = _pw()
        if _PW["browser"] is None:
            _PW["browser"] = mod.sync_playwright().start()
        p = _PW["browser"]
        try:
            cur = sc._launch(p, prof=key)
        except Exception as e:
            # profile 被别的进程（会话里的浏览器）占着：交给调用方回落，不在这里死等
            raise RuntimeError("profile busy: %s" % str(e)[:60])
        _PW["ctx"][key] = cur
    _PW["last"][key] = time.time()
    return cur


def sweep_idle(now=None):
    """把空闲超时的上下文关掉（必须在服务线程里调用：Playwright sync 对象有线程亲和）。

    2026-11-28 实锚：底座只在**同一个 key 下次被用到**时才关旧上下文，没人用的就一直开着，
    于是两个号的浏览器从昨晚一直挂到早上 → 养号线的容量闸看到"已有 2 个浏览器"，
    8:39 与 10:08 两个窗口全被自己的底座挡住（0 场实战）。
    """
    now = time.time() if now is None else now
    closed = []
    for key in list(_PW["ctx"].keys()):
        if now - float(_PW["last"].get(key, 0)) <= IDLE_S:
            continue
        try:
            _PW["ctx"][key].close()
        except Exception:
            pass
        _PW["ctx"].pop(key, None)
        closed.append(os.path.basename(key))
    return closed


OPS_LOG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), ".codely-cli", "state", "browserd-ops.jsonl")


def _log_op(kind, t0, note=""):
    """每次动作落一行耗时：单线程到底被谁占着，只能靠每个动作的真实秒数说话。"""
    try:
        with open(OPS_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "op": kind,
                                "secs": round(time.time() - t0, 2),
                                "note": str(note)[:60]}, ensure_ascii=False) + "\n")
    except Exception:
        pass



_SHADOW_TEXTS = """() => {
  const pick = (node) => {
    let t = '';
    const walk = (n) => {
      if (!n) return;
      if (n.nodeType === 3) { t += n.nodeValue; return; }
      const tag = (n.tagName||'').toLowerCase();
      if (tag === 'style' || tag === 'script' || tag === 'noscript') return;
      if (n.shadowRoot) walk(n.shadowRoot);
      const kids = n.childNodes || [];
      for (let i = 0; i < kids.length; i++) walk(kids[i]);
    };
    walk(node);
    return t.replace(/\\s+/g, ' ').trim();
  };
  const out = [];
  const scan = (root) => {
    for (const el of root.querySelectorAll('*')) {
      if ((el.tagName||'').toLowerCase() === 'bili-rich-text') {
        const t = pick(el);
        if (t.length > 1) out.push(t);
      }
      if (el.shadowRoot) scan(el.shadowRoot);
    }
  };
  scan(document);
  return out;
}"""

def op(payload):
    """执行一个动作。返回 {ok, res, svc_ms}；异常一律转成 ok:false，不拖垮服务。

    svc_ms = daemon 内真正干活的时间。客户端拿"自己的总往返"减去它，
    才是排队时间——否则"发帖 43 秒"永远分不清是动作慢还是排在别人后面
    （2026-11-23 实锚：post_s 已扣 lock_wait_s，却仍含 daemon 内排队）。
    """
    _t0 = time.time()
    out = _op(payload)
    try:
        out["svc_ms"] = int((time.time() - _t0) * 1000)
    except Exception:
        pass
    return out


def _yield_reason(kind, payload, marker=None, now=None):
    """让路判定（纯函数，便于自检）。

    发帖优先：practice_tick 在调用 post 前会立一个 POST-PENDING 标记。
    常驻浏览器是单线程，任何动作排进去都占着唯一线程；发帖排在后面就是 90 秒。
    2026-11-22 实测：只让 browse 让路不够——采评论（hot）/取楼中楼（roots）同样是重活，
    发帖仍被压在 77–98 秒。凡是"可推迟"的动作在标记期内一律让路，只有 post 自己不让。

    2026-11-27 补：发帖流程自己也要先取 root 评论（roots），那是**发帖的一部分**，
    不该被自己立的让路标记挡住——否则 practice 每一拍都卡在"第一页没有可用 root 评论"，
    而日志还会把它读成"profile 被采集占用"。调用方用 priority="post" 声明
    "我属于发帖流程"，其它采集类动作照旧让路。
    """
    if kind == "post" or (payload or {}).get("priority") == "post":
        return ""
    now = time.time() if now is None else now
    mk = marker or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))), ".codely-cli", "state", "POST-PENDING")
    try:
        if os.path.exists(mk):
            age = now - os.path.getmtime(mk)
            if age < 180:
                return "post-pending（%s 让路给发帖，%.0fs 前立的）" % (kind, age)
    except Exception:
        pass
    return ""


_WBI_TAB = [46, 47, 18, 2, 53, 8, 23, 32, 15, 50, 10, 31, 58, 3, 45, 35, 27, 43,
            5, 49, 33, 9, 42, 19, 29, 28, 14, 39, 12, 38, 41, 13, 37, 48, 7, 16,
            24, 55, 40, 61, 26, 17, 0, 1, 60, 51, 30, 4, 22, 25, 54, 21, 56, 59,
            6, 63, 57, 62, 11, 36, 20, 34, 44, 52]


def _wbi_sign(params, img_key, sub_key):
    """按 bilibili wbi 规则算 w_rid。

    为什么必须自己签：`x/v2/reply` 的 sort 参数实测被忽略（sort=0 与 sort=1 返回同一份
    热门序），而"我的评论还在不在"只有 wbi/main 的 mode=2（最新）能答；该接口不带
    w_rid 一律 -403（2026-11-27 实测）。
    """
    import hashlib
    from urllib.parse import quote, urlencode
    raw = img_key + sub_key
    mixin = "".join(raw[i] for i in _WBI_TAB if i < len(raw))[:32]
    q = {k: v for k, v in params.items() if v not in (None, "")}
    q["wts"] = str(int(time.time()))
    s = urlencode(sorted(q.items()), quote_via=quote, safe="")
    return s + "&w_rid=" + hashlib.md5((s + mixin).encode()).hexdigest()


def _op(payload):
    import social_comment as sc
    kind = payload.get("op")
    if kind not in ("post", "browse", "danmaku", "like", "coin", "fav", "follow",
                    "verify", "verify_sub", "verify_text", "roots", "roots2", "own",
                    "nav", "hot", "aid"):
        return {"ok": False, "res": "未知动作 %r" % kind}
    _why = _yield_reason(kind, payload)
    if _why:
        return {"ok": False, "res": _why}
    if kind == "like" and not payload.get("aid"):
        # 参数缺失要在开/取上下文之前就拒：拿不到浏览器也能给出确定的答复，
        # 否则 --self-test 会被"profile 被占用"打断，测不到动作本身。
        return {"ok": False, "res": "缺 aid"}
    if kind == "verify" and not (payload.get("aid") and payload.get("rpid")):
        return {"ok": False, "res": "缺 aid/rpid"}
    if kind == "verify_sub" and not (payload.get("aid") and payload.get("root")
                                     and payload.get("rpid")):
        return {"ok": False, "res": "缺 aid/root/rpid"}
    if kind == "verify_text" and not (payload.get("aid") and payload.get("text")):
        return {"ok": False, "res": "缺 aid/text"}
    ctx = ctx_for(payload.get("account"), payload.get("profile"))
    _PW["last"][payload.get("profile") or payload.get("account") or "default"] = time.time()
    if kind == "hot":
        # 取"按热度排序"的评论（sort=2）。匿名 urllib 打这个接口会 412
        # （2026-11-22 实测采到第 60 个视频就被限），而登录上下文里同源 fetch 与真人
        # 翻评论区是同一条路径，稳定且带真 cookie。
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()
        if "bilibili.com" not in (pg.url or ""):
            pg.goto("https://www.bilibili.com/", wait_until="domcontentloaded", timeout=30000)
        txt = pg.evaluate("""async(a)=>{
            const u='https://api.bilibili.com/x/v2/reply?type=1&oid='+a.aid
              +'&sort=2&ps=20&pn='+a.pn;
            const r=await fetch(u,{credentials:'include'});
            return await r.text();}""", {"aid": payload.get("aid"), "pn": payload.get("pn") or 1})
        return {"ok": True, "res": txt}
    # 2026-11-24：曾在 daemon 里加过 ownworks（开空间页抓作品），实测把单线程卡死——
    # 一个 goto 挂住就挡住发帖与浏览全线。读作品改成独立进程 own_videos.py，别再往这里加导航类动作。
    if kind == "aid":
        # bvid → aid：同源 fetch，不导航、不签名。匿名直连接口会被挡（2026-11-24 实锚），
        # 登录态里 fetch 才拿得到；本地 base58 解码试过但模板位序记不准，不拿错数冒险。
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()
        if "bilibili.com" not in (pg.url or ""):
            pg.goto("https://www.bilibili.com/", wait_until="domcontentloaded", timeout=30000)
        bv = payload.get("bvid") or ""
        raw = pg.evaluate("""async(b)=>{const r=await fetch(
            'https://api.bilibili.com/x/web-interface/view?bvid='+b,
            {credentials:'include'});return await r.text();}""", bv)
        try:
            d = json.loads(raw or "{}")
            aid = ((d.get("data") or {}).get("aid")) or 0
        except Exception:
            aid = 0
        return {"ok": bool(aid), "res": {"aid": aid, "raw_code": (json.loads(raw or '{}') or {}).get("code") if raw else None}}
    if kind == "nav":
        # 登录态核验也走常驻上下文：2026-11-22 实锚——daemon 把 profile 打开后，
        # 会话自己再 launch 一次就 ProcessSingleton，整天只剩 profile_busy。
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()
        # 必须有 bilibili 源页：在 about:blank 里 fetch api.bilibili.com 会
        # "Failed to fetch"（2026-11-22 实测 11 秒后抛 TypeError）。
        if "bilibili.com" not in (pg.url or ""):
            pg.goto("https://www.bilibili.com/", wait_until="domcontentloaded", timeout=30000)
        res = pg.evaluate("""async()=>{const r=await fetch(
            'https://api.bilibili.com/x/web-interface/nav',{credentials:'include'});
            const j=await r.json();const d=j.data||{};
            return {isLogin:!!d.isLogin, mid:d.mid, uname:d.uname};}""")
        return {"ok": True, "res": res}
    if kind == "post":
        ok, res = sc._post_in(ctx, payload.get("aid"), payload.get("root"),
                              payload.get("message") or "",
                              dry=bool(payload.get("dry")),
                              read_first=bool(payload.get("read_first")))
        return {"ok": bool(ok), "res": res if isinstance(res, (str, dict)) else str(res)[:400]}
    if kind == "browse":
        ok, res = sc._browse_in(ctx, payload.get("url"),
                                seconds=payload.get("seconds"),
                                harvest=bool(payload.get("harvest", True)))
        return {"ok": bool(ok), "res": res}
    if kind == "own":
        # 核验"我发的评论还在不在"专用：走 wbi/main 的 mode=2（真按时间）。
        # 老接口 /x/v2/reply 的 sort 参数实测被忽略（sort=0 与 sort=1 返回同一份热门序，
        # 2026-11-27 实锚：同一 aid 两种 sort 的 ctime/like 完全一致），所以拿它核 0 赞新评论
        # 必然查不到，会把"有人在看"误判成"被删"。mode=2 才是评论区"最新"那一栏的数据源。
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()
        if "bilibili.com" not in (pg.url or ""):
            pg.goto("https://www.bilibili.com/", wait_until="domcontentloaded", timeout=20000)
        aid = payload.get("aid")
        mode = int(payload.get("mode") or 2)
        offset = payload.get("offset") or ""
        try:
            wb = pg.evaluate("""async()=>{const r=await fetch(
                'https://api.bilibili.com/x/web-interface/nav',{credentials:'include'});
                const j=await r.json();const w=((j||{}).data||{}).wbi_img||{};
                return {img:w.img_url||'',sub:w.sub_url||''};}""")
            img_key = str(wb.get("img", "")).rsplit("/", 1)[-1].split(".")[0]
            sub_key = str(wb.get("sub", "")).rsplit("/", 1)[-1].split(".")[0]
            if not (img_key and sub_key):
                return {"ok": False, "res": "取不到 wbi 密钥（未登录或无 nav）"}
            qs = _wbi_sign({"oid": aid, "type": 1, "mode": mode, "plat": 1,
                            "web_location": 1315875,
                            "pagination_str": json.dumps({"offset": offset},
                                                         separators=(",", ":"))},
                           img_key, sub_key)
            raw = pg.evaluate("""async(q)=>{const r=await fetch(
                'https://api.bilibili.com/x/v2/reply/wbi/main?'+q,{credentials:'include'});
                return {status:r.status, text:await r.text()};}""", qs)
        except Exception as e:
            return {"ok": False, "res": "%s: %s" % (type(e).__name__, str(e)[:100])}
        try:
            d = json.loads((raw or {}).get("text") or "{}")
        except Exception:
            d = {}
        data = d.get("data") or {}
        reps = [x for x in (data.get("replies") or []) if isinstance(x, dict)]
        out = [{"rpid": str(x.get("rpid")),
                "author": ((x.get("member") or {}).get("uname") or ""),
                "text": ((x.get("content") or {}).get("message") or ""),
                "like": int(x.get("like") or 0),
                "rcount": int(x.get("rcount") or 0),
                "ctime": int(x.get("ctime") or 0)} for x in reps]
        cur = data.get("cursor") or {}
        return {"ok": True, "res": {"code": d.get("code"), "http": (raw or {}).get("status"),
                                    "replies": out,
                                    "count": int(cur.get("all_count") or 0),
                                    "is_end": bool(cur.get("is_end")),
                                    "next": ((cur.get("pagination_reply") or {}).get("next_offset") or ""),
                                    "mode": mode}}
    if kind == "roots2":
        # 纯接口取 root 评论：**不导航**。原 roots 会 goto 视频页，导航一慢就把单线程堵死，
        # 实测把整条回复线拖成 5 分钟无输出（2026-11-24）。这里只要页面在 bilibili 域内即可。
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()
        if "bilibili.com" not in (pg.url or ""):
            pg.goto("https://www.bilibili.com/", wait_until="domcontentloaded", timeout=20000)
        aid = payload.get("aid")
        limit = int(payload.get("limit") or 20)
        # sort/pn 可指定：默认 sort=1（热门）用于找 root 评论回复；核验自己刚发的评论
        # （0 赞）必须用 sort=0（按时间）+ 翻页，否则"热门第一页查不到"会被误判成不可见。
        sort = int(payload.get("sort") or 1)
        pn = int(payload.get("pn") or 1)
        # ps 硬顶 20：这个接口 ps>20 直接 -400（2026-11-27 实锚），
        # 采集器传 limit=50 时曾整批判成 unknown。
        ps = max(1, min(20, limit))
        def _fetch_once():
            return pg.evaluate("""async(d)=>{const r=await fetch('https://api.bilibili.com/x/v2/reply'
                +'?type=1&oid='+d.aid+'&pn='+d.pn+'&ps='+d.ps+'&sort='+d.sort,{credentials:'include'});
                return await r.text();}""", {"aid": aid, "ps": ps, "sort": sort, "pn": pn})

        raw = _fetch_once()
        try:
            d = json.loads(raw or "{}")
        except Exception:
            d = {}
        if not d or d.get("code") is None:
            # 页面被别的流程带走了（发帖/浏览会换页），同源 fetch 会拿到非 JSON。
            # 回首页重试一次就够——不做无限重试，也不让这步挡住单线程太久。
            try:
                pg.goto("https://www.bilibili.com/", wait_until="domcontentloaded", timeout=20000)
                raw = _fetch_once()
                d = json.loads(raw or "{}")
            except Exception:
                d = {}
        reps = ((d.get("data") or {}).get("replies") or [])[:ps]
        page = (d.get("data") or {}).get("page") or {}
        out = [{"rpid": str(x.get("rpid")),
                "author": ((x.get("member") or {}).get("uname") or ""),
                "text": ((x.get("content") or {}).get("message") or ""),
                "rcount": int(x.get("rcount") or 0),
                "ctime": int(x.get("ctime") or 0),
                "like": int(x.get("like") or 0)} for x in reps]
        # count = 该视频 root 评论总数。没有它，调用方无法区分
        # "扫遍了确实没有" 与 "只扫了前 20 条所以没看到"。
        return {"ok": True, "res": {"code": d.get("code"), "replies": out,
                                    "count": int(page.get("count") or 0),
                                    "pn": pn, "sort": sort}}
    if kind == "roots":
        res = sc._roots_in(ctx, payload.get("aid"), limit=int(payload.get("limit") or 20))
        return {"ok": True, "res": res}
    if kind == "like":
        # 点赞也要走这里：user_agent.like() 原本自己 _launch() 一个浏览器，
        # 而这个常驻进程 24 小时握着 profile 锁 → 养号守护每次都「让路」，
        # 点赞与弹幕长期为 0（2026-11-26 实锚：两号 赞0 弹幕0，日志全是
        # 「profile 在采集手里」）。动作很轻，在已登录上下文里同源 fetch 即可。
        aid = payload.get("aid")
        if not aid:
            return {"ok": False, "res": "缺 aid"}
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()
        try:
            if "bilibili.com" not in (pg.url or ""):
                pg.goto("https://www.bilibili.com/video/av%s" % aid,
                        wait_until="domcontentloaded", timeout=15000)
        except Exception:
            pass
        cookies = {c["name"]: c["value"] for c in ctx.cookies()}
        csrf = cookies.get("bili_jct", "")
        if not csrf:
            return {"ok": False, "res": "缺 csrf（bili_jct），登录态失效"}
        if payload.get("dry"):
            return {"ok": True, "res": {"dry": True, "aid": aid}}
        body = "aid=%s&like=1&csrf=%s" % (aid, csrf)
        try:
            hit = pg.evaluate("""async (body)=>{
                const r=await fetch('https://api.bilibili.com/x/web-interface/archive/like',
                  {method:'POST',credentials:'include',
                   headers:{'Content-Type':'application/x-www-form-urlencoded'},
                   body:body});
                return {status:r.status, text:await r.text()};}""", body)
            doc = json.loads((hit or {}).get("text") or "{}")
        except Exception as e:
            return {"ok": False, "res": "%s: %s" % (type(e).__name__, str(e)[:120])}
        ok = (hit or {}).get("status") == 200 and doc.get("code") == 0
        return {"ok": bool(ok), "res": {"code": doc.get("code"),
                                        "message": doc.get("message")}}
    if kind in ("coin", "fav", "follow"):
        # 2026-11-27 实锚：这三个动作原本走 user_agent._with_video → 自己 _launch()，
        # 而常驻进程握着 profile 锁 → 每次白等 180 秒再抛错，把整场会话拖死。
        # 动作很轻，在已登录上下文里同源 fetch 即可（与 like 同一条路子）。
        aid = payload.get("aid")
        if not aid:
            return {"ok": False, "res": "缺 aid"}
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()
        try:
            if "bilibili.com" not in (pg.url or ""):
                pg.goto("https://www.bilibili.com/video/av%s" % aid,
                        wait_until="domcontentloaded", timeout=15000)
        except Exception:
            pass
        cookies = {c["name"]: c["value"] for c in ctx.cookies()}
        csrf = cookies.get("bili_jct", "")
        if not csrf:
            return {"ok": False, "res": "缺 csrf（bili_jct），登录态失效"}
        if payload.get("dry"):
            return {"ok": True, "res": {"dry": True, "aid": aid}}

        def _g(path):
            try:
                t = pg.evaluate("""async (p)=>{const r=await fetch('https://api.bilibili.com'+p,
                    {credentials:'include'});return await r.text();}""", path)
                return json.loads(t or "{}")
            except Exception:
                return {}

        def _p(path, body):
            try:
                hit = pg.evaluate("""async (a)=>{const r=await fetch('https://api.bilibili.com'+a.p,
                    {method:'POST',credentials:'include',
                     headers:{'Content-Type':'application/x-www-form-urlencoded'},
                     body:a.b});return {status:r.status,text:await r.text()};}""",
                    {"p": path, "b": body})
                return ((hit or {}).get("status") == 200,
                        json.loads((hit or {}).get("text") or "{}"))
            except Exception as e:
                return False, {"error": "%s: %s" % (type(e).__name__, str(e)[:100])}

        if kind == "coin":
            ok, doc = _p("/x/web-interface/coin/add",
                         "aid=%s&multiply=1&select_like=0&csrf=%s" % (aid, csrf))
        elif kind == "follow":
            v = _g("/x/web-interface/view?aid=%s" % aid)
            up = (((v.get("data") or {}).get("owner") or {}).get("mid"))
            if not up:
                return {"ok": False, "res": "取不到 UP 主 mid"}
            ok, doc = _p("/x/relation/modify",
                         "fid=%s&act=1&re_src=11&csrf=%s" % (up, csrf))
        else:
            nav = _g("/x/web-interface/nav")
            mid = ((nav.get("data") or {}).get("mid"))
            if not mid:
                return {"ok": False, "res": "取不到自身 mid"}
            fl = _g("/x/v3/fav/folder/created/list-all?up_mid=%s" % mid)
            lst = ((fl.get("data") or {}).get("list") or [])
            if not lst:
                return {"ok": False, "res": "没有可用收藏夹"}
            ok, doc = _p("/x/v3/fav/resource/deal",
                         "rid=%s&type=2&add_media_ids=%s&del_media_ids=&csrf=%s"
                         % (aid, lst[0].get("id"), csrf))
        ok = bool(ok) and doc.get("code") == 0
        return {"ok": ok, "res": {"code": doc.get("code"), "message": doc.get("message")}}
    if kind == "verify":
        # 回验也必须在常驻上下文里做：verify_comment_browser 自己 _launch() 一个浏览器，
        # 而锁在这里 → 每次都"被占用"，于是 reply/practice 台账里 visible 全是 null，
        # 「闭环断在最后一米」（2026-11-26 实锚：唯一一条 verify 记录 why=回验未取到数）。
        aid = payload.get("aid")
        rpid = str(payload.get("rpid") or "")
        if not aid or not rpid:
            return {"ok": False, "res": "缺 aid/rpid"}
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()
        if "bilibili.com" not in (pg.url or ""):
            pg.goto("https://www.bilibili.com/", wait_until="domcontentloaded", timeout=30000)
        pages = int(payload.get("pages") or 3)
        got_any, hit = False, None
        for sort in (0, 2):
            for pn in range(1, max(1, pages) + 1):
                u = ("https://api.bilibili.com/x/v2/reply?type=1&oid=%s"
                     "&pn=%d&ps=20&sort=%d" % (aid, pn, sort))
                try:
                    txt = pg.evaluate(
                        "async(u)=>{const r=await fetch(u,{credentials:'include'});"
                        "return await r.text();}", u)
                    d = json.loads(txt or "{}")
                except Exception:
                    continue
                if d.get("code") not in (0, None):
                    continue
                reps = ((d.get("data") or {}).get("replies") or [])
                if reps:
                    got_any = True
                for x in reps:
                    if str(x.get("rpid")) == rpid:
                        hit = {"likes": int(x.get("like") or 0),
                               "liked": bool(x.get("liked")),
                               "ctime": x.get("ctime")}
                        break
                if hit:
                    break
            if hit:
                break
        if hit is not None:
            return {"ok": True, "res": dict(hit, visible=True)}
        if not got_any:
            # 取不到数与"确实不可见"必须分开，否则一次接口变动就冤枉整个账号
            return {"ok": True, "res": {"visible": None,
                                        "why": "接口未返回任何楼（取不到数，不判不可见）"}}
        return {"ok": True, "res": {"visible": False,
                                    "why": "前 %d 页未见该 rpid（审核中或已删）" % pages}}
    if kind == "verify_sub":
        # 子回复回验：我们的评论几乎都是挂在 root 评论下的回复，
        # 顶级列表 /x/v2/reply 里**永远不会**出现它们——用错接口会把正常评论
        # 判成"不可见"（2026-11-29 实锚：6 条子回复全被判不可见，改用本接口后 3 条可见）。
        aid = payload.get("aid")
        root = str(payload.get("root") or "")
        rpid = str(payload.get("rpid") or "")
        if not (aid and root and rpid):
            return {"ok": False, "res": "缺 aid/root/rpid"}
        # 6 页＝120 条子回复。2026-11-29 实锚：默认 2 页会把今天 12:22 那条判成"不见"，
        # 加深到 6 页后它是可见的——分页不足会制造假红，假红会让人去"修"正常的东西。
        pages = int(payload.get("pages") or 6)
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()
        # 必须从视频页发起：从首页 fetch 评论接口会 412（无正确 Referer）
        if ("bilibili.com/video" not in (pg.url or "")) or ("av%s" % aid) not in (pg.url or ""):
            pg.goto("https://www.bilibili.com/video/av%s" % aid,
                    wait_until="domcontentloaded", timeout=30000)
        got_any, hit = False, None
        for pn in range(1, max(1, pages) + 1):
            u = ("https://api.bilibili.com/x/v2/reply/reply?oid=%s&root=%s&type=1"
                 "&pn=%d&ps=20" % (aid, root, pn))
            try:
                txt = pg.evaluate(
                    "async(u)=>{const r=await fetch(u,{credentials:'include'});"
                    "return await r.text();}", u)
                d = json.loads(txt or "{}")
            except Exception:
                continue
            if d.get("code") not in (0, None):
                continue
            reps = ((d.get("data") or {}).get("replies") or [])
            if reps:
                got_any = True
            for x in reps:
                if str(x.get("rpid")) == rpid:
                    hit = {"likes": int(x.get("like") or 0),
                           "liked": bool(x.get("liked")),
                           "ctime": x.get("ctime")}
                    break
            if hit:
                break
        if hit is not None:
            return {"ok": True, "res": dict(hit, visible=True)}
        if not got_any:
            return {"ok": True, "res": {"visible": None,
                                        "why": "子回复接口未返回楼（取不到数，不判不可见）"}}
        return {"ok": True, "res": {"visible": False,
                                    "why": "root %s 前 %d 页未见该 rpid" % (root, pages)}}
    if kind == "verify_text":
        # 回验的正路：B站 /x/v2/reply 已对这台机器返 412（返回的是风控 HTML 页，
        # 登录态本身有效：nav 报 isLogin=true、mid=388497033）。而"读渲染后的评论区"
        # 一直可用——学习通道就是靠它每小时采到 30+ 条。所以回验也读 DOM：
        # 视频页滚动加载后，把 bili-rich-text 的正文抽出来，问"我们发的那句在不在"。
        aid = payload.get("aid")
        text = str(payload.get("text") or "").strip()
        if not aid or not text:
            return {"ok": False, "res": "缺 aid/text"}
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()
        try:
            pg.goto("https://www.bilibili.com/video/av%s" % aid,
                    wait_until="domcontentloaded", timeout=20000)
        except Exception:
            pass
        time.sleep(3)
        for _ in range(int(payload.get("scrolls") or 4)):
            try:
                pg.mouse.wheel(0, 1400)
            except Exception:
                pass
            time.sleep(0.8)
        try:
            texts = pg.evaluate(_SHADOW_TEXTS)
        except Exception as e:
            return {"ok": True, "res": {"visible": None,
                                        "why": "页面取文失败：%s" % str(e)[:80]}}
        norm = lambda t: " ".join(str(t or "").split())
        want = norm(text)
        got = [norm(t) for t in (texts or [])]
        if not got:
            return {"ok": True, "res": {"visible": None, "why": "评论区没渲染出任何楼（取不到数）"}}
        hit = any(want and want in g for g in got)
        return {"ok": True, "res": {"visible": bool(hit), "seen": len(got),
                                    "why": "命中" if hit else "前 %d 楼未见该句（送审或已删）" % len(got)}}
    if kind == "danmaku":
        # 复用同一个 page 发弹幕：直接调接口（已登录上下文里同源 fetch）
        ok, res = sc._danmaku_in(ctx, payload.get("aid"), payload.get("text") or "",
                                 progress_ms=payload.get("progress_ms"),
                                 dry=bool(payload.get("dry")))
        return {"ok": bool(ok), "res": res if isinstance(res, (str, dict)) else str(res)[:400]}
    return {"ok": False, "res": "未知动作 %r" % kind}


def state():
    return {"ok": True,
            "accounts": {k: {"idle_s": round(time.time() - v, 1)}
                         for k, v in _PW["last"].items()},
            "uptime_s": round(time.time() - _PW["started"], 1) if _PW["started"] else 0,
            "port": PORT}


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _send(self, code, doc):
        body = json.dumps(doc, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith("/state"):
            self._send(200, state())
        else:
            self._send(404, {"ok": False})

    def do_POST(self):
        try:
            sweep_idle()
        except Exception:
            pass
        if not self.path.startswith("/op"):
            self._send(404, {"ok": False})
            return
        try:
            n = int(self.headers.get("Content-Length") or 0)
            payload = json.loads(self.rfile.read(n).decode() or "{}")
            t0 = time.time()
            res = op(payload)
            res["secs"] = round(time.time() - t0, 1)
            _log_op(payload.get("op"), t0, res.get("res"))
            self._send(200, res)
        except Exception as e:
            self._send(200, {"ok": False, "res": "%s: %s" % (type(e).__name__, str(e)[:120])})

    def log_message(self, *a):
        pass


def self_test():
    """负控：未知动作必须 ok:false；没有 daemon 时客户端必须回落（返回 None）。"""
    cases = {}
    cases["未知动作拒绝"] = (op({"op": "nope"})["ok"] is False)
    # like 进了白名单就不能再被当未知动作；缺 aid 必须在开浏览器之前就拒
    cases["like 已受支持（不被当未知动作）"] = ("未知动作" not in str(op({"op": "like"})["res"]))
    cases["like 缺 aid 直接拒"] = (op({"op": "like"})["ok"] is False)
    cases["verify 已受支持（不被当未知动作）"] = ("未知动作" not in str(op({"op": "verify"})["res"]))
    cases["verify 缺 rpid 直接拒"] = (op({"op": "verify", "aid": 1})["ok"] is False)
    # 子回复回验：不能用顶级列表代替（我们的评论几乎都挂在 root 下，查错接口会把
    # 正常评论判成不可见）。缺 root 必须在开浏览器之前就拒。
    cases["verify_sub 已受支持（不被当未知动作）"] = (
        "未知动作" not in str(op({"op": "verify_sub"})["res"]))
    cases["verify_sub 缺 root 直接拒"] = (
        op({"op": "verify_sub", "aid": 1, "rpid": 2})["ok"] is False)
    # 2026-11-27：让路标记期内，发帖流程自己的 roots 必须放行、采集类必须让路。
    # 实锚：不加这条，practice 每一拍都卡在"第一页没有可用 root 评论"（自己挡自己）。
    # 只测纯函数，不真开浏览器（自检跑在系统 python 上，那里没有 playwright）。
    _mk = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))), ".codely-cli", "state", "POST-PENDING")
    _had = os.path.exists(_mk)
    try:
        open(_mk, "w").close()
        cases["让路期内发帖流程的 roots 放行"] = (
            _yield_reason("roots", {"priority": "post"}, marker=_mk) == "")
        cases["让路期内采集动作让路"] = (
            "post-pending" in _yield_reason("hot", {}, marker=_mk))
        cases["post 自己永远不让路"] = (_yield_reason("post", {}, marker=_mk) == "")
    finally:
        if not _had:
            try:
                os.unlink(_mk)
            except Exception:
                pass
    os.environ["FLUX_BROWSERD"] = "http://127.0.0.1:1"
    import social_comment as sc
    sc.BROWSERD = "http://127.0.0.1:1"
    cases["不在时客户端回落"] = (sc._daemon("post", {"aid": 1}, timeout=2) is None)
    cases["不在时 like 也回落"] = (sc._daemon("like", {"aid": 1}, timeout=2) is None)
    os.environ.pop("FLUX_BROWSERD", None)
    ok = all(cases.values())
    print(json.dumps({"self_test": "PASS" if ok else "FAIL", "cases": cases},
                     ensure_ascii=False, indent=1))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--once", default="", help="一次性执行：post/browse/danmaku")
    ap.add_argument("--account", default="")
    ap.add_argument("--url", default="")
    ap.add_argument("--aid", type=int, default=0)
    ap.add_argument("--root", type=int, default=0)
    ap.add_argument("--text", default="")
    ap.add_argument("--seconds", type=float, default=0)
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.state:
        print(json.dumps(state(), ensure_ascii=False, indent=1))
        return 0
    if a.once:
        p = {"op": a.once, "account": a.account}
        if a.url:
            p["url"] = a.url
        if a.aid:
            p["aid"] = a.aid
        if a.root:
            p["root"] = a.root
        if a.text:
            p["text"] = a.text
            p["message"] = a.text
        if a.seconds:
            p["seconds"] = a.seconds
        print(json.dumps(op(p), ensure_ascii=False)[:400])
        return 0
    srv = HTTPServer(("127.0.0.1", PORT), H)
    print("[browserd] listening 127.0.0.1:%d（空闲 %ds 关上下文）" % (PORT, IDLE_S), flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
