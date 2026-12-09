# -*- coding: utf-8 -*-
"""机会与回执的只读导出（S5 呈现层第一步）。

把「今天的玩家机会」和「今天已提交的回执」摊平成一份客户端可直接读的 JSON：
  engine/Assets/StreamingAssets/opportunities-view.json

数据来源（全部只读，一个字节都不写回世界）：
  机会 —— modules/m-p1-resident/src/cognition/opportunities.py 的 build()（稳定 id；同一天同一份）
  回执 —— modules/m-p1-resident/data/player-receipts.jsonl（只取 day == 今天 的行）

用法：
  python modules/m-f2-service/src/opportunities_view.py [--out 路径] [--day N]
成功 rc=0，stdout 打一行 OPPORTUNITIES OK 摘要；数据缺件或不合格 rc=1，stderr 说原因（不导出半份）。
确定性：同一天同输入 → 同一份（只有 generated_at 变）。
"""
import argparse
import importlib.util
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SERVICE = os.path.abspath(os.path.join(HERE, ".."))
SE = os.path.abspath(os.path.join(SERVICE, "..", ".."))
OPPORTUNITIES = os.path.join(SE, "modules", "m-p1-resident", "src", "cognition", "opportunities.py")
RECEIPTS = os.path.join(SE, "modules", "m-p1-resident", "data", "player-receipts.jsonl")
DEFAULT_OUT = os.path.join(SE, "engine", "Assets", "StreamingAssets", "opportunities-view.json")

REGION_COUNT = 9          # 九区，与 region_view.py / RegionView.cs 同一口径
PLAYER = "player"
# 客户端契约：每条机会就这几个字段（region 在键上，不必重复）
FIELDS = ("id", "kind", "person_id", "called", "what", "why", "effort", "consequence")
# 客户端契约：每条回执就这几个字段
RECEIPT_FIELDS = ("request_id", "opportunity_id", "status", "person_id", "event_id")


def load_opportunities():
    """按路径加载机会生成器（同仓库同文件，避免依赖 sys.path 与包结构）。"""
    spec = importlib.util.spec_from_file_location("opportunities", OPPORTUNITIES)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_receipts(day, path=RECEIPTS):
    """今天已提交的回执。文件不在 = 今天没人提交（空列表），不是错误。坏行跳过。"""
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path, encoding="utf-8") as stream:
        for line in stream:
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if not isinstance(record, dict):
                continue
            try:
                if int(record.get("day")) != day:
                    continue
            except (TypeError, ValueError):
                continue
            rows.append({key: record.get(key) for key in RECEIPT_FIELDS})
    rows.sort(key=lambda row: str(row.get("request_id") or ""))
    return rows


def build_view(day=None, receipts_path=RECEIPTS, generated_at=None):
    """今天的只读视图。day=None 时取世界时钟；不传 generated_at 就用当前时间。"""
    opportunities = load_opportunities()
    core = opportunities.core

    people = {p["id"]: p for p in core.first_list(core.load(core.PEOPLE, [])) if isinstance(p, dict)}
    memories = core.first_list(core.load(core.MEMORY))
    bonds = core.first_list(core.load(core.BONDS))
    events = core.load_events()
    regions = core.region_state()
    if day is None:
        day = int(core.load(core.TIME, {"day": 0})["day"])
    day = int(day)
    intents = opportunities.load_intents(day)
    # 玩家记忆：与 opportunities.py 的 main 同一口径（by=player 或文本里提到"外来的人"）
    player_memories = [
        m for m in memories
        if isinstance(m, dict) and (m.get("by") == PLAYER or "外来" in str(m.get("text", "")) or "外来" in str(m.get("note", "")))
    ]
    table = opportunities.build(day, regions, people, intents, events, player_memories, bonds,
                                None, memories, core.load(core.PROFILES, None))

    view = {
        "day": day,
        "generated_at": generated_at or time.strftime("%Y-%m-%d %H:%M:%S"),
        "regions": {
            region_id: {"opportunities": [{key: item.get(key) for key in FIELDS} for item in table[region_id]]}
            for region_id in sorted(table)
        },
        "receipts": read_receipts(day, receipts_path),
    }
    validate(view, opportunities.KINDS)
    return view


def validate(view, kinds):
    """导出闸：九区不断档、id 稳定且唯一、字段齐、回执字段齐。不合格就抛 ValueError，不写半份文件。"""

    def bad(message):
        raise ValueError(message)

    day = view.get("day")
    if not isinstance(day, int) or day < 0:
        bad("日期无效：%r" % (day,))
    regions = view.get("regions")
    if not isinstance(regions, dict):
        bad("regions 须为对象")
    if len(regions) != REGION_COUNT:
        bad("区域数量不符：需要 %d，实际 %d" % (REGION_COUNT, len(regions)))

    seen = set()
    for region_id in sorted(regions):
        if len(region_id) != 3 or region_id[0] != "R":
            bad("区域编号无效：%s" % region_id)
        items = regions[region_id].get("opportunities")
        if not isinstance(items, list) or not items:
            bad("%s 今日没有机会（九区不许断档）" % region_id)
        for index, item in enumerate(items):
            where = "%s.opportunities[%d]" % (region_id, index)
            for key in FIELDS:
                if key not in item:
                    bad("%s 缺字段 %s" % (where, key))
            if not str(item.get("id") or "").strip():
                bad("%s 缺稳定 id" % where)
            if item["id"] in seen:
                bad("机会 id 重复：%s" % item["id"])
            seen.add(item["id"])
            if item.get("kind") not in kinds:
                bad("%s 机会类型未知：%r" % (where, item.get("kind")))
            if not str(item.get("what") or "").strip():
                bad("%s 缺 what" % where)
            if not isinstance(item.get("why"), list) or not item["why"]:
                bad("%s 缺 why（理由码）" % where)
            for key in ("effort", "consequence"):
                if not str(item.get(key) or "").strip():
                    bad("%s 缺 %s" % (where, key))

    receipts = view.get("receipts")
    if not isinstance(receipts, list):
        bad("receipts 须为数组")
    for index, receipt in enumerate(receipts):
        for key in RECEIPT_FIELDS:
            if key not in receipt:
                bad("receipts[%d] 缺字段 %s" % (index, key))
        if not str(receipt.get("request_id") or "").strip():
            bad("receipts[%d] 缺 request_id" % index)


def main(argv=None):
    parser = argparse.ArgumentParser(description="机会与回执的只读导出")
    parser.add_argument("--out", default=DEFAULT_OUT, help="输出路径（默认 engine/Assets/StreamingAssets/opportunities-view.json）")
    parser.add_argument("--day", type=int, default=None, help="导出哪一天（默认取世界时钟）")
    args = parser.parse_args(argv)
    try:
        view = build_view(args.day)
        payload = json.dumps(view, ensure_ascii=False, separators=(",", ":"))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print("Opportunity export failed: %s" % exc, file=sys.stderr)
        return 1

    out = os.path.abspath(args.out)
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as stream:
        stream.write(payload + "\n")

    total = sum(len(block["opportunities"]) for block in view["regions"].values())
    print("OPPORTUNITIES OK day=%d regions=%d opportunities=%d receipts=%d out=%s"
          % (view["day"], len(view["regions"]), total, len(view["receipts"]), out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
