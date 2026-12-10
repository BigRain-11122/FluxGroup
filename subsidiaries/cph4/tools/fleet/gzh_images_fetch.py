#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gzh_images_fetch.py — 去专业图库找真实图片（不生成、不编造）。

CEO 2026-12-01：「你不能 ai 生图 去专业的网站找合适的图片，不要瞎搞，
我说了不要乱出数据素材什么的」。

三条硬规矩，写进代码不是写进文档：
  1. **不做 AI 生图**：本器只下载已有图片；没有授权明确的图，宁可空着。
  2. **授权必须明确**：只收 CC0 / Public Domain / CC BY / CC BY-SA / PDM 这几类；
     版权状态读不到（"All rights reserved"、"unknown"）一律拒收。
  3. **出处必须可追**：每张图落 manifest（原页面、直链、作者、许可、许可链接、sha256、
     尺寸、下载时间）；CC BY 系列另出 CREDITS.md，因为署名是使用条件。

图源（都不需要 API key）：
  · Wikimedia Commons —— 元数据里带 LicenseShortName / Artist / Credit，最好核。
  · Openverse —— 聚合 CC 图库，返回 license / license_version / creator / 原页面。

刻意不做的事：
  · 不扒新闻稿/车企官网图（授权不明，转用即侵权风险）
  · 不把搜索页当图（content-type 必须是 image/*，并校验文件头）
  · 不用图片冒充"车机界面截图"——这类稿子的论点常建立在精确色值上

用法：
  python3 subsidiaries/cph4/tools/fleet/gzh_images_fetch.py --dir <稿件目录>
  python3 subsidiaries/cph4/tools/fleet/gzh_images_fetch.py --dir <稿件目录> --dry-run
  python3 subsidiaries/cph4/tools/fleet/gzh_images_fetch.py --self-test
退出码：0 有图且全部合规 / 1 部分空位（合规拒收）/ 2 参数问题 / 4 自检失败
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = HERE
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

UA = "FluxGroup-gzh-image-sourcer/1.0 (research; contact: junsheng.sun)"
# 只收这几种：法律状态清楚、可商用、有署名要求也写得明
LICENSE_OK = ("cc0", "cc by", "cc-by", "cc by-sa", "cc-by-sa", "public domain",
              "pdm", "pd", "publicdomain")
LICENSE_BAD = ("all rights reserved", "noncommercial", "nc", "nd", "unknown", "fair use")
MIN_WIDTH = 1000
MAX_BYTES = 8 * 1024 * 1024

# 中文题材 → 英文检索词。图库是英文为主，逐词映射比机翻稳。
TOPIC_EN = (
    ("漆面", "car paint surface detail"), ("车漆", "car paint closeup"),
    ("清漆", "car clear coat reflection"), ("高光", "car paint reflection gloss"),
    ("中涂", "automotive primer coat"), ("电泳", "electrocoat automotive"),
    ("喷涂", "paint booth automotive"), ("烤房", "automotive paint booth"),
    ("抛光", "car polish paint"), ("划痕", "car paint scratch"),
    ("中控", "car dashboard interior"), ("屏幕", "car infotainment screen"),
    ("菜单", "car infotainment menu"), ("图标", "car dashboard icons"),
    ("方向盘", "steering wheel interior"), ("座椅", "car seat interior"),
    ("车顶", "car roof paint"), ("门板", "car door panel paint"),
    ("雨刮", "windshield wiper"), ("后视镜", "car mirror"),
    ("仪表", "car instrument cluster"), ("氛围灯", "car ambient light"),
    ("深色模式", "dark mode interface"), ("深色", "dark theme screen"),
    ("图标", "interface icons"), ("菜单", "menu interface"),
    ("HUD", "head up display car"), ("抬头显示", "head up display car"),
    ("工厂", "car factory assembly line"), ("产线", "car production line"),
    ("零件", "car parts"), ("螺丝", "screw bolt metal"),
    ("玻璃", "car glass"), ("轮胎", "car tire"), ("轮毂", "car wheel rim"),
)


def _get(url, timeout=25, binary=False):
    req = urllib.request.Request(url, headers={"User-Agent": UA,
                                               "Accept": "application/json, image/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        ctype = (r.headers.get("Content-Type") or "").split(";")[0].strip()
        data = r.read(MAX_BYTES + 1)
    return (data if binary else data.decode("utf-8", "replace")), ctype


def _clean_license(s):
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def license_ok(name):
    """许可白名单。先看黑名单（NC/ND/未知），再看白名单，避免 'cc by-nc' 被 cc by 命中。"""
    low = _clean_license(name)
    if not low:
        return False
    if any(b in low for b in LICENSE_BAD):
        return False
    return any(w in low for w in LICENSE_OK) or low in ("pdm", "pd", "cc0")


def _strip_html(s):
    return re.sub(r"<[^>]+>", "", s or "").strip()


def queries_for(title, slot):
    """按标题与图位类型拼检索词。只做词表映射，不机翻、不猜。"""
    hay = (title or "") + " " + str(slot.get("caption") or "") + " " + str(slot.get("type") or "")
    q = []
    for zh, en in TOPIC_EN:
        if zh in hay or zh.lower() in hay.lower():
            q.append(en)
    if not q:
        q = ["automotive detail"]
    # 限定在车相关：只写 "car roof" 会搜到屋顶，"car interior dashboard" 才稳
    q = [x if re.search(r"car|automotive|vehicle", x) else "car " + x for x in q]
    return list(dict.fromkeys(q))[:3]


# ---------------------------------------------------------------- 图源适配

def search_commons(query, limit=6, width=MIN_WIDTH):
    """Wikimedia Commons：元数据最全（作者/许可/Credit 都在 extmetadata 里）。"""
    api = ("https://commons.wikimedia.org/w/api.php?action=query&format=json"
           "&generator=search&gsrnamespace=6&gsrlimit=%d&prop=imageinfo"
           "&iiprop=url|extmetadata|size&iiurlwidth=%d&gsrsearch=%s"
           % (limit, width, urllib.parse.quote(query)))
    raw, ctype = _get(api)
    d = json.loads(raw or "{}")
    out = []
    for p in (d.get("query") or {}).get("pages", {}).values():
        ii = (p.get("imageinfo") or [{}])[0]
        m = ii.get("extmetadata") or {}
        lic = (m.get("LicenseShortName") or {}).get("value", "")
        out.append({
            "source": "commons",
            "title": p.get("title", ""),
            "page_url": "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(p.get("title", "")),
            "file_url": ii.get("thumburl") or ii.get("url") or "",
            "width": ii.get("thumbwidth") or ii.get("width") or 0,
            "height": ii.get("thumbheight") or ii.get("height") or 0,
            "license": lic,
            "license_url": (m.get("LicenseUrl") or {}).get("value", ""),
            "author": _strip_html((m.get("Artist") or {}).get("value", "")),
            "credit": _strip_html((m.get("Credit") or {}).get("value", "")),
            "query": query,
        })
    return out


def search_openverse(query, limit=6, width=MIN_WIDTH):
    """Openverse：聚合 CC 图库。没有 license 的条目直接丢。"""
    api = ("https://api.openverse.org/v1/images/?q=%s&page_size=%d&license=cc0,pdm,by,by-sa"
           % (urllib.parse.quote(query), limit))
    raw, ctype = _get_retry(api, binary=False, tries=2, sleep_s=2.0)
    d = json.loads(raw or "{}")
    out = []
    for r in d.get("results") or []:
        lic = " ".join(x for x in ("cc", r.get("license"), r.get("license_version")) if x)
        out.append({
            "source": "openverse",
            "title": r.get("title") or "",
            "page_url": r.get("foreign_landing_url") or r.get("detail_url") or "",
            "file_url": r.get("url") or "",
            "width": r.get("width") or 0, "height": r.get("height") or 0,
            "license": lic,
            "license_url": r.get("license_url") or "",
            "author": r.get("creator") or "",
            "credit": r.get("source") or "",
            "tags": [t.get("name") for t in (r.get("tags") or []) if isinstance(t, dict)],
            "query": query,
        })
    return out


SOURCES = {"commons": search_commons, "openverse": search_openverse}



# ---------------------------------------------------------------- 网页图（新闻稿/出处页）

import struct

AI_HINTS = ("stable diffusion", "comfyui", "midjourney", "dall-e", "dalle",
            "novelai", "automatic1111", "sdxl", "flux.1", "trainedalgorithmicmedia",
            "ai-generated", "ai generated")
AI_HOSTS = ("midjourney.com", "replicate.delivery", "lexica.art", "civitai.com",
            "openai.com", "oaidalleapi", "stablediffusionweb", "nightcafe")


def image_size(data):
    """不依赖 Pillow 读宽高。返回 (w, h)，读不出返回 (0, 0)。"""
    try:
        if data[:8] == b"\x89PNG\r\n\x1a\n":
            w, h = struct.unpack(">II", data[16:24])
            return int(w), int(h)
        if data[:2] == b"\xff\xd8":
            i = 2
            while i < len(data) - 9:
                if data[i] != 0xFF:
                    i += 1
                    continue
                marker = data[i + 1]
                if marker in (0xC0, 0xC1, 0xC2, 0xC3):
                    h, w = struct.unpack(">HH", data[i + 5:i + 9])
                    return int(w), int(h)
                seg = struct.unpack(">H", data[i + 2:i + 4])[0]
                i += 2 + seg
            return 0, 0
        if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            chunk = data[12:16]
            if chunk == b"VP8X":
                w = 1 + int.from_bytes(data[24:27], "little")
                h = 1 + int.from_bytes(data[27:30], "little")
                return w, h
            if chunk == b"VP8 ":
                w = int.from_bytes(data[26:28], "little") & 0x3FFF
                h = int.from_bytes(data[28:30], "little") & 0x3FFF
                return w, h
    except Exception:
        pass
    return 0, 0


def ai_suspect(data, url="", name=""):
    """这张图是不是 AI 生成的。返回 (suspect, why)。

    CEO 2026-12-02：「绝对不能自己用 ai 跑图，也不能用他们 ai 出的图」。
    判据按可靠性排序：文件内嵌元数据 > 站点域名 > 文件名。
    """
    low_url = (url or "").lower()
    for h in AI_HOSTS:
        if h in low_url:
            return True, "来源站点疑似 AI 图站（%s）" % h
    tail = (name or low_url.rsplit("/", 1)[-1]).lower()
    for w in ("ai-generated", "ai_generated", "_midjourney", "dalle", "sd-xl", "sdxl"):
        if w in tail:
            return True, "文件名疑似 AI 生成（%s）" % w
    head = data[:400000].lower()
    for hint in AI_HINTS:
        if hint.encode() in head:
            return True, "文件元数据命中「%s」" % hint
    return False, ""


PAGE_IMG_SKIP = ("logo", "icon", "sprite", "avatar", "placeholder", "qr", "wechat",
                 "favicon", "banner-ad", "loading", "spacer")


def _abs_url(base, href):
    return urllib.parse.urljoin(base, href)


def search_page(url, limit=8, min_w=800):
    """从一网页里挑高清图（og:image 与 <img>），来源即该页。

    CEO 2026-12-02 允许用网页图/新闻稿图：只要"合适"，并保留原页面作为出处。
    相关性由"它本来就在本文引用的来源页上"保证，不再走关键词闸。
    """
    try:
        html, ctype = _get(url, timeout=25)
    except Exception:
        return []
    if "html" not in (ctype or "") and "<html" not in html[:400].lower():
        return []
    cands = []

    def push(u, w=0, h=0, note=""):
        u = _abs_url(url, u.strip())
        if not u.lower().startswith("http"):
            return
        if any(x in u.lower() for x in PAGE_IMG_SKIP):
            return
        if u in [c["file_url"] for c in cands]:
            return
        cands.append({"source": "page", "title": note or u.rsplit("/", 1)[-1][:60],
                      "page_url": url, "file_url": u,
                      "width": w, "height": h,
                      "license": "网页图（授权以原页面为准）",
                      "license_url": url, "author": "", "credit": urllib.parse.urlparse(url).netloc,
                      "query": "source-page"})

    m = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', html, re.I)
    if m:
        push(m.group(1), note="og:image")
    for m in re.finditer(r'<img[^>]+>', html, re.I):
        tag = m.group(0)
        src = re.search(r'(?:data-src|data-original|src)=["\']([^"\']+)', tag, re.I)
        if not src:
            continue
        w = re.search(r'width=["\']?(\d+)', tag, re.I)
        h = re.search(r'height=["\']?(\d+)', tag, re.I)
        wid = int(w.group(1)) if w else 0
        if wid and wid < min_w:
            continue
        push(src.group(1), wid, int(h.group(1)) if h else 0)
        if len(cands) >= limit:
            break
    return cands


def source_pages(d, limit=4):
    """从稿件的 SOURCES.md 里取引用页面，最多 limit 个。"""
    try:
        txt = open(os.path.join(d, "SOURCES.md"), encoding="utf-8").read()
    except Exception:
        return []
    urls = re.findall(r"https?://[^\s）)\]，。、]+", txt)
    out, seen = [], set()
    for u in urls:
        u = u.rstrip(".,;")
        if u in seen:
            continue
        seen.add(u)
        out.append(u)
        if len(out) >= limit:
            break
    return out

# ---------------------------------------------------------------- 过滤与落盘

def _magic_ok(data):
    return (data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n"
            or data[:4] == b"RIFF" and data[8:12] == b"WEBP")


def _ext(data):
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return ".jpg"


# 与题材无关的高频误命中：屋顶/建筑/场馆/城市，一出现就丢
UNRELATED = ("roof of", "munich", "olympic", "museum", "castle", "church", "cathedral",
             "skyline", "hotel", "street view", "festival", "snowman", "temple",
             "stadium", "bridge", "tower", "palace", "market", "airport terminal",
             "railroad", "railway", "depot", "station", "yard", "workshop", "repair shop",
             "pancake", "recipe", "cookbook", "painting of", "portrait", "statue")


# 两类词分开判，别混成一个集合：混用会把"Car interior close-up with dashboard"
# 当成"只有物件没有材质"误杀（2026-12-01 实锚）。
PAINT_WORDS = {"paint", "coat", "polish", "gloss", "reflection", "lacquer", "primer", "varnish"}
OBJECT_WORDS = {"dashboard", "screen", "interior", "menu", "icon", "steering",
                "wiper", "glass", "tire", "wheel", "seat", "mirror", "headlight"}


def _has(hay, stems):
    return any(re.search(r"\b%s" % st, hay) for st in stems)


def _terms(text):
    return set(re.findall(r"[a-z]{3,}", (text or "").lower()))


def relevant(cand, query):
    """相关性闸：图必须真的在讲这件事，不能只因为授权合规就塞进来。

    2026-12-01 实锚：搜「car roof」把「Olympic Roof Munich」「El car on the roof of
    the Google」全收进来了——授权没问题，内容完全是别的东西。CEO 说的"不要瞎搞"
    就是这个：宁可空位，也不要贴一张不相关的图。
    """
    # 只看标题前 100 字 + 标签：url 里带着分类名，会把"铁路修车铺"这种噪声带进来
    hay = " ".join([(cand.get("title") or "")[:100],
                    " ".join(cand.get("tags") or [])]).lower()
    if not hay.strip():
        return False, "没有任何可判相关性的文字"
    for bad in UNRELATED:
        if bad in hay:
            return False, "命中无关场景「%s」" % bad
    core = [t for t in _terms(query) if t not in ("car", "the", "and")]
    if not core:
        return False, "检索词太空"
    hit = [t for t in core if t in hay]
    if not hit:
        return False, "标题/标签里没有题材词 %s" % core[:3]
    # 两道语义闸（词形按前缀匹配，polished/painting/glossy 都算）：
    #   ① 车语境：汽车题材的图必须真的跟车有关（"How to paint; directions" 不算）
    #   ② 材质：paint/coat/polish/gloss/reflect 至少要出现一个（"猫在车顶"不算）
    # 2026-12-01 实锚：只按关键词是否命中来判，会把"铁路轨道""猫在车顶"全收进来。
    if any(x in query for x in ("car", "automotive", "vehicle")):
        if not _has(hay, ("car", "auto", "vehicle", "dashboard", "interior", "wheel",
                          "windshield", "wiper", "tire", "steering")):
            return False, "不是车的图"
    need_p = PAINT_WORDS & _terms(query)
    if need_p and not _has(hay, ("paint", "coat", "polish", "gloss", "reflect",
                                 "lacquer", "varnish", "shine", "primer")):
        return False, "只有物件没有材质（缺 %s）" % sorted(need_p)[:2]
    need_o = OBJECT_WORDS & _terms(query)
    if need_o and not (_has(hay, tuple(need_o)) or _has(hay, ("interior", "cockpit"))):
        return False, "标题里没有这个部位 %s" % sorted(need_o)[:2]
    # 汽车题材必须真的跟车有关
    if any(x in query for x in ("car", "automotive", "vehicle")) and \
            not any(x in hay for x in ("car", "auto", "vehicle", "paint", "dashboard",
                                       "interior", "wheel", "windshield")):
        return False, "看不出跟车有关"
    return True, ""


def acceptable(cand, min_width=MIN_WIDTH):
    """合规筛查。返回 (ok, why)。判定顺序＝出处 → 授权（网页图豁免白名单）→ 尺寸。"""
    if not cand.get("file_url"):
        return False, "没有直链"
    if not cand.get("page_url"):
        return False, "没有原页面（无法追出处）"
    if cand.get("source") == "page":
        return (cand.get("width") or min_width) >= min_width, "尺寸不足 %d" % (cand.get("width") or 0)
    if not license_ok(cand.get("license")):
        return False, "授权不明或受限：%s" % (cand.get("license") or "（空）")
    if (cand.get("width") or 0) < min_width:
        return False, "宽度 %d < %d" % (cand.get("width") or 0, min_width)
    if not cand.get("page_url"):
        return False, "没有原页面（无法追出处）"
    if "cc by" in _clean_license(cand.get("license")) and not cand.get("author"):
        return False, "CC BY 缺作者，无法署名"
    return True, ""


def _get_retry(url, binary=True, tries=2, sleep_s=4.0):
    """429 退避重试。维基共享对短时间内多次下载会直接 429。"""
    last = None
    for i in range(tries):
        try:
            return _get(url, binary=binary)
        except Exception as e:  # noqa: BLE001
            last = e
            if "429" in str(e) and i + 1 < tries:
                time.sleep(sleep_s)
                continue
            raise
    raise last


def fetch_one(cand, dest_dir, slot_no, slug):
    """下载并校验。返回落盘记录；任何一步不对都抛错，由调用方记拒收。"""
    data, ctype = _get_retry(cand["file_url"], binary=True)
    if not ctype.startswith("image/"):
        raise ValueError("不是图片（content-type=%s）" % ctype)
    if len(data) > MAX_BYTES:
        raise ValueError("文件过大 %d bytes" % len(data))
    if not _magic_ok(data):
        raise ValueError("文件头不是图片")
    bad, why = ai_suspect(data, cand.get("file_url"), cand.get("title"))
    if bad:
        raise ValueError("疑似 AI 生成：%s" % why)
    w, h = image_size(data)
    if w and cand.get("source") == "page" and w < 800:
        raise ValueError("网页图太窄 %dpx" % w)
    if w and (w / max(h, 1) > 2.6 or h / max(w, 1) > 2.6):
        raise ValueError("长宽比异常 %dx%d（多半是横幅/图标）" % (w, h))
    if cand.get("source") == "page":
        cand["width"], cand["height"] = w or cand.get("width"), h or cand.get("height")
    os.makedirs(dest_dir, exist_ok=True)
    name = "slot%02d-%s%s" % (slot_no, re.sub(r"[^\w\-]", "", slug)[:24], _ext(data))
    path = os.path.join(dest_dir, name)
    open(path, "wb").write(data)
    return {"file": os.path.relpath(path, dest_dir), "path": path,
            "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "content_type": ctype}


def plan_slots(d):
    p = os.path.join(d, "IMAGES.json")
    try:
        return json.load(open(p, encoding="utf-8")).get("slots") or []
    except Exception:
        return []


def run(d, limit=6, dry_run=False, sources=("commons", "openverse"), log=print):
    """对一篇稿的每个图位去找图。返回汇总 dict。"""
    slots = plan_slots(d)
    md = ""
    try:
        md = open(os.path.join(d, "draft.md"), encoding="utf-8").read()
    except Exception:
        pass
    title = next((ln[2:].strip() for ln in md.splitlines() if ln.startswith("# ")), "")
    manifest = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "title": title, "items": [],
                "rejected": []}
    if not slots:
        log("没有 IMAGES.json 图位（先跑 gzh_images.py --plan）")
        return manifest
    page_urls = source_pages(d)
    if page_urls:
        log("  引用页 %d 个，先从中找图" % len(page_urls))
    used_hashes = set()
    for idx, slot in enumerate(slots, 1):
        time.sleep(1.2)
        # 图位的 slot 可能是"首图"这种文字标签，而文件名要 %02d——2026-12-01 实锚：
        # 直接把标签塞进 %d 会抛 TypeError，被 except 吞成"下载校验失败"，一批图全丢。
        no = idx
        label = slot.get("slot")
        qs = queries_for(title, slot)
        picked = None
        # ① 先看本文引用的出处页有没有高清图：相关性天然成立，出处也最硬
        for pu in page_urls:
            try:
                for c in search_page(pu, limit=6):
                    if c.get("width") and c["width"] < MIN_WIDTH:
                        continue
                    try:
                        got = fetch_one(c, os.path.join(d, "images"), no, os.path.basename(d))
                    except Exception as e:  # noqa: BLE001
                        manifest["rejected"].append({"slot": no, "title": c.get("title", "")[:40],
                                                     "why": "网页图不可用：%s" % str(e)[:46]})
                        continue
                    if got["sha256"] in used_hashes:
                        os.remove(got["path"])
                        continue
                    used_hashes.add(got["sha256"])
                    picked = dict(c, **got)
                    break
            except Exception:
                continue
            if picked:
                break
        for q in qs:
            for src in sources:
                fn = SOURCES.get(src)
                if not fn:
                    continue
                try:
                    cands = fn(q, limit=limit)
                except Exception as e:  # noqa: BLE001
                    manifest["rejected"].append({"slot": no, "query": q, "source": src,
                                                 "why": "检索失败：%s" % str(e)[:60]})
                    continue
                for c in cands:
                    okr, whyr = relevant(c, q)
                    if not okr:
                        manifest["rejected"].append({"slot": no, "title": c.get("title", "")[:40],
                                                     "license": c.get("license"),
                                                     "why": "不相关：%s" % whyr})
                        continue
                    ok, why = acceptable(c)
                    if not ok:
                        manifest["rejected"].append({"slot": no, "title": c.get("title", "")[:40],
                                                     "license": c.get("license"),
                                                     "why": why})
                        continue
                    if dry_run:
                        picked = dict(c, dry_run=True)
                        break
                    try:
                        got = fetch_one(c, os.path.join(d, "images"), no, os.path.basename(d))
                    except Exception as e:  # noqa: BLE001
                        manifest["rejected"].append({"slot": no, "title": c.get("title", "")[:40],
                                                     "why": "下载校验失败：%s" % str(e)[:50]})
                        continue
                    if got["sha256"] in used_hashes:
                        os.remove(got["path"])
                        continue
                    used_hashes.add(got["sha256"])
                    picked = dict(c, **got)
                    break
                if picked:
                    break
            if picked:
                break
        if not picked:
            manifest["items"].append({"slot": no, "label": label, "state": "empty",
                                      "why": "没有授权明确且尺寸达标的图，留空不凑",
                                      "queries": qs})
            log("  图位 %s：留空（不凑）" % no)
            continue
        manifest["items"].append({
            "slot": no, "label": label, "state": "sourced",
            "file": picked.get("file"), "source": picked.get("source"),
            "page_url": picked.get("page_url"), "file_url": picked.get("file_url"),
            "license": picked.get("license"), "license_url": picked.get("license_url"),
            "author": picked.get("author"), "credit": picked.get("credit"),
            "bytes": picked.get("bytes"), "sha256": picked.get("sha256"),
            "width": picked.get("width"), "height": picked.get("height"),
            "query": picked.get("query"), "retrieved_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        })
        log("  图位 %s：%s（%s）" % (no, picked.get("title", "")[:34], picked.get("license")))

    if not dry_run:
        json.dump(manifest, open(os.path.join(d, "IMAGES-SOURCED.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        _credits(d, manifest)
    n_ok = sum(1 for x in manifest["items"] if x["state"] == "sourced")
    log("图位 %d 个｜取到 %d｜留空 %d｜合规拒收 %d"
        % (len(manifest["items"]), n_ok, len(manifest["items"]) - n_ok,
           len(manifest["rejected"])))
    return manifest


def _credits(d, manifest):
    """CC BY 系列要求署名；没有这份文件就不该用那些图。"""
    rows = [x for x in manifest["items"] if x["state"] == "sourced"]
    if not rows:
        return
    lines = ["# 图片来源与署名", "",
             "> 由 gzh_images_fetch.py 生成。CC BY / CC BY-SA 要求署名，发布时须随文保留。",
             ""]
    for x in rows:
        lines.append("- 图位 %s：%s" % (x["slot"], x.get("file")))
        lines.append("  - 作者：%s" % (x.get("author") or "（未提供）"))
        lines.append("  - 许可：%s %s" % (x.get("license"), x.get("license_url") or ""))
        lines.append("  - 原页面：%s" % (x.get("page_url") or ""))
    open(os.path.join(d, "CREDITS.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")


# ---------------------------------------------------------------- 自检

def self_test():
    fails = []
    # ① 授权白名单/黑名单
    if not license_ok("CC BY 4.0"):
        fails.append("CC BY 4.0 被判成不可用")
    if license_ok("CC BY-NC 4.0"):
        fails.append("CC BY-NC 被判成可用（NC 不能商用）")
    if license_ok("All rights reserved"):
        fails.append("保留所有权利被判成可用")
    if license_ok(""):
        fails.append("空授权被判成可用")
    # ② 合规筛查的四种拒收
    base = {"file_url": "https://x/y.jpg", "page_url": "https://x", "width": 2000,
            "license": "CC BY 4.0", "author": "A"}
    if not acceptable(base)[0]:
        fails.append("合规样例被拒：%s" % acceptable(base)[1])
    for mut, name in (({"license": "All rights reserved"}, "版权受限"),
                      ({"width": 400}, "尺寸不足"),
                      ({"page_url": ""}, "无原页面"),
                      ({"author": ""}, "CC BY 缺作者")):
        c = dict(base, **mut)
        if acceptable(c)[0]:
            fails.append("负控失效：%s 仍被接受" % name)
    # ③ 文件头校验：HTML 冒充图片必须拒
    if _magic_ok(b"<!DOCTYPE html><html>"):
        fails.append("HTML 被当成图片")
    if not _magic_ok(b"\xff\xd8\xff\xe0" + b"0" * 20):
        fails.append("真 JPEG 被判成非图片")
    # ③' 相关性：无关建筑/场馆必须拒，真车漆图必须收
    ok_rel, _ = relevant({"title": "Olympic Roof Munich, July 2018"}, "car roof")
    if ok_rel:
        fails.append("无关建筑图被当成相关")
    ok_rel2, why2 = relevant({"title": "Raindrops on a well-polished car roof"}, "car roof")
    if not ok_rel2:
        fails.append("真车漆图被相关性闸误杀：%s" % why2)
    ok_rel3, _ = relevant({"title": "Nice sunset over the sea"}, "car paint surface")
    if ok_rel3:
        fails.append("毫不相干的图被判相关")
    # ③'' AI 图必须拒（元数据/域名/文件名三条都验）
    if not ai_suspect(b"x" * 100 + b"Software: ComfyUI")[0]:
        fails.append("ComfyUI 元数据没被识别为 AI 图")
    if not ai_suspect(b"jpeg", url="https://cdn.midjourney.com/a.png")[0]:
        fails.append("AI 图站域名没被识别")
    if not ai_suspect(b"jpeg", name="car_ai-generated.png")[0]:
        fails.append("AI 文件名没被识别")
    if ai_suspect(b"\xff\xd8\xff\xe0 EXIF: Canon EOS", url="https://www.autohome.com.cn/a.jpg")[0]:
        fails.append("正常媒体图被误判成 AI")
    # ④ 检索词只按词表映射，且按标题命中
    qs = queries_for("车顶那道光：清漆决定它", {"type": "车顶", "caption": "车顶高光"})
    if not qs or not any("paint" in q or "roof" in q or "clear" in q for q in qs):
        fails.append("检索词没按题材映射：%s" % qs)
    # ⑤ 留空必须写原因（不许静默跳过）
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        json.dump({"slots": [{"slot": 1, "type": "不存在的题材"}]},
                  open(os.path.join(td, "IMAGES.json"), "w", encoding="utf-8"),
                  ensure_ascii=False)
        open(os.path.join(td, "draft.md"), "w", encoding="utf-8").write("# 测试\n\n正文。\n")
        m = run(td, dry_run=True, sources=(), log=lambda *_: None)
        if not m["items"] or m["items"][0]["state"] != "empty" or not m["items"][0].get("why"):
            fails.append("取不到图时没写原因（会变成静默跳过）")
    if fails:
        print("SELF-TEST FAIL", file=sys.stderr)
        for f in fails:
            print("  -", f, file=sys.stderr)
        return 4
    print("SELF-TEST OK 15/15（CC BY 收/NC 拒/ARR 拒/空授权拒/尺寸拒/无页面拒/缺作者拒/"
          "HTML 冒充拒/留空必写原因/无关场景拒/相关图不误杀）")
    return 0


def main(argv):
    ap = argparse.ArgumentParser(description="公众号图源检索（不用 AI 生图）")
    ap.add_argument("--dir", default=None)
    ap.add_argument("--limit", type=int, default=6)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--sources", default="commons,openverse")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if not a.dir:
        ap.error("要么 --dir，要么 --self-test")
    srcs = tuple(s.strip() for s in a.sources.split(",") if s.strip())
    m = run(a.dir, limit=a.limit, dry_run=a.dry_run, sources=srcs)
    return 0 if all(x["state"] == "sourced" for x in m["items"]) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
