# -*- coding: utf-8 -*-
"""cangku_radar.py — 自媒体域仓库雷达（匿名 GitHub Search API）。

口径：subsidiaries/media/cangku/RADAR.md（承继 FluxGroup/subsidiaries/cph4/fleet/github-radar.md）。
产出：subsidiaries/media/cangku/inbox/radar-YYYYMMDD-HHMM.json + subsidiaries/media/cangku/logs/radar-YYYYMMDD.log

用法：
  python subsidiaries/cph4/tools/cangku_radar.py                # 7 组全扫
  python subsidiaries/cph4/tools/cangku_radar.py --days 7       # 只看近 7 天新仓（created 过滤）
  python subsidiaries/cph4/tools/cangku_radar.py --out-dir K:\\Fluxgroup\\cangku
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta

if sys.stdout:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = r"K:\Fluxgroup"
CANGKU = os.path.join(ROOT, "FluxGroup", "subsidiaries", "media", "cangku")
INDEX = os.path.join(CANGKU, "INDEX.json")
INBOX = os.path.join(CANGKU, "inbox")
LOGS = os.path.join(CANGKU, "logs")

UA = {"User-Agent": "flux-cangku-radar/1.0", "Accept": "application/vnd.github+json"}

# 七组检索式（pushed 日期运行时替换为 today-N）
QUERIES = [
    ("video-gen", "video generation stars:>800 pushed:>{d30}"),
    ("comfyui", "comfyui stars:>200 pushed:>{d20}"),
    ("face-lipsync", "face swap OR lip sync OR talking head stars:>500 pushed:>{d30}"),
    ("upscale", "upscale OR super resolution video stars:>300 pushed:>{d30}"),
    ("lora-train", "lora training stars:>300 pushed:>{d30}"),
    ("subtitle-tts", "subtitle OR asr OR tts stars:>1000 pushed:>{d20}"),
    ("editor", "video editor OR ffmpeg pipeline stars:>500 pushed:>{d30}"),
]

FIT_WORDS = ("mv", "kf", "i2v", "lora", "subtitle", "upscale", "comfy", "video", "face", "lip")

# 合规红线（RADAR.md §六）：命中即判负，不进 shortlist/watch
REJECT_WORDS = ("nsfw", "uncensored", "uncensor", "jailbreak", "porn", "nude",
                "remove-ai-watermark", "remove watermark", "去水印", "去ai水印")


def d(days):
    return (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")


def norm_url(u):
    if not u:
        return ""
    u = u.lower().strip()
    u = re.sub(r"^https?://", "", u)
    u = re.sub(r"\.git$", "", u)
    u = re.sub(r"^gh-proxy\.com/", "", u)
    u = re.sub(r"^ghfast\.top/", "", u)
    return u


def load_known():
    known = set()
    names = set()
    try:
        data = json.load(open(INDEX, encoding="utf-8"))
        for e in data.get("entries", []):
            if e.get("url"):
                known.add(norm_url(e["url"]))
            names.add(e.get("name", "").lower())
    except Exception:
        pass
    # 近 14 天 inbox
    if os.path.isdir(INBOX):
        cutoff = time.time() - 14 * 86400
        for f in os.listdir(INBOX):
            p = os.path.join(INBOX, f)
            if not f.endswith(".json") or os.path.getmtime(p) < cutoff:
                continue
            try:
                data = json.load(open(p, encoding="utf-8"))
                for it in data.get("shortlist", []) + data.get("watch", []):
                    known.add(norm_url(it.get("url", "")))
                    names.add(it.get("full_name", "").lower())
            except Exception:
                pass
    return known, names


def score(it, lic):
    stars = it.get("stargazers_count", 0) or 0
    s = min(stars / 5000.0, 1.0) * 40
    pushed = it.get("pushed_at", "") or ""
    if pushed:
        try:
            age = (datetime.now() - datetime.strptime(pushed[:10], "%Y-%m-%d")).days
            s += 20 if age <= 30 else (10 if age <= 90 else 0)
        except Exception:
            pass
    if lic in ("MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC"):
        s += 20
    elif lic:
        s += 5
    desc = (it.get("description") or "").lower()
    name = (it.get("full_name") or "").lower()
    if any(w in desc or w in name for w in FIT_WORDS):
        s += 20
    return round(s, 1)


def fetch(url, tries=2):
    for i in range(tries + 1):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            if i >= tries:
                raise
            time.sleep(3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=CANGKU)
    ap.add_argument("--days", type=int, default=0, help=">0 时加 created:> 过滤")
    ap.add_argument("--max-per-query", type=int, default=20)
    args = ap.parse_args()

    out_inbox = os.path.join(args.out_dir, "inbox")
    out_logs = os.path.join(args.out_dir, "logs")
    os.makedirs(out_inbox, exist_ok=True)
    os.makedirs(out_logs, exist_ok=True)

    known, known_names = load_known()
    now = datetime.now()
    tag = now.strftime("%Y%m%d-%H%M")
    log_lines = ["# cangku radar %s" % now.isoformat(timespec="seconds")]

    shortlist, watch = [], []
    rejected = []
    counts = {"total": 0, "new": 0, "dup": 0, "rejected": 0}
    qstats = []

    for label, tpl in QUERIES:
        q = tpl.format(d30=d(30), d20=d(20))
        if args.days:
            q += " created:>%s" % d(args.days)
        url = ("https://api.github.com/search/repositories?q="
               + urllib.parse.quote(q) + "&sort=stars&order=desc&per_page=%d" % args.max_per_query)
        try:
            data = fetch(url)
            items = data.get("items", [])
        except Exception as e:
            log_lines.append("%s\tERR\t%s" % (label, e))
            qstats.append({"q": label, "hits": 0, "error": str(e)})
            time.sleep(6)
            continue

        n_new = 0
        for it in items:
            counts["total"] += 1
            full = it.get("full_name", "")
            key = norm_url(it.get("html_url", ""))
            if key in known or full.lower() in known_names:
                counts["dup"] += 1
                continue
            counts["new"] += 1
            n_new += 1
            lic = ((it.get("license") or {}).get("spdx_id") or "").strip()
            blob = (full + " " + (it.get("description") or "")).lower()
            if any(w in blob for w in REJECT_WORDS):
                counts["rejected"] += 1
                rejected.append({"full_name": full, "url": it.get("html_url", ""),
                                 "reason": "compliance-redline"})
                known.add(key)
                known_names.add(full.lower())
                continue
            rec = {
                "full_name": full,
                "url": it.get("html_url", ""),
                "stars": it.get("stargazers_count", 0),
                "pushed_at": (it.get("pushed_at") or "")[:10],
                "license": lic,
                "desc": (it.get("description") or "")[:160],
                "score": score(it, lic),
                "query": label,
            }
            if rec["score"] >= 70:
                shortlist.append(rec)
            elif rec["score"] >= 50:
                watch.append(rec)
            known.add(key)
            known_names.add(full.lower())

        qstats.append({"q": label, "hits": len(items), "new": n_new})
        log_lines.append("%s\t%d hits\t%d new" % (label, len(items), n_new))
        time.sleep(6)  # 匿名 10 req/min 节流

    shortlist.sort(key=lambda x: -x["score"])
    watch.sort(key=lambda x: -x["score"])
    out = {
        "scanned_at": now.isoformat(timespec="seconds"),
        "days": args.days,
        "queries": qstats,
        "shortlist": shortlist,
        "watch": watch,
        "rejected": rejected,
        "counts": counts,
    }
    p = os.path.join(out_inbox, "radar-%s.json" % tag)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    log_lines.append("---- total=%d new=%d dup=%d rejected=%d shortlist=%d watch=%d"
                     % (counts["total"], counts["new"], counts["dup"],
                        counts["rejected"], len(shortlist), len(watch)))
    with open(os.path.join(out_logs, "radar-%s.log" % now.strftime("%Y%m%d")), "a", encoding="utf-8") as f:
        f.write("\n".join(log_lines) + "\n")

    print(json.dumps({"out": p, "shortlist": len(shortlist), "watch": len(watch),
                      "rejected": len(rejected), "counts": counts}, ensure_ascii=False))


if __name__ == "__main__":
    main()
