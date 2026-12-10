# -*- coding: utf-8 -*-
"""把 ASSET-PROMPTS 里的中文提示翻成 SDXL 读得懂的英文标签，结果落 PROMPTS-EN-v1.json 缓存。

SDXL 的 CLIP 基本读不懂中文，直接用中文提示出图会跑题（实测把道具画成街景）。
本机有 ollama 时用它做转换；没有就直接跳过，调用方回落中文原文。

用法：
  python subsidiaries/cph4/tools/fleet/prompt_en.py            # 补齐缓存里缺的条目
  python subsidiaries/cph4/tools/fleet/prompt_en.py --force    # 全部重翻
Exit: 0 全部有英文；3 有缺口（ollama 不可达等）
"""
import argparse
import json
import os
import sys
import time
import urllib.request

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
SPEC = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "asset-lib-v1", "ASSET-PROMPTS-v1.json")
CACHE = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "asset-lib-v1", "PROMPTS-EN-v1.json")
OLLAMA = "http://127.0.0.1:11434"
MODEL = "qwen3.5:4b-q4_K_M"
VISUAL = ("props", "scenes", "motions", "transitions", "characters", "styles", "typography")

INSTR = (
    "Translate the Chinese asset brief into ONE English Stable Diffusion prompt. "
    "Output ONLY comma-separated visual tags, max 45 words, no explanation, no quotes, no numbering. "
    "Keep the main object as the hero; camera framing and art style must survive the translation.\n"
    "subject: %(subject)s\ncomposition: %(composition)s\nstyle: %(style)s"
)

# 要走透明底的可视条目必须是孤立物件；brief 里常带「霓虹雨夜/背景虚化城市」这类场景词，
# 直接翻会让 SDXL 去画整条街（实测 20 件里一半漂移成街景），这里必须把它们剔掉。
INSTR_ISO = (
    "The Chinese asset brief below describes ONE object for a game asset library. "
    "Write ONE English Stable Diffusion prompt describing ONLY that object: its shape, material, "
    "colors, small details and lighting on the object. "
    "Omit every location, city, street, background, scenery, weather, reflection and person; "
    "do not mention 'neon rain night' or any scene context, even if the brief does. "
    "Output ONLY comma-separated visual tags, max 40 words, no explanation, no quotes.\n"
    "subject: %(subject)s\ncomposition: %(composition)s\nstyle: %(style)s"
)

ISO_CLASSES = ("props", "characters")


CHARS = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "asset-lib-v1", "CHARACTERS-V1.json")
CHARS_EN = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "asset-lib-v1", "CHARACTERS-EN-v1.json")
FEELDS = ("region", "role", "build", "face", "skin", "hair", "outfit", "flaw", "avoids")
FIELD_INSTR = (
    "Translate this Chinese character-design note into concise English, for a Stable Diffusion "
    "portrait prompt. Output ONLY the English text, no quotes, no explanation, no Chinese.\n"
    "field: %(field)s\ncontent: %(text)s"
)


def _ask_raw(tpl, **kw):
    body = {"model": MODEL, "prompt": tpl % kw, "stream": False, "think": False,
            "options": {"temperature": 0.2, "num_predict": 220}}
    req = urllib.request.Request(OLLAMA + "/api/generate",
                                 data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=180))
    return " ".join((r.get("response") or "").split())


def translate_chars(force=False):
    """角色库的 build/face/skin/hair/outfit 都是中文，SDXL 读不懂，逐个字段翻成英文。"""
    src = json.load(open(CHARS, encoding="utf-8"))
    cache = {}
    if os.path.exists(CHARS_EN) and not force:
        try:
            cache = json.load(open(CHARS_EN, encoding="utf-8"))
        except Exception:
            cache = {}
    out = cache.setdefault("characters", {})
    for c in src.get("characters") or []:
        cid = c.get("id")
        if cid in out and not force:
            continue
        en = {}
        for f in FEELDS:
            val = c.get(f)
            if not val:
                continue
            if isinstance(val, list):
                val = ", ".join(str(x) for x in val)
            try:
                en[f] = _ask_raw(FIELD_INSTR, field=f, text=val)
            except Exception as e:
                print("[prompt_en] %s.%s FAILED %s" % (cid, f, str(e)[:60]))
        out[cid] = en
        print("[prompt_en] %s -> %s" % (cid, en.get("role", "")[:60]))
    cache["note"] = "CHARACTERS-V1.json 的中文设计字段的英文版；char_plan.py 优先用它组提示词。"
    cache["generated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    json.dump(cache, open(CHARS_EN, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("[prompt_en] chars %d/%d -> %s" % (len(out), len(src.get("characters") or []),
                                             os.path.relpath(CHARS_EN, ROOT)))
    return 0


def ask(item):
    alpha = item.get("alpha") is True or str(item.get("alpha")).lower() == "true"
    tpl = INSTR_ISO if (alpha and item.get("cls") in ISO_CLASSES) else INSTR
    body = {"model": MODEL, "prompt": tpl % {
                "subject": item.get("subject", ""),
                "composition": item.get("composition", ""),
                "style": item.get("style", "")},
            "stream": False, "think": False,
            "options": {"temperature": 0.2, "num_predict": 200}}
    req = urllib.request.Request(OLLAMA + "/api/generate",
                                 data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=180))
    return " ".join((r.get("response") or "").split())


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--cls", default="", help="只重翻某一类, 如 props")
    ap.add_argument("--chars", action="store_true", help="翻译角色设计字段")
    a = ap.parse_args(argv)

    if a.chars:
        return translate_chars(a.force)

    spec = json.load(open(SPEC, encoding="utf-8"))
    items = spec.get("items") or {}
    cache = {}
    if os.path.exists(CACHE) and not a.force:
        try:
            cache = json.load(open(CACHE, encoding="utf-8"))
        except Exception:
            cache = {}
    entries = cache.setdefault("items", {})

    todo = [k for k, v in items.items()
            if v.get("cls") in VISUAL and (a.force or k not in entries)
            and (not a.only or k == a.only) and (not a.cls or v.get("cls") == a.cls)]
    missing = []
    for i, key in enumerate(todo, 1):
        try:
            en = ask(items[key])
        except Exception as e:
            missing.append([key, str(e)[:120]])
            print("[prompt_en] %d/%d %s FAILED %s" % (i, len(todo), key, str(e)[:60]))
            continue
        if not en:
            missing.append([key, "empty"])
            continue
        entries[key] = {"en": en, "model": MODEL,
                        "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
        print("[prompt_en] %d/%d %s -> %s" % (i, len(todo), key, en[:80]))

    cache["note"] = ("中文提示在 SDXL 上会跑题，出图时优先用这里的英文标签；"
                     "缺条目时调用方回落 ASSET-PROMPTS 原文。")
    cache["generated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    json.dump(cache, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    have = sum(1 for k, v in items.items() if v.get("cls") in VISUAL and k in entries)
    want = sum(1 for v in items.values() if v.get("cls") in VISUAL)
    print("[prompt_en] 覆盖 %d/%d -> %s" % (have, want, os.path.relpath(CACHE, ROOT)))
    for m in missing[:5]:
        print("   ! ", m[0], m[1])
    return 0 if have == want else 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
