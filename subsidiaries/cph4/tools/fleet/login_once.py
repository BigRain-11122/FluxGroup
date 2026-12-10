#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""login_once.py — 开一个**有界**的有头浏览器窗口，让 CEO 亲手登录一次。

为什么需要这个脚本：
  知乎与懂车帝的风控都认"这个 profile 有没有登录态"。
  CEO 在自己日常浏览器里登录了知乎，但那是另一个 profile——
  `~/.fluxgroup/browser-zhihu` 里没有那些 cookie，所以问题页一律 40362。
  懂车帝更直接：未登录时内容页正文被登录框顶替成 46 个字符。

设计约束：
  · 只在 CEO 明确说「开窗口」时运行——静默律，不主动弹窗；
  · 有界：默认最多等 10 分钟，到点自己关，不挂在后台；
  · 不代填手机号、不碰验证码，只等 CEO 自己操作；
  · 登录成功后立刻落盘 profile 并打印确认，之后各线正常跑。

用法：
  python3 subsidiaries/cph4/tools/fleet/login_once.py --platform zhihu
  python3 subsidiaries/cph4/tools/fleet/login_once.py --platform dongchedi
  python3 subsidiaries/cph4/tools/fleet/login_once.py --platform both      # 依次开两个窗口
"""
import argparse
import json
import os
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
VENV_PY = os.path.join(ROOT, ".venv-housing", "bin", "python")
CHROME = os.path.expanduser(
    "~/.fluxgroup/chrome/chrome-mac-arm64/Google Chrome for Testing.app"
    "/Contents/MacOS/Google Chrome for Testing")
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

PLATFORMS = {
    "zhihu": {
        "profile": os.path.expanduser("~/.fluxgroup/browser-zhihu"),
        "home": "https://www.zhihu.com/",
        "name": "知乎",
        # 知乎登录后 cookie 里会出现 z_c0；这是比"页面上有头像"更硬的判据，
        # 头像可能是推荐位的别人的。
        "cookie_marks": ["z_c0"],
    },
    "dongchedi": {
        "profile": os.path.expanduser("~/.fluxgroup/browser-dcd"),
        "home": "https://www.dongchedi.com/",
        "name": "懂车帝",
        # 懂车帝登录后内容页不再有登录墙；用 cookie 名判，页面上还有一系列
        # passport/session 名字，任一个出现即视为已登录。
        "cookie_marks": ["sessionid", "sid_tt", "passport_csrf_token",
                         "sid_guard", "uid_tt", "dcd_uid"],
    },
}


def _ensure_pw():
    try:
        import playwright  # noqa: F401
        return
    except Exception:
        pass
    if os.environ.get("LOGIN_REEXEC") == "1" or not os.path.exists(VENV_PY):
        raise SystemExit("playwright 不可用（%s）" % VENV_PY)
    os.environ["LOGIN_REEXEC"] = "1"
    os.execv(VENV_PY, [VENV_PY, os.path.abspath(__file__)] + sys.argv[1:])


def logged_in(ctx, marks):
    try:
        names = {(c.get("name") or "") for c in ctx.cookies()}
    except Exception:
        return False
    return any(m in names for m in marks)


def do_login(key, wait_s, log=print):
    cfg = PLATFORMS[key]
    from playwright.sync_api import sync_playwright
    log("\n" + "=" * 56)
    log("请在刚打开的窗口里登录【%s】（手机验证码或扫码都行）" % cfg["name"])
    log("最多等你 %d 分钟；登录完成我会自动关窗口。" % (wait_s // 60))
    log("=" * 56)
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            cfg["profile"], headless=False, executable_path=CHROME,
            user_agent=UA, locale="zh-CN",
            viewport={"width": 1280, "height": 900}, args=["--start-maximized"])
        try:
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto(cfg["home"], wait_until="domcontentloaded", timeout=30000)
            deadline = time.time() + wait_s
            ok = False
            last_note = 0
            while time.time() < deadline:
                page.wait_for_timeout(3000)
                if logged_in(ctx, cfg["cookie_marks"]):
                    ok = True
                    break
                left = int(deadline - time.time())
                if left // 60 != last_note:
                    last_note = left // 60
                    log("  …还在等（剩 %d 分钟）" % max(1, last_note))
            if ok:
                # 登录后停 3 秒让 cookie 写稳，否则 profile 落盘可能缺最后几个。
                page.wait_for_timeout(3000)
                log("  ✅ 【%s】登录成功，cookie 已落盘" % cfg["name"])
            else:
                log("  ⏱ 超时未检测到登录态。cookie 可能仍已保存——你可以稍后让我复查。")
            return ok
        finally:
            try:
                ctx.close()
            except BaseException:
                pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--platform", default="both",
                    choices=["zhihu", "dongchedi", "both"])
    ap.add_argument("--wait-min", type=int, default=10)
    a = ap.parse_args()
    _ensure_pw()
    keys = ["zhihu", "dongchedi"] if a.platform == "both" else [a.platform]
    res = {}
    for k in keys:
        res[k] = do_login(k, a.wait_min * 60)
        if k != keys[-1] and not res[k]:
            print("\n（%s 没登上，继续下一个；随时可以单独重跑）" % PLATFORMS[k]["name"])
    print("\n结果：" + json.dumps(res, ensure_ascii=False))
    # 只要有一个成功就返回 0；全失败返回 2，便于调用方判断
    return 0 if any(res.values()) else 2


if __name__ == "__main__":
    sys.exit(main())
