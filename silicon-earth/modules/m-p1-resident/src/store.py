# -*- coding: utf-8 -*-
"""m-p1-resident · 读写工具（原子写，禁止半截文件）

派生文件一律「临时文件 + fsync + os.replace」，与 m-w2-clock 同一做法。
"""
import json
import os
import tempfile
import time


def load_json(path, default=None, tries=200, delay=0.02):
    """读。Windows 上写入瞬间可能短暂占用文件：重试而不是报错。"""
    if not os.path.exists(path):
        return default
    last = None
    for _ in range(tries):
        try:
            with open(path, encoding="utf-8-sig") as f:
                return json.load(f)
        except (PermissionError, FileNotFoundError) as e:
            last = e
            time.sleep(delay)
    raise last


def _replace_with_retry(src, dst, tries=200, delay=0.02):
    """Windows 上读者短暂占用目标文件时，os.replace 会抛 WinError 5；重试到读者放手。"""
    last = None
    for _ in range(tries):
        try:
            os.replace(src, dst)
            return
        except PermissionError as e:  # WinError 5
            last = e
            time.sleep(delay)
    raise last


def dump_json(path, obj, indent=1):
    """原子写。临时名用 mkstemp：同进程多线程、多进程并发都不会踩同一个 .tmp。"""
    d = os.path.dirname(path)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=os.path.basename(path) + ".", suffix=".tmp", dir=d)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=indent)
            f.flush()
            os.fsync(f.fileno())
        _replace_with_retry(tmp, path)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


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
