#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""model_names.py — 已删模型名的统一逃生口。

为什么（2026-11-30 实锚）：小模型下线（qwen3.5:4b-mlx / 2b / 9b-mlx / glm4 / 0.5b 全删）后，
约 40 个活工具里还写着这些名字当默认值。后果分三档：
  · 默认值档（os.environ.get(...) or "qwen3.5:4b-mlx"）——策略读不到时才会踩，平时不出声；
  · 车道/清单档（LANES、UNLOAD_MODELS、KEEP、PRIMARY）——平时就在用，直接失效：
    出稿链每轮 0 秒返回空、该卸的模型没卸、该守的记忆档没守；
  · 机队级配置档（STATIONS / AI-ENV-SPEC / MAC-MODEL-ALLOCATION）——写的是别的机器的档位，
    **不许照本机删改**（2026-11-30 已有过误改机队配置的教训）。

本模块只做一件事：把"这台机器上现在有什么"变成一个可查询的事实，
让工具不再靠写死的名字猜。查不到就回退到策略里的 resident，绝不猜大的。
"""
from __future__ import annotations

import json
import os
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
POLICY = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "LOCAL-MODEL-POLICY.json")
BASE = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")


def installed(timeout=3):
    """本机 Ollama 实装模型名（去掉 embedding）。查不到返回空 tuple，不抛。"""
    try:
        with urllib.request.urlopen(BASE + "/api/tags", timeout=timeout) as r:
            d = json.loads(r.read().decode() or "{}")
        return tuple(m["name"] for m in d.get("models", [])
                     if "embedding" not in m["name"] and "bge" not in m["name"].lower())
    except Exception:
        return ()


def policy_duties():
    """LOCAL-MODEL-POLICY.duties 里声明过的模型名（去重，保序）。"""
    try:
        with open(POLICY, encoding="utf-8-sig") as f:
            duties = json.load(f).get("duties") or {}
    except Exception:
        return ()
    out = []
    for v in duties.values():
        if isinstance(v, dict):
            m = v.get("model") or ""
            if m and m not in out:
                out.append(m)
    return tuple(out)


def resident(default="gemma4:12b"):
    """现役常驻档。策略优先，其次看实装里最小的那个，最后才用 default。"""
    names = policy_duties()
    if names:
        return names[0] if len(names) == 1 else _resident_from_policy() or names[0]
    have = installed()
    return have[0] if have else default


def _resident_from_policy():
    try:
        with open(POLICY, encoding="utf-8-sig") as f:
            d = json.load(f)
        return ((d.get("duties") or {}).get("resident") or {}).get("model") or ""
    except Exception:
        return ""


def unloadable():
    """可能占内存、需要被卸掉的模型：以实装为准（策略里的档位可能还没下载，卸它没意义）。"""
    have = installed()
    if have:
        return have
    return tuple(m for m in policy_duties() if "embedding" not in m and "bge" not in m.lower())


if __name__ == "__main__":
    print(json.dumps({"installed": installed(), "policy_duties": policy_duties(),
                      "resident": resident(), "unloadable": unloadable()},
                     ensure_ascii=False, indent=1))
