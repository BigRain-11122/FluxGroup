# -*- coding: utf-8 -*-
"""local_only_guard.py — MV 线「只用本地算力与本地模型」的机械守卫。

扫描 MV 产线的脚本与清单，抓出任何云端痕迹：
  1) 非本机 URL（http/https，且 host 不是 127.0.0.1/localhost）
  2) 云端厂商/模型关键字（tjgenerators / volces / seedance / kling / runway / midjourney / openai / replicate ...）
  3) 云端 SDK 导入（如 dashscope / boto3 / openai）

用法：python subsidiaries/cph4/tools/selfsubsidiaries/media/local_only_guard.py [--root <repo>] [--json out.json]
退出码：0=全本地；1=发现云端痕迹（可当闸用）
"""
import argparse, io, json, os, re, sys

SCAN_DIRS = [
    ("subsidiaries/cph4/fleet/mv-album-001-jay", (".py", ".cmd", ".bat")),
    ("subsidiaries/cph4/fleet/mv-album-001-jay/v3-burn", (".json", ".py")),
    ("subsidiaries/cph4/fleet/mv-album-001-jay/local-i2v", (".json", ".py")),
    ("subsidiaries/cph4/tools/selfmedia", (".py",)),
    ("subsidiaries/cph4/fleet/mv0001-handover", (".py",)),
]

CLOUD_HOSTS = re.compile(r"https?://([a-zA-Z0-9\.\-]+)", re.IGNORECASE)
LOCAL_HOSTS = {"127.0.0.1", "localhost", "0.0.0.0", "::1"}
CLOUD_WORDS = [
    "tjgenerators", "api.tj", "tuanjie-ai-prd", "volces.com", "dashscope", "aliyuncs",
    "seedance", "doubao-seedance", "kling", "klingai", "runwayml", "lumalabs", "pika.art",
    "midjourney", "openai.com", "api.openai", "replicate.com", "stability.ai",
    "generators.tuanjie", "cloud.tuanjie",
]

# weights / code acquisition is allowed (local compute still runs the model)
ALLOW_HOSTS = ("github.com", "githubusercontent.com", "codeload.github.com", "api.github.com",
               "hf-mirror.com", "huggingface.co", "modelscope.cn", "gh-proxy.com",
               "objects.githubusercontent.com", "raw.githubusercontent.com")
# 已知的合法例外（不是云端推理）：数据抓取/词表/守卫自身
ALLOW_CASES = {
    "lyrics_fetch_163.py": ("DATA", "抓歌词元数据（163/QQ 音乐），不参与画面生成"),
    "local_only_guard.py": ("SELF", "守卫自身的黑名单常量"),
    "bmc_addon_r952.py": ("VOCAB", "历史脚本里的模型名词表，不发起调用"),
    "prompt_lexicon.py": ("VOCAB", "提示词词表含多模型名称，用于兼容性描述"),
}

CLOUD_IMPORTS = ["import dashscope", "import boto3", "from openai", "import openai", "import replicate"]


def scan_file(path):
    hits = []
    try:
        txt = io.open(path, encoding="utf-8", errors="replace").read()
    except Exception:
        return hits
    for m in CLOUD_HOSTS.finditer(txt):
        host = m.group(1).lower()
        if host in LOCAL_HOSTS or host.startswith("127."):
            continue
        if re.match(r"^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.)", host):
            continue          # LAN / tailnet fleet node — still local compute
        if any(host == h or host.endswith("." + h) for h in ALLOW_HOSTS):
            continue          # model/code download mirror — allowed
        hits.append(("URL", m.group(0)[:80]))
    low = txt.lower()
    for w in CLOUD_WORDS:
        if w in low:
            # allow the word inside an explicit "forbidden/禁" note
            for line in txt.splitlines():
                if w in line.lower() and not any(k in line for k in ("禁", "forbidden", "banned", "no cloud", "本地")):
                    hits.append(("WORD", w))
                    break
    for imp in CLOUD_IMPORTS:
        if imp in low:
            hits.append(("IMPORT", imp))
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=r"K:\Fluxgroup\FluxGroup")
    ap.add_argument("--json", default="")
    a = ap.parse_args()

    total, bad, allowed = 0, {}, {}
    for rel, exts in SCAN_DIRS:
        base = os.path.join(a.root, rel.replace("/", os.sep))
        if not os.path.isdir(base):
            continue
        for dp, dn, fn in os.walk(base):
            if ".git" in dp or "_archive" in dp or "quarantine" in dp:
                continue
            for f in fn:
                if not f.endswith(exts):
                    continue
                p = os.path.join(dp, f)
                total += 1
                hits = scan_file(p)
                if not hits:
                    continue
                allow = next((v for k, v in ALLOW_CASES.items() if k in os.path.basename(p)), None)
                if allow:
                    allowed[os.path.relpath(p, a.root)] = (allow[0], allow[1], hits[:3])
                    continue
                bad[os.path.relpath(p, a.root)] = hits[:6]

    print("scanned %d files, %d with cloud traces" % (total, len(bad)))
    for p, hs in list(bad.items())[:20]:
        print("  %-70s %s" % (p[-70:], hs))
    if a.json:
        os.makedirs(os.path.dirname(os.path.abspath(a.json)), exist_ok=True)
        io.open(a.json, "w", encoding="utf-8").write(json.dumps(
            {"files": total, "violations": bad}, ensure_ascii=False, indent=1))
    if allowed:
        print("\nallowed (non-inference):")
        for p, (cat, why, hs) in allowed.items():
            print("  %-58s [%s] %s" % (p[-58:], cat, why))
    print("\nVERDICT:", "LOCAL-ONLY PASS" if not bad else "CLOUD TRACE FOUND")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
