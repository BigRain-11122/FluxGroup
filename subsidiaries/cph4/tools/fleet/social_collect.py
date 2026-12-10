#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""social_collect.py - 只读采集：把页面上的真实评论抓成结构化样本（喂给画像器/语料池）。

CEO 2026-11-17「你主要是看数据，训练每个平台的用户的评论特点，风格等等」。
所以本工具**只读**：打开页面、滚动加载、把评论文本/作者/点赞抽出来，不改不点不发。

设计原则（对着本仓踩过的坑写的）：
  1 抓不到就明说抓不到：抽到的条数 < --min 就判失败并打印看到的结构，不写空文件冒充成功
  2 只认页面真出现过的文本：不补、不猜、不合成（编造观众声音比抓不到更糟）
  3 落地文件名 = <platform>.<behavior>.jsonl，可直接被 social_ingest / social_profile 吃
  4 无头优先（B站公开页可读）；被风控拦时提示改用 --headed，不硬闯

Usage:
  .venv-housing/bin/python subsidiaries/cph4/tools/fleet/social_collect.py --platform bilibili --url <视频URL> --min 20
  .venv-housing/bin/python subsidiaries/cph4/tools/fleet/social_collect.py --platform bilibili --from-home --min 20
  python3 subsidiaries/cph4/tools/fleet/social_collect.py --self-test
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time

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
RAW = os.path.join(SOCIAL, "raw")
# 2026-11-18 D-20261118-12：采集器原先只认 macOS 内置 Chrome for Testing 路径，
# 在 bm-a(Windows) 上 exe=None → playwright 自带 chromium 未装 → profile 起不来。
# 改为按平台列候选，取第一个存在的；FLUXG_CHROME 可显式覆盖。
CHROME_CANDIDATES = [
    os.environ.get("FLUXG_CHROME", ""),
    os.path.join(os.path.expanduser("~"), ".fluxgroup", "chrome", "chrome-mac-arm64",
                 "Google Chrome for Testing.app", "Contents", "MacOS",
                 "Google Chrome for Testing"),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.join(os.environ.get("LOCALAPPDATA") or "", "Google", "Chrome",
                 "Application", "chrome.exe"),
]


def chrome_exe():
    for c in CHROME_CANDIDATES:
        if c and os.path.exists(c):
            return c
    return None
PROFILE_DIR = os.path.join(os.path.expanduser("~"), ".fluxgroup", "browser-profile")
# 采集用独立 profile：登录窗口会独占 browser-profile 的 ProcessSingleton，
# 用同一个目录会直接报 "Failed to create a ProcessSingleton"（2026-11-17 实锚）。
READER_DIR = os.path.join(os.path.expanduser("~"), ".fluxgroup", "browser-reader")


MODE_FILE = os.path.join(ROOT, ".codely-cli", "state", "MEM-MODE")
WORKER_COST_MB = 1100      # 实测单实例 RSS ≈1.05GB（3 实例线性增长：1.06/2.10/3.16GB）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model_names as _mn  # noqa: E402

# 2026-11-30：原清单写的是三个已删模型——列表全过期等于"该卸的一个都没卸"。
# 改成按实装取（model_names.unloadable），机器上真占内存的才在清单里。
UNLOAD_MODELS = _mn.unloadable()


def free_mb():
    out = subprocess.run(["vm_stat"], capture_output=True, text=True, timeout=5).stdout
    free = 0
    for line in out.splitlines():
        if "Pages free" in line:
            free = int(re.sub(r"[^0-9]", "", line.split(":")[1] or "0") or 0) * 4096 / 1048576
    return free


def unload_models(log=print):
    """采集是内存大户（1.1GB/实例），模型常驻也是（4.6-9GB）。两者同时干必换页。

    实测（2026-11-17）：停掉 4B/9B 后空闲内存 164MB → 4732MB。
    模型按需重载只要 1.5s，所以采集前卸、采集后让它自然重载，是最省的顺序。
    """
    for m in UNLOAD_MODELS:
        subprocess.run(["ollama", "stop", m], capture_output=True, timeout=30)
    log("[collect] 已卸载常驻模型，腾出内存给浏览器（模型下次请求自动重载 ~1.5s）")


def set_mode(mode):
    os.makedirs(os.path.dirname(MODE_FILE), exist_ok=True)
    if mode:
        open(MODE_FILE, "w").write(mode)
    elif os.path.exists(MODE_FILE):
        os.remove(MODE_FILE)


def workers_by_mem(requested=2, reserve_mb=900):
    """按空闲内存算并发上限：留 reserve 给系统，每个 worker 1.1GB。"""
    free = free_mb()
    cap = max(0, int((free - reserve_mb) // WORKER_COST_MB))
    return max(1, min(requested, cap)), free, cap


def profile_for(platform=None):
    """每平台独立 profile（2026-11-17 并发改造）：同一 user_data_dir 不能两开，
    多平台并发必须各自一个目录，否则第二个直接 ProcessSingleton 失败。

    FLUX_PROFILE_SUFFIX 再分一层：只读采集用 `-learn` 之类后缀，就不必和
    "发评论"抢同一个登录态目录。2026-11-25 实锚：reply 的浏览器常驻占住
    browser-bilibili，learn 每轮都打"profile 起不来 → 让路或等锁超时"，
    学习台账因此断更 21 小时（LEARNING-LEDGER 停在 11-24 23:08）。
    """
    base = os.path.join(os.path.expanduser("~"), ".fluxgroup")
    if platform:
        suffix = (os.environ.get("FLUX_PROFILE_SUFFIX") or "").strip()
        return os.path.join(base, "browser-%s%s" % (platform, suffix))
    return PROFILE_DIR

# 各平台评论节点的选择器（多套备选，取命中最多的一套；全不中=结构变了，直接报错）
SELECTORS = {
    "bilibili": [
        # 2026-11-19 起 B站 评论整块搬进 shadow DOM（<bili-comments> → thread-renderer →
        # comment-renderer → bili-rich-text 各一层 shadow），旧选择器 #comment .reply-item
        # 一条都命中不了：实测 20 楼已加载、正文 36 段可取，旧代码却报"只抽到 0 条"。
        # Playwright 的 CSS 能穿透 shadow，但 textContent 不能——正文必须走 SHADOW_JS。
        "bili-comment-renderer",
        "bili-comment-reply-renderer",
        "#comment .reply-item",
        ".reply-list .reply-item",
    ],
    "xiaohongshu": [
        ".comment-item",
        ".comments-container .comment-item",
        ".note-scroller .comment-item",
    ],
    "weibo": [".comment-item", ".item-content"],
}


def _pid_alive(pid):
    try:
        os.kill(int(pid), 0)
        return True
    except Exception:
        return False


def _human_wanting(prof):
    """有人要做"有时效"的事（发帖/真人会话）时，采集主动让路。

    2026-11-22 实锚：采集长期占着 browser-profile，agent_daemon 等锁 180s 必超时 →
    副动作（看/赞/弹幕）整天 0 条、会话哨兵不生成 → 出稿被判 off-session 一条不发。
    三方抢同一把锁靠"等锁超时"解决不了，必须让有时效的优先；采集让路后会自动退到
    reader profile 抓公开内容，不是停工。
    僵尸判据：发帖标记要求 pid 活着且 120s 内；会话哨兵要求 30 分钟内，防止一次崩溃永久挡采集。
    """
    if os.environ.get("FLUX_PROFILE_NO_YIELD") == "1":
        return ""
    sd = os.path.join(ROOT, ".codely-cli", "state")
    p = os.path.join(sd, "POST-PENDING")
    try:
        pid = int(open(p, encoding="utf-8").read().strip() or 0)
        if pid and time.time() - os.path.getmtime(p) < 120 and _pid_alive(pid):
            return "post-pending"
    except Exception:
        pass
    try:
        for f in os.listdir(sd):
            if f.startswith("AGENT-SESSION-"):
                if time.time() - os.path.getmtime(os.path.join(sd, f)) < 1800:
                    return "agent-session"
    except Exception:
        pass
    # 发帖/会话方在等锁前会先落一个 want 标记（见 social_comment._launch）
    try:
        for f in os.listdir(prof):
            if f.startswith(".flux-want-"):
                if time.time() - os.path.getmtime(os.path.join(prof, f)) < 180:
                    return "want"
    except Exception:
        pass
    return ""


def _acquire_profile_lock(prof, wait_s=None, poll=5.0, yield_ok=False):
    """同一 profile 只能一个进程用，后来者排队等，不是直接失败。

    yield_ok 只给"可推迟"的采集用：发帖/会话自己要来时 MUST NOT 自我让路，
    否则 POST-PENDING 是自己写的 → 自己判自己该让 → 第一条必然失败（2026-11-22 实锚）。

    2026-11-19 实锚：守护进程与手动运行撞同一个 profile，输的一方只打印
    "两个 profile 都起不来（可能被别的浏览器进程占用）"，看不出是谁占的、也查不出根因；
    而它每 20 分钟才重试一次，等于一次瞬时冲突丢掉一轮采集。
    锁文件只记 pid：进程活着＝占用中，进程不在＝残留可接管（不需要手工清理）。
    """
    if wait_s is None:
        wait_s = float(os.environ.get("FLUX_PROFILE_WAIT", "180"))
    lock = os.path.join(prof, ".flux-collect.lock")
    t0 = time.time()
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            return lock
        except FileExistsError:
            pass
        holder = ""
        try:
            holder = open(lock, encoding="utf-8").read().strip()
        except Exception:
            pass
        if holder.isdigit() and int(holder) == os.getpid():
            # 可重入：同一进程先后开两次浏览器（复核多条评论就是这种情况）不能被自己的锁挡住
            return lock
        # 有时效的动作在等：本轮让路，别把等锁超时变成"副动作整天空转"。
        # 只有采集自己让路，发帖方不许自我让路（见 docstring）。
        if yield_ok and _human_wanting(prof):
            return None
        alive = False
        if holder.isdigit():
            try:
                os.kill(int(holder), 0)
                alive = True
            except Exception:
                alive = False
        if not alive:
            try:
                os.remove(lock)          # 残留锁：持有者已不在，接管
            except Exception:
                pass
            continue
        # 僵尸持有者：进程活着但浏览器早没了（2026-11-24 实锚：browserd 10:50 开的上下文崩掉后
        # 锁文件仍写它的 pid，养号被挡 70 分钟、一上午只看 14 条）。判据=锁龄 + 该 profile 下
        # 没有活的 Chrome 在用；两条同时满足才回收，避免把正在跑的采集误杀。
        try:
            age = time.time() - os.path.getmtime(lock)
            if age > float(os.environ.get("FLUX_LOCK_STALE_S", "1200")):
                holders = subprocess.run(["pgrep", "-f", "user-data-dir=%s" % prof],
                                         capture_output=True, text=True).stdout.split()
                if not holders:
                    os.remove(lock)
                    continue
        except Exception:
            pass
        if time.time() - t0 > wait_s:
            return None
        time.sleep(poll)


def release_profile_lock(prof):
    """用完就放锁：复核/发帖是一条条来的，不释放会把后面每一次都挡在自己的锁外面。"""
    lock = os.path.join(prof, ".flux-collect.lock")
    try:
        if open(lock, encoding="utf-8").read().strip() == str(os.getpid()):
            os.remove(lock)
            return True
    except Exception:
        pass
    return False


def _launch(p, headed=False, platform=None):
    """优先用登录态所在的 browser-profile（评论区要登录才渲染）；
    若被别的进程占用（ProcessSingleton），退回 reader profile 只抓公开内容。

    2026-11-17 实锚：采集原来固定用 reader profile，而登录态存在 browser-profile，
    等于"登录了但采集用另一个没登录的浏览器"——B站 评论区不渲染，永远 0 条。
    """
    exe = chrome_exe()
    base = dict(headless=not headed, locale="zh-CN", timezone_id="Asia/Shanghai",
                viewport={"width": 1440, "height": 900},
                args=["--disable-blink-features=AutomationControlled"])
    if exe:
        base["executable_path"] = exe
    cands = [profile_for(platform)] if platform else [PROFILE_DIR, READER_DIR]
    errs = []
    for prof in cands:
        try:
            os.makedirs(prof, exist_ok=True)
        except Exception as e:
            errs.append("%s: mkdir %s" % (os.path.basename(prof), str(e)[:60]))
            continue
        if _acquire_profile_lock(prof, yield_ok=True) is None:
            errs.append("%s: 让路或等锁超时（发帖/会话要这个 profile）" % os.path.basename(prof))
            continue
        try:
            return p.chromium.launch_persistent_context(user_data_dir=prof, **base)
        except Exception as e:
            # 2026-11-19 实锚：这里原来 `continue` 把异常吞掉，日志只留一句
            # "可能被别的浏览器进程占用"，排查两小时查不出根因。错误必须带出来。
            errs.append("%s: %s: %s" % (os.path.basename(prof),
                                        type(e).__name__, str(e).strip().splitlines()[0][:160]))
            continue
    raise SystemExit("profile 起不来 → " + " | ".join(errs))


def _clean(s):
    s = re.sub(r"\s+", " ", s or "").strip()
    return s[:300]


# 只收文本节点、跳过 style/script：shadow 里 textContent 会把 CSS 一起带出来
# （实测 bili-rich-text 的 textContent 头 90 字全是 `:host { --bili-rich-text-... }`）。
SHADOW_JS = """() => {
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


def extract(page, platform, limit=200):
    """按选择器抽评论，返回 [(text, author, likes)]。命中最多的一套胜出。

    B站 优先走 SHADOW_JS（新组件在 shadow DOM 里，选择器的 inner_text 拿不到正文）；
    拿不到才回落旧选择器——别让一次改版把整条采集线打死。
    """
    if platform == "bilibili":
        try:
            texts = page.evaluate(SHADOW_JS) or []
            got = [(t[:200], "", 0) for t in texts if len(_clean(t)) >= 2][:limit]
            if got:
                return got
        except Exception:
            pass
    best = []
    for sel in SELECTORS.get(platform, []):
        try:
            nodes = page.locator(sel)
            n = min(nodes.count(), limit)
            got = []
            for i in range(n):
                el = nodes.nth(i)
                try:
                    text = _clean(el.inner_text())
                except Exception:
                    continue
                if len(text) < 2:
                    continue
                got.append((text[:200], "", 0))
            if len(got) > len(best):
                best = got
        except Exception:
            continue
    return best


def agent_session_active(max_age_s=900):
    """养号会话进行中？（AGENT-SESSION-* 新鲜即视为占用）

    为什么采集要让路：CEO 2026-11-20「我的机器就专门做养号」。
    2026-11-24 实锚：采集抢 browser-bilibili 的 profile，agent 反复「让路：profile 在采集手里」，
    一上午 acct1 只看 14 条、acct3 看 11 条——看着"浏览器在跑"，实际是采集把养号顶开了。
    """
    import glob
    d = os.path.join(os.path.dirname(os.path.dirname(HERE)), ".codely-cli", "state")
    for f in glob.glob(os.path.join(d, "AGENT-SESSION-*")):
        try:
            if time.time() - os.path.getmtime(f) < max_age_s:
                return True, os.path.basename(f)
        except OSError:
            continue
    return False, ""


def collect(url, platform, limit=200, min_n=20, scrolls=8, headed=False):
    # 让路只在"共用一个 profile"时才需要。设置了 FLUX_PROFILE_SUFFIX 的调用方
    # 用的是自己的目录（如 browser-bilibili-learn），和养号不抢锁，再让路等于白停。
    if not (os.environ.get("FLUX_PROFILE_SUFFIX") or "").strip():
        busy, who = agent_session_active()
        if busy:
            return None, "养号会话进行中（%s）：采集让路，等这一场跑完" % who
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return None, "未装 playwright（用 .venv-housing/bin/python 运行）"
    with sync_playwright() as p:
        ctx = _launch(p, headed=headed, platform=platform)
        try:
            pg = ctx.pages[0] if ctx.pages else ctx.new_page()
            try:
                pg.goto(url, wait_until="domcontentloaded", timeout=60000)
            except Exception as e:
                return None, "打开失败：%s" % str(e)[:80]
            time.sleep(4)
            body = pg.inner_text("body")[:400]
            if any(k in body for k in ("当前网络存在风险", "系统监测到您的网络环境", "unhuman")):
                return None, "被平台风控拦截（%s）——换 --headed 或用你自己的网络再试" % platform
            got = []
            for _ in range(max(1, scrolls)):
                got = extract(pg, platform, limit)
                if len(got) >= min_n:
                    break
                pg.mouse.wheel(0, 2400)
                time.sleep(2.2)
            if len(got) < min_n:
                # 打印看到的骨架，便于下一次改选择器（不写空文件冒充成功）
                skel = pg.evaluate("""() => [...document.querySelectorAll('[class*="comment"],[id*="comment"]')]
                    .slice(0,12).map(e=>e.id?('#'+e.id):('.'+String(e.className).split(' ')[0]))""")
                return None, "只抽到 %d 条（<%d），页面评论结构=%s" % (len(got), min_n, skel[:8])
            rows, seen = [], set()
            for t, a, lk in got:
                if t in seen:
                    continue
                seen.add(t)
                rows.append({"id": "c%d" % len(rows), "author": a, "text": t,
                             "thread": url, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")})
            return rows, ""
        finally:
            try:
                ctx.close()
            except Exception:
                pass


def discover_public(keyword, limit=8, headed=False):
    """按关键词找公开视频，把 URL 写进 SOURCES（按人群缺口定向采料的入口）。

    2026-11-19 复原：这个函数在 11-16 的 collect 重写里被删了，于是"按人群缺口定向
    找视频"这条路断了，只能反复采同几个源（段位覆盖停在 8/14）。关键词→人群的映射
    放在 segment_fill.py，本函数只负责"关键词→URL→SOURCES"。
    """
    from playwright.sync_api import sync_playwright
    import urllib.parse
    q = urllib.parse.quote(keyword)
    urls = []
    with sync_playwright() as p:
        ctx = _launch(p, headed=headed, platform="bilibili")
        try:
            pg = ctx.pages[0] if ctx.pages else ctx.new_page()
            pg.goto("https://search.bilibili.com/all?keyword=%s" % q,
                    wait_until="domcontentloaded", timeout=60000)
            time.sleep(5)
            for _ in range(4):
                got = pg.eval_on_selector_all("a[href*='/video/BV']",
                                              "els=>[...new Set(els.map(e=>e.href))]")
                urls = got if len(got) > len(urls) else urls
                pg.mouse.wheel(0, 1800)
                time.sleep(2)
        finally:
            try:
                ctx.close()
            except Exception:
                pass
    urls = [u.split("?")[0] for u in urls][:limit]
    if not urls:
        return None, "搜索没拿到视频链接（可能触发风控）"
    path = os.path.join(SOCIAL, "SOURCES-v1.json")
    cfg = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {"platforms": {}}
    node = cfg.setdefault("platforms", {}).setdefault("bilibili", {})
    old = [u for u in (node.get("urls") or []) if u]
    merged = list(dict.fromkeys(old + urls))
    # 2026-11-19 实锚：原 `[:80]` 保留的是**最旧**的 80 条，于是补采到的新源永远被截掉
    # （日志写"新增 16 个源"，SOURCES 却一直 80 条、一个新 URL 都没进来）。改保留最新、上限 120。
    merged = merged[-120:]
    node["urls"] = merged
    node["enabled"] = True
    node["public_keywords"] = list(dict.fromkeys((node.get("public_keywords") or []) + [keyword]))
    json.dump(cfg, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return urls, ""


def discover(platform, limit=5, headed=False):
    """登录态下自动发现"自己的作品页"，写进 SOURCES-v1.json。

    为什么要这一步：24h 循环需要目标页清单，而人不该每天手贴 URL。
    B站=打开 space.bilibili.com（会跳到自己主页）取 /video/BV 链接。
    """
    if platform != "bilibili":
        return None, "暂只支持 bilibili 自动发现（其它平台先手填 urls）"
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return None, "未装 playwright"
    urls = []
    with sync_playwright() as p:
        ctx = _launch(p, headed=headed, platform="bilibili")
        try:
            pg = ctx.pages[0] if ctx.pages else ctx.new_page()
            pg.goto("https://space.bilibili.com/", wait_until="domcontentloaded", timeout=60000)
            time.sleep(5)
            if any(k in pg.inner_text("body")[:200] for k in ("登录", "扫码")):
                return None, "未登录（先 --login bilibili）"
            for _ in range(3):
                got = pg.eval_on_selector_all(
                    "a[href*='/video/BV']", "els=>[...new Set(els.map(e=>e.href))]")
                urls = got if len(got) > len(urls) else urls
                pg.mouse.wheel(0, 1600)
                time.sleep(2)
        finally:
            try:
                ctx.close()
            except Exception:
                pass
    urls = [u.split("?")[0] for u in urls][:limit]
    if not urls:
        return None, "主页没找到作品链接（可能账号零作品）"
    path = os.path.join(SOCIAL, "SOURCES-v1.json")
    cfg = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {"platforms": {}}
    cfg.setdefault("platforms", {}).setdefault("bilibili", {})["urls"] = urls
    cfg["platforms"]["bilibili"]["enabled"] = True
    cfg.setdefault("platforms", {}).setdefault("bilibili", {})["discovered_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    json.dump(cfg, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return urls, ""


def self_test():
    cases = []
    # 1 选择器表覆盖三个平台
    cases.append(("选择器表有三平台", all(k in SELECTORS for k in ("bilibili", "xiaohongshu", "weibo"))))
    # 2 清洗：去多余空白、截断
    cases.append(("清洗去空白", _clean("  a\n\n  b  ") == "a b"))
    cases.append(("清洗截断 300", len(_clean("x" * 500)) == 300))
    # 3 平台未知时 extract 返回空（不瞎猜）
    cases.append(("未知平台不猜选择器", SELECTORS.get("myspace") is None))
    # 4 抓不到必须有明确失败语（不写空文件）
    rows, why = collect("about:blank", "bilibili", min_n=3, scrolls=1)
    cases.append(("抓不到要明说", rows is None and isinstance(why, str) and why))
    ok = sum(1 for _, v in cases if v)
    for n, v in cases:
        if not v:
            print("  FAIL %s" % n)
    print("[self-test] %d/%d %s" % (ok, len(cases), "PASS" if ok == len(cases) else "FAIL"))
    print("[self-test] 注：真实抓取需联网，自检只验判据与失败语")
    return 0 if ok == len(cases) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--platform", default="bilibili", choices=list(SELECTORS))
    ap.add_argument("--url", default=None)
    ap.add_argument("--from-home", action="store_true", help="从平台首页取第一条内容（B站）")
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--min", type=int, default=20)
    ap.add_argument("--scrolls", type=int, default=8)
    ap.add_argument("--headed", action="store_true")
    ap.add_argument("--out", default=RAW)
    ap.add_argument("--discover", default=None, help="登录态下自动发现自己的作品页（bilibili）")
    ap.add_argument("--discover-public", default=None,
                    help="按关键词发现公开视频并写进 SOURCES（定向补人群缺口用）")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    # 平台租约：不是本平台时段就让位（DEFER 退 75，调用方按"可重试"处理，不记 FAIL 退避）
    try:
        sys.path.insert(0, HERE)
        import res_alloc
        _rc, _why = res_alloc.may(a.platform)
    except Exception as _e:
        _rc, _why = 0, "仲裁器不可用（%s）：放行" % type(_e).__name__
    if _rc == 75:
        print("[collect] 让位：%s" % _why)
        return 75
    if _rc != 0:
        print("[collect] 资源拒绝：%s" % _why)
        return 76
    if a.discover_public:
        urls, why = discover_public(a.discover_public, limit=8, headed=a.headed)
        if urls is None:
            print("[collect] 关键词发现失败：%s" % why)
            return 3
        print("[collect] 关键词「%s」发现 %d 个公开视频，已并入 SOURCES" % (a.discover_public, len(urls)))
        for u in urls[:5]:
            print("  -", u)
        return 0

    if a.discover:
        urls, why = discover(a.discover, limit=5, headed=a.headed)
        if urls is None:
            print("[collect] 发现失败：%s" % why)
            return 3
        print("[collect] 已写入 SOURCES-v1.json 的 %s 目标页 %d 条：" % (a.discover, len(urls)))
        for u in urls:
            print("  -", u)
        return 0
    url = a.url
    if a.from_home and not url:
        # 从首页推荐里拿第一条视频，避免"要你给 URL 才能动"
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                ctx = _launch(p, headed=a.headed)
                pg = ctx.pages[0] if ctx.pages else ctx.new_page()
                pg.goto("https://www.bilibili.com/", wait_until="domcontentloaded", timeout=60000)
                time.sleep(4)
                links = pg.eval_on_selector_all(
                    "a[href*='/video/BV']", "els=>[...new Set(els.map(e=>e.href))].slice(0,1)")
                url = links[0] if links else None
                ctx.close()
        except Exception as e:
            print("[collect] 取首页视频失败：%s" % str(e)[:80])
    if not url:
        print("[collect] 需要 --url 或 --from-home")
        return 2
    rows, why = collect(url, a.platform, limit=a.limit, min_n=a.min,
                        scrolls=a.scrolls, headed=a.headed)
    if rows is None:
        print("[collect] 失败：%s" % why)
        return 3
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, "%s.comment.jsonl" % a.platform)
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("[collect] %s 抓到 %d 条 -> %s" % (a.platform, len(rows), path))
    print("[collect] 下一步：python3 subsidiaries/cph4/tools/fleet/social_profile.py --raw-dir %s" % a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
