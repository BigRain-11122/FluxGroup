#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zhihu_verify.py — 开有头窗口停在知乎，等 CEO 完成验证（扫码/摇一摇），
然后检测 40362 是否解除。

与 login_once.py 的区别：那个判"有没有登录态"（cookie 名），
这个判"40362 是否解除"（问题页能不能打开）。本次问题是后者：
z_c0 一直在、有效到 2027，但设备被判异常。

有界：最多等 --wait-min 分钟，到点自己关并如实报告还没解除。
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
VENV = os.path.join(ROOT, ".venv-housing", "bin", "python")
CHROME = os.path.expanduser(
    "~/.fluxgroup/chrome/chrome-mac-arm64/Google Chrome for Testing.app"
    "/Contents/MacOS/Google Chrome for Testing")
PROFILE = os.path.expanduser("~/.fluxgroup/browser-zhihu")
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
HOME = "https://www.zhihu.com/"
LOG = os.path.join(ROOT, ".codely-cli", "state", "zhihu-verify.log")


def _ensure_pw():
    try:
        import playwright  # noqa: F401
        return
    except Exception:
        pass
    if os.environ.get("ZV_REEXEC") == "1" or not os.path.exists(VENV):
        raise SystemExit("playwright 不可用")
    os.environ["ZV_REEXEC"] = "1"
    os.execv(VENV, [VENV, os.path.abspath(__file__)] + sys.argv[1:])


def test_url():
    """取一个在册的真实问题链做探针。"""
    p = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "social", "zhihu", "ANSWERS.jsonl")
    try:
        with open(p, encoding="utf-8") as f:
            for ln in f:
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    d = json.loads(ln)
                except Exception:
                    continue
                u = d.get("url") or ""
                if "question/" in u:
                    return u
    except FileNotFoundError:
        pass
    return "https://www.zhihu.com/question/19550225"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wait-min", type=int, default=8)
    a = ap.parse_args()
    _ensure_pw()
    from playwright.sync_api import sync_playwright

    os.makedirs(os.path.dirname(LOG), exist_ok=True)

    def say(msg):
        line = "%s %s" % (time.strftime("%H:%M:%S"), msg)
        print(line, flush=True)
        try:
            with open(LOG, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except Exception:
            pass

    target = test_url()
    say("窗口已开，目标探针=%s" % target[:60])
    say("请在这个窗口里完成验证（扫码 / 手机摇一摇 / 正常浏览几分钟）")
    say("我会每 45 秒试一次问题页，通了立刻告诉你并关窗")

    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            PROFILE, headless=False, executable_path=CHROME,
            user_agent=UA, locale="zh-CN",
            viewport={"width": 1280, "height": 880},
            args=["--disable-blink-features=AutomationControlled",
                  "--window-position=80,80"])
        ok = False
        try:
            pg = ctx.pages[0] if ctx.pages else ctx.new_page()
            pg.goto(HOME, wait_until="domcontentloaded", timeout=30000)
            deadline = time.time() + a.wait_min * 60
            attempt = 0
            while time.time() < deadline:
                # 先给 CEO 留时间操作，再探针；探针用一个新标签页，不打断他正在看的页面
                pg.wait_for_timeout(45000)
                attempt += 1
                try:
                    probe = ctx.new_page()
                    r = probe.goto(target, wait_until="domcontentloaded", timeout=30000)
                    probe.wait_for_timeout(2000)
                    t = probe.inner_text("body") or ""
                    blocked = "40362" in t or "请求存在异常" in t
                    say("第 %d 次探针 http=%s len=%d 40362=%s"
                        % (attempt, r.status if r else None, len(t), blocked))
                    try:
                        probe.close()
                    except Exception:
                        pass
                    if not blocked and len(t) > 300:
                        ok = True
                        break
                except BaseException as e:
                    say("第 %d 次探针异常 %s" % (attempt, str(e)[:60]))
            if ok:
                say("✅ 40362 已解除——问题页能正常打开了")
            else:
                say("⏱ 到点仍未解除（试了 %d 次）。cookie 已保存，晚点可以再验。" % attempt)
        finally:
            try:
                ctx.close()
            except BaseException:
                pass
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
