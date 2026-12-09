# -*- coding: utf-8 -*-
"""
m-b3-archive · 保管：把**已经发生的事**做成一卷，能按名字长期取回

一个卷 = 两件东西，都在 modules/m-b3-archive/data/archive/ 下：
  <name>.jsonl            条目，一行一个 JSON（行序 = 存入顺序）
  <name>.manifest.json    名册：name / created_day / count / sha256 / source

规则：
  · 名字只认小写 ASCII：^[a-z0-9][a-z0-9._-]{2,47}$；中文只做 display_name 放 manifest
  · sha256 覆盖 .jsonl 的原始字节；find 取回时先校验，不一致报 CORRUPT 且不返回内容
  · 同名再存：先把旧的 .jsonl 与 .manifest.json 复制成 .bak，再覆盖（可回退）
  · 只读世界（events.jsonl），只写自己的 data/archive/；不改写任何世界事实

API：
  save(name, items, meta=None, data_dir=None) -> manifest dict
  find(name, data_dir=None) -> {"status": "OK"|"NOT_FOUND"|"AMBIGUOUS"|"CORRUPT", ...}
  list_archives(data_dir=None) -> [{"name","count","sha256","sha8","created_day"}, ...]
  verify(data_dir=None) -> [{"name","status","detail"}, ...]

CLI：
  python modules/m-b3-archive/archive.py save --name week-812-818 --from-events 812 818
  python modules/m-b3-archive/archive.py list
  python modules/m-b3-archive/archive.py find --name week-812-818
  python modules/m-b3-archive/archive.py verify
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
DATA_DIR = os.path.join(HERE, "data", "archive")
EVENTS = os.path.join(ROOT, "modules", "m-w2-clock", "data", "events.jsonl")

NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,47}$")
PREFIX_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,47}$")
SCHEMA = 1


class ArchiveError(Exception):
    """调用方传错了东西（名字非法 / 空集合 / 条目不可序列化）。"""


# ---------------------------------------------------------------- 小工具
def _data_dir(data_dir):
    return data_dir or DATA_DIR


def _paths(name, data_dir=None):
    d = _data_dir(data_dir)
    return (os.path.join(d, name + ".jsonl"),
            os.path.join(d, name + ".manifest.json"))


def _canonical(item):
    """一行一个 JSON：键排序、紧凑分隔、不转义中文。同一份内容永远同一串字节。"""
    if isinstance(item, str):
        # 已经是 JSON 行就按值收；普通文字按 JSON 字符串收（仍是一行合法 JSON）
        try:
            item = json.loads(item)
        except ValueError:
            pass
    try:
        return json.dumps(item, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError) as e:
        raise ArchiveError("条目不可写成 JSON：%s" % e)


def _payload(rows):
    if not rows:
        raise ArchiveError("空集合：没有东西可存")
    return ("\n".join(_canonical(x) for x in rows) + "\n").encode("utf-8")


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _atomic_write(path, blob):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(blob)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _created_day(items, meta):
    if meta:
        d = meta.get("created_day")
        if isinstance(d, int) and not isinstance(d, bool):
            return d
    days = [x.get("day") for x in items
            if isinstance(x, dict) and isinstance(x.get("day"), int)
            and not isinstance(x.get("day"), bool)]
    return max(days) if days else 0


def _check_name(name):
    if not isinstance(name, str) or not NAME_RE.match(name):
        raise ArchiveError(
            "非法名字 %r：只许小写字母/数字/点/下划线/短横，3–48 位，"
            "须以字母或数字开头（中文请放 display_name）" % (name,))
    return name


# ---------------------------------------------------------------- 核心
def save(name, items, meta=None, data_dir=None):
    """把一组条目写成一卷。返回 manifest。同名卷会先备份成 .bak 再覆盖。"""
    _check_name(name)
    if items is None or isinstance(items, (str, bytes, dict)):
        raise ArchiveError("items 必须是条目的列表（不是单个值/None）")
    rows = list(items)
    if not rows:
        raise ArchiveError("空集合：没有东西可存")
    blob = _payload(rows)
    sha = hashlib.sha256(blob).hexdigest()
    count = blob.count(b"\n")

    d = _data_dir(data_dir)
    os.makedirs(d, exist_ok=True)
    jsonl_path, manifest_path = _paths(name, data_dir)

    # 同名再存：先留旧版，再覆盖
    backed_up = False
    if os.path.exists(jsonl_path):
        shutil.copy2(jsonl_path, jsonl_path + ".bak")
        if os.path.exists(manifest_path):
            shutil.copy2(manifest_path, manifest_path + ".bak")
        backed_up = True

    manifest = {
        "schema": SCHEMA,
        "name": name,
        "display_name": (meta or {}).get("display_name") or name,
        "created_day": _created_day(rows or [], meta),
        "count": count,
        "sha256": sha,
        "bytes": len(blob),
        "source": (meta or {}).get("source") or "items",
        "created_at_utc": datetime.datetime.now(datetime.timezone.utc)
        .replace(microsecond=0).isoformat().replace("+00:00", "Z"),
    }
    if meta and isinstance(meta.get("source_meta"), dict):
        manifest["source_meta"] = meta["source_meta"]
    if meta and meta.get("note"):
        manifest["note"] = meta["note"]

    _atomic_write(jsonl_path, blob)
    _atomic_write(manifest_path,
                  (json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
                  .encode("utf-8"))
    manifest["_backed_up"] = backed_up
    return manifest


def _load_manifest(name, data_dir=None):
    _, manifest_path = _paths(name, data_dir)
    with open(manifest_path, encoding="utf-8") as f:
        return json.load(f)


def _all_names(data_dir=None):
    d = _data_dir(data_dir)
    if not os.path.isdir(d):
        return []
    return sorted(f[:-len(".manifest.json")] for f in os.listdir(d)
                  if f.endswith(".manifest.json"))


def find(name, data_dir=None):
    """按名字取回。精确名优先；否则前缀匹配（唯一才取，多个给候选，不瞎猜）。"""
    if not isinstance(name, str) or not PREFIX_RE.match(name):
        raise ArchiveError("非法名字/前缀 %r" % (name,))

    target = name
    if not os.path.exists(_paths(name, data_dir)[1]):
        hits = [n for n in _all_names(data_dir) if n.startswith(name)]
        if len(hits) > 1:
            return {"status": "AMBIGUOUS", "query": name, "candidates": hits}
        if not hits:
            return {"status": "NOT_FOUND", "query": name}
        target = hits[0]

    jsonl_path, _ = _paths(target, data_dir)
    try:
        manifest = _load_manifest(target, data_dir)
        actual = _sha256_file(jsonl_path)
    except (OSError, ValueError) as e:
        return {"status": "CORRUPT", "name": target,
                "detail": "卷文件或名册缺失/读不了：%s" % e}

    if actual != manifest.get("sha256"):
        return {"status": "CORRUPT", "name": target,
                "detail": "sha256 不一致：名册 %s… 实际 %s…"
                          % (str(manifest.get("sha256"))[:12], actual[:12])}

    with open(jsonl_path, encoding="utf-8") as f:
        raw = f.read().splitlines()
    if len(raw) != manifest.get("count"):
        return {"status": "CORRUPT", "name": target,
                "detail": "条数不一致：名册 %s 实际 %d"
                          % (manifest.get("count"), len(raw))}

    items = []
    for i, line in enumerate(raw, 1):
        try:
            items.append(json.loads(line))
        except ValueError:
            return {"status": "CORRUPT", "name": target,
                    "detail": "第 %d 行不是合法 JSON" % i}
    return {"status": "OK", "name": target, "manifest": manifest, "items": items}


def list_archives(data_dir=None):
    """所有卷，按名字升序（确定顺序）。sha256 给前 8 位便于对账。"""
    out = []
    for name in _all_names(data_dir):
        try:
            m = _load_manifest(name, data_dir)
        except (OSError, ValueError):
            out.append({"name": name, "count": None, "sha256": None,
                        "sha8": "????????", "created_day": None, "corrupt": True})
            continue
        sha = str(m.get("sha256") or "")
        out.append({"name": name, "count": m.get("count"),
                    "sha256": sha, "sha8": sha[:8] or "????????",
                    "created_day": m.get("created_day"),
                    "display_name": m.get("display_name")})
    return out


def verify(data_dir=None):
    """逐卷重算 sha256 与条数；不返回内容。"""
    out = []
    for name in _all_names(data_dir):
        r = find(name, data_dir)
        out.append({"name": name, "status": r["status"],
                    "detail": r.get("detail", "")})
    return out


# ---------------------------------------------------------------- CLI
def _read_events(path, day_from, day_to):
    items = []
    if not os.path.exists(path):
        raise ArchiveError("找不到事件流：%s" % path)
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
            except ValueError as e:
                raise ArchiveError("事件流第 %d 行解析失败：%s" % (lineno, e))
            day = ev.get("day") if isinstance(ev, dict) else None
            if isinstance(day, int) and day_from <= day <= day_to:
                items.append(ev)
    return items


def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="硅基地球 · 保管：具名、带校验的卷")
    ap.add_argument("--data-dir", default=None,
                    help="卷目录（默认 modules/m-b3-archive/data/archive）")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_save = sub.add_parser("save", help="存一卷")
    p_save.add_argument("--name", required=True)
    p_save.add_argument("--from-events", nargs=2, type=int, metavar=("DAY_FROM", "DAY_TO"),
                        help="从 events.jsonl 取这个闭区间的事件")
    p_save.add_argument("--from-file", default=None,
                        help="从任意 JSONL 文件取条目（与 --from-events 二选一）")
    p_save.add_argument("--events", default=EVENTS, help="事件流路径")
    p_save.add_argument("--display-name", default=None, help="中文显示名（写进 manifest）")
    p_save.add_argument("--note", default=None)

    p_find = sub.add_parser("find", help="按名字取回")
    p_find.add_argument("--name", required=True)

    sub.add_parser("list", help="列出所有卷")
    sub.add_parser("verify", help="逐卷校验 sha256")
    args = ap.parse_args(argv)

    try:
        if args.cmd == "save":
            if bool(args.from_events) == bool(args.from_file):
                ap.error("save 需要且只需要 --from-events 或 --from-file 之一")
            if args.from_events:
                lo, hi = args.from_events
                if lo > hi:
                    ap.error("DAY_FROM 不能大于 DAY_TO")
                items = _read_events(args.events, lo, hi)
                source = "events days %d-%d" % (lo, hi)
                ev_abs = os.path.abspath(args.events)
                try:
                    ev_rel = os.path.relpath(ev_abs, ROOT)
                except ValueError:            # 换盘符时无法相对化
                    ev_rel = None
                if not ev_rel or ev_rel.startswith(".."):
                    ev_rel = os.path.basename(ev_abs)   # 仓库外的流只记文件名
                source_meta = {"kind": "events",
                               "path": ev_rel.replace("\\", "/"),
                               "day_from": lo, "day_to": hi}
            else:
                path = os.path.abspath(args.from_file)
                with open(path, encoding="utf-8-sig") as f:
                    items = [ln for ln in (x.strip() for x in f) if ln]
                source = "file " + os.path.basename(path)
                source_meta = {"kind": "file", "path": path}
            if not items:
                print("✗ 空集合：这个范围里没有条目，不建空卷", file=sys.stderr)
                return 1
            meta = {"source": source, "source_meta": source_meta}
            if args.display_name:
                meta["display_name"] = args.display_name
            if args.note:
                meta["note"] = args.note
            m = save(args.name, items, meta, data_dir=args.data_dir)
            print("✓ 存好 %s：%d 条 · 第 %s 天 · sha %s%s"
                  % (m["name"], m["count"], m["created_day"], m["sha256"][:8],
                     "（旧版已留 .bak）" if m.get("_backed_up") else ""))
            return 0

        if args.cmd == "list":
            rows = list_archives(args.data_dir)
            if not rows:
                print("（还没有卷）")
                return 0
            for r in rows:
                print("%-28s %5s 条  sha %s  第 %s 天  %s"
                      % (r["name"], r["count"] if r["count"] is not None else "?",
                         r["sha8"], r["created_day"] if r["created_day"] is not None else "?",
                         r.get("display_name") or ""))
            print("—— 共 %d 卷" % len(rows))
            return 0

        if args.cmd == "find":
            r = find(args.name, data_dir=args.data_dir)
            if r["status"] == "OK":
                m = r["manifest"]
                print("✓ %s：%d 条 · 第 %s 天 · sha %s"
                      % (m["name"], m["count"], m["created_day"], str(m["sha256"])[:8]))
                print("  source: %s" % m.get("source"))
                for it in r["items"]:
                    print("  " + json.dumps(it, ensure_ascii=False, sort_keys=True))
                return 0
            if r["status"] == "AMBIGUOUS":
                print("✗ 前缀 %r 命中 %d 卷，请写全名：" % (args.name, len(r["candidates"])),
                      file=sys.stderr)
                for c in r["candidates"]:
                    print("  - " + c, file=sys.stderr)
                return 1
            if r["status"] == "NOT_FOUND":
                print("✗ 没有叫 %r 的卷" % args.name, file=sys.stderr)
                return 1
            print("✗ CORRUPT %s：%s（不返回内容）" % (r["name"], r["detail"]), file=sys.stderr)
            return 2

        rows = verify(args.data_dir)
        bad = [x for x in rows if x["status"] != "OK"]
        if not rows:
            print("（还没有卷）")
            return 0
        for x in rows:
            print("%s %s%s" % ("✓" if x["status"] == "OK" else "✗", x["name"],
                               "" if x["status"] == "OK" else "  " + x["detail"]))
        print("—— %d 卷，%d 卷完好，%d 卷损坏" % (len(rows), len(rows) - len(bad), len(bad)))
        return 2 if bad else 0
    except ArchiveError as e:
        print("✗ " + str(e), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
