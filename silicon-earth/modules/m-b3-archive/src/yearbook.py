# -*- coding: utf-8 -*-
"""m-b3-archive · 年鉴一页：从已经发生的事里，挑一页写下来

一页 = 一个区间（第 812–818 天，或某个年代 era-01）的 4–8 句中文短句，
每句都指得回一条真实来源：事件号（E0817）、订单号（O0001）或周卡标题。

事实只许来自三处（全部只读）：
  事件卷   modules/m-w2-clock/data/events.jsonl（缺失时退回 m-w4-history 的快照）
  账本     modules/m-b4-billing/data/ledger-state.json（没有就按 seed 空账算，不落盘）
  周卡     REPORTS/CHRONICLE-WEEKLY.md

不写世界：不碰事件流、不建账本、不改任何 data；要留档只能显式给卷名，走 archive.save
（卷仍然只落在 modules/m-b3-archive/data/archive/）。

API：
  page(period, name=None, ...) -> dict
    period: ("812", "818") / "812-818" / "era-01"
    返回 {period, title, lines, refs, evidence, sources[, status, message, saved]}
    区间里没有事件也没有订单时返回 status="EMPTY" 与一句明确提示（不编内容）。

CLI：
  python modules/m-b3-archive/src/yearbook.py page --from 812 --to 818 [--json]
  python modules/m-b3-archive/src/yearbook.py page --from 812 --to 818 --save-name yearbook-812-818
  python modules/m-b3-archive/src/yearbook.py page --era era-01
"""
import argparse
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(MODULE, "..", ".."))
if MODULE not in sys.path:
    sys.path.insert(0, MODULE)

import archive  # noqa: E402

EVENTS_LIVE = os.path.join(ROOT, "modules", "m-w2-clock", "data", "events.jsonl")
EVENTS_SNAPSHOT = os.path.join(ROOT, "modules", "m-w4-history", "data", "events.snapshot.jsonl")
LEDGER_STATE = os.path.join(ROOT, "modules", "m-b4-billing", "data", "ledger-state.json")
LEDGER_SEED = os.path.join(ROOT, "modules", "m-b4-billing", "data", "seed.json")
BILLING_SRC = os.path.join(ROOT, "modules", "m-b4-billing", "src")
HISTORY_SRC = os.path.join(ROOT, "modules", "m-w4-history")
CHRONICLE = os.path.join(ROOT, "REPORTS", "CHRONICLE-WEEKLY.md")
REGIONS = os.path.join(ROOT, "modules", "m-w1-regions", "data", "regions.json")

MIN_LINES = 4          # 少于四句，凑不成一页
MAX_LINES = 8          # 多于八句，就不是"一页"了
BODY_MAX = 34          # 单句正文最多几个字（前缀"第812天·边境："另算）

# 禁 AI 腔：这些词一出现，这句话宁可不要
FORBIDDEN = ("赋能", "闭环", "维度", "首之", "总之")
# 真实国家/地区名（与世界九区无关）：出现即不出现在页面上
REAL_PLACES = (
    "中国", "美国", "日本", "俄罗斯", "英国", "法国", "德国", "印度",
    "台湾", "香港", "澳门", "北京", "上海", "广州", "深圳",
    "欧洲", "亚洲", "非洲", "美洲",
)

_WS = re.compile(r"\s+")
_PLACEHOLDER = re.compile(r"\{[A-Za-z]\}")
_LEAD = re.compile(r"^[的了和与就又也都把被]+")
_SENT_END = "。！？；!?;"
_RANGE = re.compile(r"^(\d+)\s*[-–—~至]\s*(\d+)$")
_CARD_RANGE = re.compile(r"第\s*(\d+)\s*[-–—~至]\s*(\d+)\s*天")
_CARD_STATS = re.compile(r"事件\s*(\d+)\s*·\s*代价\s*(\d+).*?意图\s*(\d+)")


class YearbookError(Exception):
    """区间认不出 / 年代不存在 / 起止反了——调用方传错了东西。"""


# ---------------------------------------------------------------- 小工具
def _int(v):
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
        raise YearbookError("区间要写天数：%r 不是整数" % (v,))


def _day(e):
    d = e.get("day") if isinstance(e, dict) else None
    return d if isinstance(d, int) and not isinstance(d, bool) else None


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _rel(path):
    if not path:
        return ""
    try:
        r = os.path.relpath(os.path.abspath(path), ROOT)
    except ValueError:                       # 换盘符
        r = os.path.basename(path)
    if r.startswith(".."):
        r = os.path.basename(path)
    return r.replace("\\", "/")


def _read_jsonl(path):
    out = []
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict):
                out.append(row)
    return out


# ---------------------------------------------------------------- 读三处来源
def _load_events(path=None):
    """返回 (events, 实际路径, sha256)。显式给了 path 就必须存在。"""
    if path:
        p = path if os.path.isabs(path) else os.path.join(ROOT, path)
        if not os.path.exists(p):
            raise YearbookError("找不到事件流：%s" % path)
        return _read_jsonl(p), p, _sha256(p)
    for p in (EVENTS_LIVE, EVENTS_SNAPSHOT):
        if os.path.exists(p):
            return _read_jsonl(p), p, _sha256(p)
    return [], None, None


def _load_regions(path=None):
    p = path or REGIONS
    names = {}
    if not os.path.exists(p):
        return names
    try:
        with open(p, encoding="utf-8-sig") as f:
            rows = json.load(f).get("regions") or []
    except (OSError, ValueError, AttributeError):
        return names
    for r in rows if isinstance(rows, list) else []:
        if isinstance(r, dict) and r.get("id"):
            names[r["id"]] = r.get("name") or r["id"]
    return names


def _load_ledger(path=None):
    """返回 (state, basis, 路径, sha256)。账本不存在就按 seed 起一份内存空账。"""
    p = path if path else LEDGER_STATE
    if path and not os.path.isabs(path):
        p = os.path.join(ROOT, path)
    if os.path.exists(p):
        try:
            with open(p, encoding="utf-8-sig") as f:
                state = json.load(f)
        except (OSError, ValueError) as e:
            raise YearbookError("账本读不了：%s（%s）" % (_rel(p), e))
        if not isinstance(state, dict):
            raise YearbookError("账本结构不对：%s" % _rel(p))
        return state, "state", p, _sha256(p)
    if not os.path.exists(LEDGER_SEED):
        return {"orders": {}, "entries": [], "wallets": {}, "shops": {}}, "none", None, None
    try:
        with open(LEDGER_SEED, encoding="utf-8-sig") as f:
            seed = json.load(f)
    except (OSError, ValueError) as e:
        raise YearbookError("种子读不了：%s（%s）" % (_rel(LEDGER_SEED), e))
    state = _seed_state(seed)
    return state, "seed", LEDGER_SEED, _sha256(LEDGER_SEED)


def _seed_state(seed):
    """按 seed 立一份空账（内存里，不落盘）：只有期初钱包与库存，没有订单。"""
    try:
        if BILLING_SRC not in sys.path:
            sys.path.insert(0, BILLING_SRC)
        import ledger  # noqa: WPS433
        return ledger.init_state(seed, 0)
    except Exception:                        # 结算模块不在，就自己立最小账
        shops = {sid: {"balance": 0, "stock": dict(s.get("stock") or {})}
                 for sid, s in (seed.get("shops") or {}).items()}
        return {"version": "1.0", "day": 0, "currency": "world-credit",
                "opening": {"wallets": {}, "stock": {}},
                "wallets": dict(seed.get("wallets") or {}),
                "shops": shops, "orders": {}, "by_request": {}, "entries": []}


def _orders_in(state, lo, hi):
    """账本里结算日落在区间内的订单（按单号升序，确定）。"""
    out = []
    for oid, s in sorted((state.get("orders") or {}).items()):
        if not isinstance(s, dict):
            continue
        d = s.get("day")
        if isinstance(d, int) and not isinstance(d, bool) and lo <= d <= hi:
            item = dict(s)
            item["order_id"] = s.get("order_id") or oid
            out.append(item)
    return out


def _load_card(path=None):
    """周卡：标题里的天数区间、副题、'事件 N · 代价 N · 意图 N' 一行。"""
    p = path if path else CHRONICLE
    if path and not os.path.isabs(path):
        p = os.path.join(ROOT, path)
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8-sig", errors="replace") as f:
        rows = [ln.strip() for ln in f]
    title, rng, subtitle, stats = "", None, "", None
    for i, ln in enumerate(rows):
        if not ln:
            continue
        if not title and ln.startswith("#"):
            title = ln.lstrip("#").strip()
            m = _CARD_RANGE.search(title)
            if m:
                rng = (int(m.group(1)), int(m.group(2)))
            continue
        if stats is None:
            m = _CARD_STATS.search(ln)
            if m:
                stats = {"events": int(m.group(1)), "cost": int(m.group(2)),
                         "intent": int(m.group(3))}
        if (not subtitle and ln and not ln.startswith(("#", "-"))
                and not ln.startswith(("事件", "类型", "九区", "硅基地球"))):
            subtitle = ln
    if not title:
        return None
    return {"title": title, "range": rng, "subtitle": subtitle, "stats": stats,
            "path": p, "sha8": _sha256(p)[:8]}


# ---------------------------------------------------------------- 区间
def _era(name, events):
    if HISTORY_SRC not in sys.path:
        sys.path.insert(0, HISTORY_SRC)
    try:
        import history  # noqa: WPS433
    except Exception as e:
        raise YearbookError("读不到纪年模块，认不出 %s（%s）" % (name, e))
    result = history.compute(events)
    eras = result.get("eras") or []
    for era in eras:
        if era.get("era_id") == name:
            return era
    known = "、".join(e.get("era_id", "?") for e in eras) or "（一个都没有）"
    raise YearbookError("没有这个年代：%s（现有 %s）" % (name, known))


def _resolve_period(period, events):
    """把入参归成 (kind, 规范名, lo, hi, 年代名)。"""
    if isinstance(period, (tuple, list)):
        if len(period) != 2:
            raise YearbookError("区间要两个数：('812','818')")
        lo, hi = _int(period[0]), _int(period[1])
        return "range", "%d-%d" % (lo, hi), lo, hi, None
    if isinstance(period, str):
        s = period.strip()
        m = _RANGE.match(s)
        if m:
            lo, hi = int(m.group(1)), int(m.group(2))
            return "range", "%d-%d" % (lo, hi), lo, hi, None
        if s.startswith("era-"):
            era = _era(s, events)
            return "era", s, int(era["start_day"]), int(era["end_day"]), era.get("name") or s
    raise YearbookError("认不出这个区间：%r（写 ('812','818') 或 'era-01'）" % (period,))


# ---------------------------------------------------------------- 句子
def _banned(text):
    t = str(text or "")
    return any(w in t for w in FORBIDDEN) or any(p in t for p in REAL_PLACES)


def _tidy(text, region):
    """去占位符与空格、去掉句首与紧跟在『在』后面的区名，压掉重复句号。"""
    t = _PLACEHOLDER.sub("", str(text or ""))
    t = _WS.sub("", t)
    if region:
        if t.startswith(region):
            t = t[len(region):]
        t = t.replace("在" + region, "")
    t = _LEAD.sub("", t)
    while "。。" in t:
        t = t.replace("。。", "。")
    return t.strip("，、；：。 ")


def _shorten(body, limit=BODY_MAX):
    """留一句：优先取第一个句末，太长就在逗号处截断。"""
    if len(body) <= limit:
        return body
    out = ""
    for ch in body:
        out += ch
        if ch in _SENT_END and len(out) >= 12:
            break
    out = out.rstrip("。！？；!?;")
    if len(out) > limit:
        cut = out[:limit]
        idx = max(cut.rfind("，"), cut.rfind("、"))
        out = cut[:idx] if idx >= 10 else cut
    return out.strip("，、；： ")


def _end(body):
    b = body.strip("，、；：。 ")
    return b + "。"


def _positive(e):
    w = e.get("weights") if isinstance(e, dict) else None
    v = w.get("positive") if isinstance(w, dict) else 0
    return v if isinstance(v, int) and not isinstance(v, bool) else 0


def _pick(rows, limit):
    """最多取 limit 条：每天至多一条代表（先取正向重的那条），天数还多就按天等距抽样。"""
    if limit <= 0:
        return []
    if len(rows) <= limit:
        return rows
    if limit == 1:
        return rows[:1]
    by_day = {}
    for r in rows:
        by_day.setdefault(_day(r[0]), []).append(r)
    days = sorted(by_day)
    reps = []
    for d in days:
        group = sorted(by_day[d], key=lambda r: (-_positive(r[0]), str(r[0].get("id") or "")))
        reps.append(group[0])
    if len(reps) <= limit:
        return reps
    idxs = sorted({int(round(i * (len(days) - 1) / (limit - 1.0))) for i in range(limit)})
    return [reps[i] for i in idxs][:limit]


# ---------------------------------------------------------------- 核心
def page(period, name=None, events_path=None, ledger_path=None,
         chronicle_path=None, archive_data_dir=None):
    """生成一页年鉴；给了 name 就同时存成 archive 卷。只读世界，不落别的盘。"""
    events_all, ev_file, ev_sha = _load_events(events_path)
    kind, pid, lo, hi, era_name = _resolve_period(period, events_all)
    if lo > hi:
        raise YearbookError("区间起止反了：%d > %d" % (lo, hi))

    regions = _load_regions()
    mine = [e for e in events_all if _day(e) is not None and lo <= _day(e) <= hi]
    mine.sort(key=lambda e: (_day(e), str(e.get("id") or "")))

    state, led_basis, led_file, led_sha = _load_ledger(ledger_path)
    orders = _orders_in(state, lo, hi)
    card = _load_card(chronicle_path)
    covered = bool(card and card.get("range") == (lo, hi))

    lines, refs, omitted = [], [], 0
    clean = []
    for e in mine:
        region = regions.get(e.get("region_id")) or str(e.get("region_id") or "无名之地")
        body = _tidy(e.get("text"), region)
        if not body or _banned(region) or _banned(body) or _banned(e.get("text")):
            omitted += 1
            continue
        clean.append((e, region, body))

    fulfilled = [o for o in orders if o.get("status") == "fulfilled"]
    amount = sum(int(o.get("total") or 0) for o in fulfilled)

    # 版面：周卡一句压阵（有就写），事件按天取代表，账本一句收尾。总数不超过 MAX_LINES。
    budget = MAX_LINES
    if covered and card.get("stats"):
        st = card["stats"]
        if st["intent"]:
            lines.append("周卡为这周记下：%d 件事、代价 %d，其中 %d 件出自意图。"
                         % (st["events"], st["cost"], st["intent"]))
        else:
            lines.append("周卡为这周记下：%d 件事、代价 %d，没有一件出自意图。"
                         % (st["events"], st["cost"]))
        refs.append({"kind": "chronicle", "id": card["title"]})
        budget -= 1
    if orders:
        budget -= 1
    for e, region, body in _pick(clean, budget):
        lines.append("第%d天·%s：%s" % (_day(e), region, _end(_shorten(body))))
        refs.append({"kind": "event", "id": str(e.get("id") or ""), "day": _day(e)})
    if orders and len(lines) < MAX_LINES:
        lines.append("这几天账上结了 %d 笔单，成交 %d 笔，共 %d 世界币。"
                     % (len(orders), len(fulfilled), amount))
        refs.append({"kind": "order", "id": str(orders[0].get("order_id")), "day": orders[0].get("day")})

    if kind == "era":
        title = "%s · 第 %d–%d 天" % (era_name, lo, hi)
    elif covered and card.get("subtitle"):
        title = "第 %d–%d 天 · %s" % (lo, hi, card["subtitle"])
    else:
        title = "第 %d–%d 天" % (lo, hi)
    if _banned(title):
        title = "第 %d–%d 天" % (lo, hi)

    evidence = {
        "events": len(mine),
        "orders": len(orders),
        "amount": amount,
        "sha8": {"events": (ev_sha or "")[:8],
                 "ledger": (led_sha or "")[:8],
                 "chronicle": (card or {}).get("sha8", "")},
    }
    if led_basis != "state":
        evidence["ledger_basis"] = led_basis
    if omitted:
        evidence["omitted"] = omitted

    sources = []
    if ev_file:
        sources.append(_rel(ev_file))
    if led_file:
        sources.append(_rel(led_file))
    if card:
        sources.append(_rel(card["path"]))

    result = {"period": pid, "title": title, "lines": lines, "refs": refs,
              "evidence": evidence, "sources": sources}
    if kind == "era":
        result["range"] = [lo, hi]

    total = len(orders) + len(mine)
    if total == 0:
        result.update({"status": "EMPTY",
                       "message": "第 %d–%d 天没有事件，也没有订单：这一页写不出来。" % (lo, hi)})
        return result
    if len(lines) < MIN_LINES:
        result.update({"status": "THIN",
                       "message": "第 %d–%d 天只找到 %d 条能上页的线索，凑不成一页（至少 %d 条）。"
                                  % (lo, hi, len(lines), MIN_LINES)})
        return result

    if name:
        result["saved"] = _save_page(name, result, lo, hi, pid, archive_data_dir)
    return result


def _save_page(name, result, lo, hi, pid, data_dir):
    """把这一页拆成一条条存进 archive 卷（仍只写 m-b3-archive/data/archive/）。"""
    items = [{"period": pid, "title": result["title"], "index": i,
              "line": line, "ref": ref}
             for i, (line, ref) in enumerate(zip(result["lines"], result["refs"]), 1)]
    meta = {"display_name": result["title"],
            "created_day": hi,
            "source": "yearbook %s" % pid,
            "source_meta": {"kind": "yearbook", "period": pid, "day_from": lo, "day_to": hi,
                            "events": result["evidence"]["events"],
                            "orders": result["evidence"]["orders"],
                            "amount": result["evidence"]["amount"]},
            "note": "年鉴一页"}
    manifest = archive.save(name, items, meta, data_dir=data_dir)
    return {"name": manifest["name"], "count": manifest["count"],
            "sha256": manifest["sha256"], "sha8": manifest["sha256"][:8]}


# ---------------------------------------------------------------- 输出
def dumps(result):
    """规范化 JSON：同一份结果永远逐字节一致。"""
    return json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2)


def render(result):
    if result.get("status") in ("EMPTY", "THIN"):
        return "（%s）%s" % (result["period"], result["message"])
    out = ["【%s】%s" % (result["period"], result["title"])]
    for i, (line, ref) in enumerate(zip(result["lines"], result["refs"]), 1):
        out.append("  %d. %s  ← %s" % (i, line, ref.get("id") or ref.get("kind")))
    ev = result["evidence"]
    out.append("  依据：事件 %d · 订单 %d · 金额 %d" % (ev["events"], ev["orders"], ev["amount"]))
    out.append("  sha：事件 %s · 账本 %s · 周卡 %s"
               % (ev["sha8"]["events"] or "-", ev["sha8"]["ledger"] or "-",
                  ev["sha8"]["chronicle"] or "-"))
    out.append("  来源：" + "、".join(result["sources"]))
    if result.get("saved"):
        s = result["saved"]
        out.append("✓ 已存卷 %s：%d 条 · sha %s" % (s["name"], s["count"], s["sha8"]))
    return "\n".join(out)


# ---------------------------------------------------------------- CLI
def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="硅基地球 · 年鉴一页：从真实事件/账本/周卡读一页")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("page", help="生成一页")
    p.add_argument("--from", dest="day_from", default=None, metavar="DAY")
    p.add_argument("--to", dest="day_to", default=None, metavar="DAY")
    p.add_argument("--era", default=None, help="年代号，如 era-01")
    p.add_argument("--json", action="store_true", help="输出规范化 JSON")
    p.add_argument("--save-name", default=None, help="把这页存成 archive 卷（小写卷名）")
    p.add_argument("--events", default=None, help="事件流路径（默认 m-w2-clock，缺失退回快照）")
    p.add_argument("--ledger", default=None, help="账本路径（默认 m-b4-billing/data/ledger-state.json）")
    p.add_argument("--chronicle", default=None, help="周卡路径（默认 REPORTS/CHRONICLE-WEEKLY.md）")
    p.add_argument("--archive-dir", default=None, help="卷目录（默认 m-b3-archive/data/archive）")
    args = ap.parse_args(argv)

    try:
        if args.era:
            period = args.era
        elif args.day_from is not None and args.day_to is not None:
            period = (args.day_from, args.day_to)
        else:
            ap.error("page 需要 --from/--to，或 --era")
        result = page(period, name=args.save_name, events_path=args.events,
                      ledger_path=args.ledger, chronicle_path=args.chronicle,
                      archive_data_dir=args.archive_dir)
    except (YearbookError, archive.ArchiveError) as e:
        print("✗ " + str(e), file=sys.stderr)
        return 1
    except Exception as e:                  # 不给调用方看栈：一行原因就够
        print("✗ 出错：%s" % e, file=sys.stderr)
        return 1

    if args.json:
        print(dumps(result))
    else:
        print(render(result))
    if result.get("status") in ("EMPTY", "THIN"):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
