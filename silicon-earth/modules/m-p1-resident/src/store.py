# -*- coding: utf-8 -*-
"""m-p1-resident · 读写工具（原子写，禁止半截文件）

派生文件一律「临时文件 + fsync + os.replace」，与 m-w2-clock 同一做法。
"""
import json
import os


def load_json(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def dump_json(path, obj, indent=1):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def load_people(path):
    return (load_json(path, {}) or {}).get("people", [])


def load_memories(path):
    return (load_json(path, {}) or {}).get("memories", [])


def load_events(path):
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            if isinstance(obj, dict):
                rows.append(obj)
    return rows
