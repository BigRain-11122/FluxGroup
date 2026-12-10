# -*- coding: utf-8 -*-
"""lint_shot_text.py — D2 分镜词面闸：把 CEO 反复提过的禁区做成可跑的 lint。

三类黑名单：
  PERFORM  表演字面化（呼吸/叹气/胸腔/嘴唇动作）        —— 11-08 令
  GAZE     单人镜直视镜头（模型先验，必出呆脸）          —— 10-09 令 + J-24
  ERA      时代/文明错位（中国风材质、现代数码件）        —— 10-08/10-22 令

Usage: python subsidiaries/cph4/tools/selfsubsidiaries/media/lint_shot_text.py --glob "subsidiaries/cph4/fleet/mv-album-001-jay/v3-burn/*.json"
Exit code 1 if any hit (so it can be a gate).
"""
import argparse, glob, io, json, os, re, sys

BANS = {
    "PERFORM": [r"\bsigh(s|ing)?\b", r"\bexhale(s|d)?\b", r"chest (rise|fall)s?",
                r"lips? (part|open|close|press)", r"\bpant(s|ing)?\b",
                r"呼吸", r"叹气", r"喘", r"胸腔起伏", r"嘴唇微?[张合]", r"吸气"],
    # environment verbs that are explicitly allowed (light/flame/smoke "breathes")
    "PERFORM_BODY": [r"\bhis breath", r"\bher breath", r"breath(e|es|ing) (in|out|through)",
                     r"(his|her) chest"],
    "GAZE": [r"look(s|ing)? (straight )?(into|at) the (camera|lens)", r"direct(ly)? (at|into) (the )?camera",
             r"eye contact with (the )?(viewer|camera)", r"直视镜?头", r"看镜?头"],
    "ERA": [r"\bink wash\b", r"\brice paper\b", r"\bsilk scroll\b", r"\bscholar'?s seal\b",
            r"\bwater ?colour landscape\b", r"\bhanfu\b", r"\bqipao\b",
            r"水墨", r"宣纸", r"织锦", r"长卷", r"印章", r"汉服", r"旗袍",
            r"\biPad\b", r"\bsmartphone\b", r"\btablet computer\b", r"平板电脑", r"手机"],
}


ENV_OK = re.compile(r"(light|flame|lamp|beam|smoke|curtain|dust|candle|fire|glow|ember)[^.]{0,20}"
                    r"breath(e|es|ing)", re.IGNORECASE)


def scan_text(txt):
    hits = []
    low = txt.lower()
    for cat, pats in BANS.items():
        for p in pats:
            if re.search(p, low, re.IGNORECASE):
                hits.append((cat, p))
    # legal: environment 'breathes' — drop those positives
    if hits and all(h[0].startswith("PERFORM") for h in hits) and ENV_OK.search(txt):
        if not re.search(r"\b(his|her) breath|exhale|sigh|pant|chest (rise|fall)", low):
            hits = []
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--glob", default="subsidiaries/cph4/fleet/mv-album-001-jay/v3-burn/*.json")
    ap.add_argument("--root", default=r"K:\Fluxgroup\FluxGroup")
    a = ap.parse_args()
    files = glob.glob(os.path.join(a.root, a.glob))
    total, bad = 0, 0
    for f in files:
        try:
            data = json.load(io.open(f, encoding="utf-8"))
        except Exception:
            continue
        if isinstance(data, list):
            units = data
        elif isinstance(data, dict):
            units = data.get("units", [])
        else:
            units = []
        for u in units if isinstance(units, list) else []:
            if not isinstance(u, dict):
                continue
            for key in ("i2v_prompt", "prompt", "kf"):
                txt = u.get(key)
                if not isinstance(txt, str):
                    continue
                total += 1
                hits = scan_text(txt)
                if hits:
                    bad += 1
                    print("%-28s %-10s %s" % (u.get("id", "?"), key, hits[:3]))
    print("\nchecked %d text fields, %d hits" % (total, bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
