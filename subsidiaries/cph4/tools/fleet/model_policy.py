#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""model_policy.py - 本地模型名字的唯一来源。

为什么（2026-11-03 实测）：同一个"现役模型"在 6 个工具里各写了一遍
（autowork/digest_agent/brain_service/local_ai_business/local_judge/fleet_lane），
策略文件改了也不会生效——这就是"判据两处定义=修一处等于没修"的同族病。
本模块只做一件事：谁要模型名，都从这里取；取不到就回退到写死值，绝不让工具起不来。

用法：
  from model_policy import resident, duty
  resident()            -> "gemma4:12b"
  duty("deep")          -> "qwen3.5:35b-a3b"
"""
import json
import os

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

FALLBACK = {
    # 2026-11-30 实测校正：原兜底 qwen3:4b-instruct 本机从未安装，deep 的 35b 未下载，
    # 两者一旦被调用必然失败（假绿）。改成实测在位且已定用途的模型。
    "resident": "gemma4:12b",
    "embedding": "qwen3-embedding:0.6b",
    "deep": "gemma4:e4b",
}
_cache = {}


def _load():
    if "policy" in _cache:
        return _cache["policy"]
    try:
        with open(POLICY, encoding="utf-8") as f:
            _cache["policy"] = json.load(f)
    except Exception:
        _cache["policy"] = {}
    return _cache["policy"]


def duty(name, default=None):
    """按策略取某个职责的模型名；缺失则回退。"""
    d = (_load().get("duties") or {}).get(name) or {}
    return d.get("model") or default or FALLBACK.get(name)


def resident():
    return duty("resident") or FALLBACK["resident"]


def embedding():
    return duty("embedding") or FALLBACK["embedding"]


def duty_budget_gb(name):
    d = (_load().get("duties") or {}).get(name) or {}
    try:
        return float(d.get("budget_gb") or 0)
    except Exception:
        return 0.0


def thresholds():
    return _load().get("thresholds") or {}


def accept_upgrade():
    return _load().get("accept_upgrade") or {}
