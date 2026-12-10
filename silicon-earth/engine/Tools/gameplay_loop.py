#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""玩法自循环流水线引擎：发现 -> 论证 -> 研发 -> 测试 -> 上传。

状态机（只准相邻前进）：idea -> design -> spec -> impl -> test -> uploaded
- rc != 0 一律不前进：合法的前向尝试落 blocked 并把原因写进 note，可重试同一目标阶段。
- 台账 SiliconEarth/DESIGN/GAMEPLAY-LOOP.jsonl 为 append-only；同名 id 的新行覆盖旧行（读时取最后一行）。
- artifact 必须真实存在且 rc 必须合法，否则拒绝写入（不造假、不静默跳过）。
- 本工具只产出 upload-ready 清单，不调用 git、不上传、不 push。

用法：
  python subsidiaries/cph4/tools/gameplay_loop.py --help
  python subsidiaries/cph4/tools/gameplay_loop.py discover
  python subsidiaries/cph4/tools/gameplay_loop.py advance <id> --status <stage> --artifact <path> --rc <0|1> [--reason <text>]
  python subsidiaries/cph4/tools/gameplay_loop.py status
  python subsidiaries/cph4/tools/gameplay_loop.py upload-ready
  python subsidiaries/cph4/tools/gameplay_loop.py --self-test

正典来源：SiliconEarth/DESIGN/POLYGON-FACTIONS-PLAY-v1.md、SILICON-WORLD-PLAY-v0.2.md。
Python 3 stdlib only, UTF-8.
"""
import argparse
import contextlib
import io
import json
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ENGINE = Path(__file__).resolve().parent.parent
BACKLOG = ENGINE / "SiliconEarth" / "DESIGN" / "GAMEPLAY-BACKLOG.jsonl"
LEDGER = ENGINE / "SiliconEarth" / "DESIGN" / "GAMEPLAY-LOOP.jsonl"

# 期望值独立写死：状态链、阻塞态、可开工态，不从数据推导。
STAGES = ("idea", "design", "spec", "impl", "test", "uploaded")
BLOCKED = "blocked"
BACKLOG_OPEN = ("todo", "blocked")
LEDGER_FIELDS = ("ts", "id", "name", "stage", "artifact", "rc", "note")
BACKLOG_FIELDS = ("id", "name", "faction", "ad_assets", "source", "status", "why")


class LoopError(Exception):
    """数据或状态机校验失败：拒绝写入，退出码 2。"""


def read_jsonl(path, label, missing_ok=False):
    """逐行 json.loads；空行跳过，坏行报行号，绝不静默吞掉。"""
    p = Path(path)
    if not p.is_file():
        if missing_ok:
            return []
        raise LoopError("%s_missing: %s" % (label, p))
    rows = []
    with p.open("r", encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, 1):
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                raise LoopError("%s_bad_json line=%d: %s" % (label, lineno, exc)) from exc
            if not isinstance(obj, dict):
                raise LoopError("%s_bad_row line=%d: not object" % (label, lineno))
            rows.append((lineno, obj))
    return rows


def read_backlog(path):
    rows = []
    for lineno, obj in read_jsonl(path, "backlog"):
        missing = [k for k in BACKLOG_FIELDS if k not in obj]
        if missing:
            raise LoopError("backlog_missing_fields line=%d: %s" % (lineno, ",".join(missing)))
        rows.append(obj)
    seen = set()
    for obj in rows:
        if obj["id"] in seen:
            raise LoopError("backlog_duplicate_id: %s" % obj["id"])
        seen.add(obj["id"])
    return rows


def read_ledger(path, missing_ok=True):
    """返回 (全部行, 按 id 取最后一行的最新状态)。"""
    all_rows, latest = [], {}
    for lineno, obj in read_jsonl(path, "ledger", missing_ok=missing_ok):
        missing = [k for k in LEDGER_FIELDS if k not in obj]
        if missing:
            raise LoopError("ledger_missing_fields line=%d: %s" % (lineno, ",".join(missing)))
        if obj["rc"] not in (0, 1):
            raise LoopError("ledger_bad_rc line=%d: %r" % (lineno, obj["rc"]))
        if obj["stage"] not in STAGES and obj["stage"] != BLOCKED:
            raise LoopError("ledger_bad_stage line=%d: %r" % (lineno, obj["stage"]))
        all_rows.append(obj)
        latest[obj["id"]] = obj  # append-only：最后一行覆盖同 id 旧状态
    return all_rows, latest


def successful_index(all_rows, item_id):
    """该 id 已成功通过的最大阶段下标；无成功记录为 -1（尚未 idea）。"""
    idx = -1
    for row in all_rows:
        if row["id"] == item_id and row["rc"] == 0 and row["stage"] in STAGES:
            idx = max(idx, STAGES.index(row["stage"]))
    return idx


def append_row(path, row):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    return row


def resolve_artifact(artifact, engine_root):
    p = Path(artifact)
    if not p.is_absolute():
        p = Path(engine_root) / p
    p = p.resolve()
    if not p.is_file():
        raise LoopError("artifact_missing: %s" % p)
    return str(p)


def advance(item_id, target, artifact, rc, reason, backlog_path, ledger_path, engine_root):
    """校验后追加一行台账；任何校验失败都不写盘。"""
    if target not in STAGES:
        raise LoopError("invalid_stage: %s" % target)
    if rc not in (0, 1):
        raise LoopError("invalid_rc: %r" % rc)

    backlog = read_backlog(backlog_path)
    item = next((b for b in backlog if b["id"] == item_id), None)
    if item is None:
        raise LoopError("unknown_id: %s" % item_id)

    artifact_path = resolve_artifact(artifact, engine_root)
    all_rows, _ = read_ledger(ledger_path)
    cur = successful_index(all_rows, item_id)
    want = cur + 1
    target_idx = STAGES.index(target)
    if rc == 0:
        # 成功只准相邻前进一步：不许跳阶段伪造 design/spec/impl/test。
        if target_idx != want:
            expected = STAGES[want] if want < len(STAGES) else "done"
            raise LoopError("illegal_transition: id=%s from=%s to=%s expected=%s"
                            % (item_id, STAGES[cur] if cur >= 0 else "todo", target, expected))
    else:
        # 失败不推进状态，可在任一更靠前的目标阶段记录 blocked（含未开工项直接报障）。
        if target_idx <= cur:
            raise LoopError("illegal_transition: id=%s from=%s to=%s failure must target a forward stage"
                            % (item_id, STAGES[cur] if cur >= 0 else "todo", target))

    ts = datetime.now().astimezone().isoformat(timespec="seconds")
    if rc == 0:
        stage, note = target, "advance ok to %s" % target
    else:
        # 不前进：落 blocked，记原因与可重试目标（resume=target）。
        stage = BLOCKED
        note = "BLOCKED rc=1 on %s; reason=%s; resume=%s" % (target, reason or "rc!=0", target)
    row = {
        "ts": ts,
        "id": item_id,
        "name": item["name"],
        "stage": stage,
        "artifact": artifact_path,
        "rc": rc,
        "note": note,
    }
    return append_row(ledger_path, row)


def run_discover(backlog_path, ledger_path):
    backlog = read_backlog(backlog_path)
    _, latest = read_ledger(ledger_path)
    actionable = []
    for item in backlog:
        row = latest.get(item["id"])
        if item["status"] in BACKLOG_OPEN or (row is not None and row["stage"] == BLOCKED):
            actionable.append((item, row))
    print("== DISCOVER: 可开工清单 ==")
    print("backlog_total=%d actionable=%d" % (len(backlog), len(actionable)))
    for item, row in actionable:
        stage = row["stage"] if row else item["status"]
        rc = row["rc"] if row else "-"
        print("- %s | %s | %s | pipeline=%s rc=%s | source=%s | %s"
              % (item["id"], item["name"], item["faction"], stage, rc, item["source"], item["why"]))
    if not actionable:
        print("no_items")
    return 0


def run_status(backlog_path, ledger_path):
    all_rows, latest = read_ledger(ledger_path)
    backlog = read_backlog(backlog_path)
    counts = {stage: 0 for stage in STAGES}
    counts[BLOCKED] = 0
    backlog_ids = set()
    not_started = 0
    for item in backlog:
        backlog_ids.add(item["id"])
        row = latest.get(item["id"])
        if row is None:
            not_started += 1
        elif row["stage"] in counts:
            counts[row["stage"]] += 1
    orphan = len([i for i in latest if i not in backlog_ids])

    print("== GAMEPLAY LOOP STATUS ==")
    print("ledger_rows=%d unique_items=%d backlog_items=%d not_started=%d orphan_ledger=%d"
          % (len(all_rows), len(latest), len(backlog), not_started, orphan))
    print("stages: " + " ".join("%s=%d" % (s, counts[s]) for s in STAGES) + " %s=%d" % (BLOCKED, counts[BLOCKED]))
    print("recent(last<=10):")
    recent = all_rows[-10:]
    if not recent:
        print("  none")
    for row in recent:
        print("  %s | %s | %s | stage=%s rc=%d | %s"
              % (row["ts"], row["id"], row["name"], row["stage"], row["rc"], row["artifact"]))
    if not all_rows:
        # 空台账假绿防线：空时必须 no_items，绝不输出 PASS。
        print("VERDICT=no_items")
        return 2
    print("VERDICT=OK")
    return 0


def upload_ready_items(backlog_path, ledger_path):
    """已 test 且 rc=0、尚未 uploaded、且未被后续 blocked 覆盖的闭环项。"""
    _, latest = read_ledger(ledger_path)
    backlog = read_backlog(backlog_path)
    names = {item["id"]: item["name"] for item in backlog}
    ready = []
    for item_id, row in latest.items():
        if row["stage"] == "test" and row["rc"] == 0:
            ready.append((item_id, names.get(item_id, row["name"]), row["artifact"]))
    return sorted(ready)


def run_upload_ready(backlog_path, ledger_path):
    ready = upload_ready_items(backlog_path, ledger_path)
    print("== UPLOAD-READY: test rc=0 且未 uploaded ==")
    print("ready=%d" % len(ready))
    missing = 0
    for item_id, name, artifact in ready:
        exists = Path(artifact).is_file()
        if not exists:
            missing += 1
        print("- %s | %s | %s | exists=%d" % (item_id, name, artifact, int(exists)))
    print("missing_artifact=%d" % missing)
    if not ready:
        print("no_items")
    print("note=上传由主控席执行；本工具只出清单，不调用 git/push")
    return 0


def run_self_test():
    """负控：rc=1 必须 blocked；空台账 status 必须 no_items 而不是 PASS。"""
    checks = []

    def check(name, passed, detail=""):
        checks.append((name, bool(passed), detail))

    with tempfile.TemporaryDirectory(prefix="gameplay-loop-selftest-") as tmp:
        root = Path(tmp)
        engine = root / "engine"
        design = engine / "SiliconEarth" / "DESIGN"
        design.mkdir(parents=True)
        backlog_path = design / "GAMEPLAY-BACKLOG.jsonl"
        ledger_path = design / "GAMEPLAY-LOOP.jsonl"
        artifact = root / "fake-artifact.txt"
        artifact.write_text("selftest artifact\n", encoding="utf-8")

        fake_id = "SELFTEST-FAKE-01"  # 期望值写死
        fake = {"id": fake_id, "name": "自测假项", "faction": "selftest",
                "ad_assets": "none", "source": "selftest:1", "status": "todo", "why": "负控"}
        with backlog_path.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(fake, ensure_ascii=False) + "\n")

        # NC1 空台账 status：必须 no_items，且绝不能 PASS。
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            empty_code = run_status(backlog_path, ledger_path)
        empty_text = buf.getvalue()
        check("empty_ledger_no_items", "no_items" in empty_text and "VERDICT=PASS" not in empty_text,
              empty_text.strip().splitlines()[-1] if empty_text.strip() else "empty output")
        check("empty_ledger_not_green", empty_code != 0, "exit=%d" % empty_code)

        # 真实相邻前进链（rc=0），为 rc=1 负控造前置状态。
        for stage in ("idea", "design", "spec", "impl"):
            advance(fake_id, stage, str(artifact), 0, "", backlog_path, ledger_path, engine)

        # NC2 推进到 test rc=1：必须 blocked，且记原因、不可上传。
        advance(fake_id, "test", str(artifact), 1, "selftest forced failure",
                backlog_path, ledger_path, engine)
        all_rows, latest = read_ledger(ledger_path)
        check("rc1_marks_blocked", latest[fake_id]["stage"] == "blocked",
              "stage=%s" % latest[fake_id]["stage"])
        check("rc1_reason_recorded",
              latest[fake_id]["rc"] == 1 and "reason=selftest forced failure" in latest[fake_id]["note"],
              latest[fake_id]["note"])
        check("rc1_not_upload_ready", fake_id not in [x[0] for x in upload_ready_items(backlog_path, ledger_path)])

        # 从 blocked 只允许重试同一目标；rc=0 后进入 test 并出现在 upload-ready。
        advance(fake_id, "test", str(artifact), 0, "retry ok", backlog_path, ledger_path, engine)
        _, latest = read_ledger(ledger_path)
        check("retry_same_stage_ok", latest[fake_id]["stage"] == "test" and latest[fake_id]["rc"] == 0)
        check("test_rc0_upload_ready", fake_id in [x[0] for x in upload_ready_items(backlog_path, ledger_path)])

        rows_before = len(read_ledger(ledger_path)[0])  # 期望 6 行：4 前进 + rc1 + retry
        check("append_only_rows", rows_before == 6, "rows=%d expected=6" % rows_before)

        # NC3 artifact 不存在：必须拒绝且不写盘。
        try:
            advance(fake_id, "uploaded", str(root / "NO-SUCH-ARTIFACT.txt"), 0, "",
                    backlog_path, ledger_path, engine)
        except LoopError as exc:
            check("artifact_guard", "artifact_missing" in str(exc), str(exc))
        else:
            check("artifact_guard", False, "missing artifact was accepted")

        # NC4 倒退阶段必须拒绝（此时成功阶段是 test，idea/spec 均为倒退）。
        for bad_stage in ("idea", "spec"):
            try:
                advance(fake_id, bad_stage, str(artifact), 0, "", backlog_path, ledger_path, engine)
            except LoopError as exc:
                check("transition_guard_%s" % bad_stage, "illegal_transition" in str(exc), str(exc))
            else:
                check("transition_guard_%s" % bad_stage, False, "bad stage was accepted")

        # NC5 非法 rc 与未知 id 必须拒绝。
        try:
            advance(fake_id, "uploaded", str(artifact), 2, "", backlog_path, ledger_path, engine)
        except LoopError as exc:
            check("rc_guard", "invalid_rc" in str(exc), str(exc))
        else:
            check("rc_guard", False, "rc=2 was accepted")
        try:
            advance("SELFTEST-UNKNOWN", "idea", str(artifact), 0, "", backlog_path, ledger_path, engine)
        except LoopError as exc:
            check("id_guard", "unknown_id" in str(exc), str(exc))
        else:
            check("id_guard", False, "unknown id was accepted")

        check("no_write_on_reject", len(read_ledger(ledger_path)[0]) == rows_before)

        # NC7 未开工项直接报 test rc=1：可记 blocked，但 rc=0 直跳到 test 必须拒绝。
        second_id = "SELFTEST-FAKE-02"  # 期望值写死
        second = dict(fake, id=second_id, name="自测直跳假项")
        with backlog_path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(second, ensure_ascii=False) + "\n")
        try:
            advance(second_id, "test", str(artifact), 1, "direct failure",
                    backlog_path, ledger_path, engine)
            _, latest2 = read_ledger(ledger_path)
            check("direct_rc1_blocked", latest2[second_id]["stage"] == "blocked")
            check("direct_rc1_not_ready",
                  second_id not in [x[0] for x in upload_ready_items(backlog_path, ledger_path)])
        except LoopError as exc:
            check("direct_rc1_blocked", False, str(exc))
            check("direct_rc1_not_ready", False, str(exc))
        try:
            advance(second_id, "test", str(artifact), 0, "", backlog_path, ledger_path, engine)
        except LoopError as exc:
            check("skip_success_guard", "illegal_transition" in str(exc), str(exc))
        else:
            check("skip_success_guard", False, "stage skip was accepted")

        # NC6 一旦 uploaded 就从 upload-ready 消失。
        try:
            advance(fake_id, "uploaded", str(artifact), 0, "", backlog_path, ledger_path, engine)
            check("uploaded_excluded", fake_id not in [x[0] for x in upload_ready_items(backlog_path, ledger_path)])
        except LoopError as exc:
            check("uploaded_excluded", False, str(exc))

    failed = [name for name, ok, _ in checks if not ok]
    for name, ok, detail in checks:
        print("  %s %s %s" % ("OK  " if ok else "FAIL", name, detail))
    print("checks=%d failed=%d" % (len(checks), len(failed)))
    print("SELFTEST=%s" % ("FAIL" if failed else "PASS"))
    return 1 if failed else 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="gameplay_loop.py",
        description="玩法自循环：发现->论证->研发->测试->上传（append-only 台账，rc/artifact 真校验）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="示例:\n"
               "  python subsidiaries/cph4/tools/gameplay_loop.py discover\n"
               "  python subsidiaries/cph4/tools/gameplay_loop.py advance SLICE-A-REPAIR --status idea "
               "--artifact SiliconEarth/DESIGN/spec.md --rc 0\n"
               "  python subsidiaries/cph4/tools/gameplay_loop.py status\n"
               "  python subsidiaries/cph4/tools/gameplay_loop.py upload-ready\n"
               "  python subsidiaries/cph4/tools/gameplay_loop.py --self-test")
    parser.add_argument("--self-test", action="store_true", help="运行负控自测（临时目录，不碰真实台账）")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("discover", help="打印 backlog 中 todo/blocked 的可开工项")
    ap = sub.add_parser("advance", help="相邻推进一项状态并追加台账行")
    ap.add_argument("id", help="backlog 中的玩法 id")
    ap.add_argument("--status", required=True, choices=STAGES, help="目标阶段")
    ap.add_argument("--artifact", required=True, help="真实存在的产物路径（相对路径按工程根解析）")
    ap.add_argument("--rc", required=True, type=int, choices=[0, 1], help="命令返回码：0 成功，1 失败")
    ap.add_argument("--reason", default="", help="rc=1 时的失败原因，写入 note")
    sub.add_parser("status", help="看板：各状态计数 + 最近 10 项摘要")
    sub.add_parser("upload-ready", help="列出 test rc=0 且未 uploaded 的可上传项及产物路径")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.self_test:
        return run_self_test()
    if args.command is None:
        parser.print_help()
        return 2
    try:
        if args.command == "discover":
            return run_discover(BACKLOG, LEDGER)
        if args.command == "status":
            return run_status(BACKLOG, LEDGER)
        if args.command == "upload-ready":
            return run_upload_ready(BACKLOG, LEDGER)
        if args.command == "advance":
            row = advance(args.id, args.status, args.artifact, args.rc, args.reason,
                          BACKLOG, LEDGER, ENGINE)
            print("ADVANCED %s stage=%s rc=%d note=%s" % (row["id"], row["stage"], row["rc"], row["note"]))
            if row["stage"] == BLOCKED:
                print("BLOCKED=%s" % row["id"])
            return 0
    except LoopError as exc:
        print("ERROR=%s" % exc, file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    sys.exit(main())
