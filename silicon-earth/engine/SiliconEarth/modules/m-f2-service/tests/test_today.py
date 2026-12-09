# -*- coding: utf-8 -*-
"""B5 验收 · 只读世界当日视图 /today（m-f2-service）。

判据（rc 0 全过 / 1 有失败）：
  1. 契约：返回 {day, seq, regions, events_today, counts, generated_from} 六键
  2. 时钟：day / seq 与 time.json 一致
  3. 区域：九区齐全，每条 {id, name, state, positivity}
  4. 事件：events_today 只含当日（day == 今天），字段 {id, type, text, region_id}
  5. 计数：events / regions / growing / stalled 与数据一致
  6. 指纹：generated_from 的 time_sha8 / state_sha8 = 对应文件 sha256 前 8 位
  7. 确定性：两次调用逐字节一致（无时间戳）
  8. 只读：跑前后被读文件 sha256 不变
  9. 容错：缺 time.json → {"error": ...} 且不抛栈
 10. HTTP：GET /today 200 且 JSON 可解析；GET /nope 404；POST /today 405；
         服务在子进程里起、port=0 取随机端口、测完关掉
全部在临时副本里跑，不碰真实世界。
"""
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SERVICE = os.path.abspath(os.path.join(HERE, ".."))
SCRIPT = os.path.join(SERVICE, "src", "today.py")

ok = True


def check(cond, msg):
    global ok
    print(("PASS  " if cond else "FAIL  ") + msg)
    ok = ok and bool(cond)


def digest(path):
    if not os.path.exists(path):
        return None
    sha = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            sha.update(chunk)
    return sha.hexdigest()


REGIONS = [
    {"id": "R01", "name": "协议洲", "positivity": 83, "state": "growing", "events": 2},
    {"id": "R02", "name": "产能洲", "positivity": 79, "state": "growing", "events": 1},
    {"id": "R03", "name": "法规洲", "positivity": 70, "state": "growing", "events": 0},
    {"id": "R04", "name": "能量洲", "positivity": 67, "state": "repairing", "events": 0},
    {"id": "R05", "name": "资本洲", "positivity": 57, "state": "repairing", "events": 0},
    {"id": "R06", "name": "新洲", "positivity": 86, "state": "growing", "events": 0},
    {"id": "R07", "name": "裂谷", "positivity": 29, "state": "dispersing", "events": 1},
    {"id": "R08", "name": "封锁区", "positivity": 39, "state": "dispersing", "events": 0},
    {"id": "R09", "name": "边境", "positivity": 20, "state": "stalled", "events": 0},
]
TIME = {"version": "1.1", "day": 42, "seq": 5}
EVENTS = [
    {"id": "E0001", "day": 41, "region_id": "R01", "type": "help", "text": "昨天的事", "weights": {"positive": 1, "cost": 0}},
    {"id": "E0002", "day": 41, "region_id": "R02", "type": "build", "text": "昨天的另一件", "weights": {"positive": 1, "cost": 0}},
    {"id": "E0003", "day": 40, "region_id": "R07", "type": "weather", "text": "前天的事", "weights": {"positive": 0, "cost": 1}},
    {"id": "E0004", "day": 42, "region_id": "R01", "type": "build", "text": "今天建成了一条街", "weights": {"positive": 1, "cost": 0}},
    {"id": "E0005", "day": 42, "region_id": "R07", "type": "slip", "text": "今天手滑了", "weights": {"positive": 0, "cost": 1}},
]


def build_world(root):
    """在 root 下铺一份自洽的最小世界（clock / events / settle）。"""
    clock_dir = os.path.join(root, "modules", "m-w2-clock", "data")
    settle_dir = os.path.join(root, "modules", "m-w3-settle", "data")
    os.makedirs(clock_dir, exist_ok=True)
    os.makedirs(settle_dir, exist_ok=True)
    time_path = os.path.join(clock_dir, "time.json")
    events_path = os.path.join(clock_dir, "events.jsonl")
    state_path = os.path.join(settle_dir, "state.json")
    with open(time_path, "w", encoding="utf-8", newline="\n") as stream:
        json.dump(TIME, stream, ensure_ascii=False, indent=2)
    with open(events_path, "w", encoding="utf-8", newline="\n") as stream:
        for event in EVENTS:
            stream.write(json.dumps(event, ensure_ascii=False) + "\n")
    with open(state_path, "w", encoding="utf-8", newline="\n") as stream:
        json.dump({"version": "1.1", "day": TIME["day"], "regions": REGIONS},
                  stream, ensure_ascii=False, indent=2)
    return time_path, events_path, state_path


spec = importlib.util.spec_from_file_location("today_view", SCRIPT)
tv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tv)

with tempfile.TemporaryDirectory(prefix="today-test-") as root:
    time_path, events_path, state_path = build_world(root)
    watched = (time_path, events_path, state_path)
    before = {path: digest(path) for path in watched}

    # ───────────── 1 契约 ─────────────
    view = tv.today(root=root)
    check(set(view) == {"day", "seq", "regions", "events_today", "counts", "generated_from"},
          "契约六键齐全（%s）" % sorted(view))

    # ───────────── 2 时钟 ─────────────
    check(view["day"] == TIME["day"] and view["seq"] == TIME["seq"],
          "day/seq 与 time.json 一致（%d/%d）" % (view["day"], view["seq"]))

    # ───────────── 3 区域 ─────────────
    check(isinstance(view["regions"], list) and len(view["regions"]) == 9,
          "九区齐全（%d）" % len(view["regions"]))
    check(all(set(region) == {"id", "name", "state", "positivity"} for region in view["regions"]),
          "每条区域字段 = {id,name,state,positivity}")
    check([region["id"] for region in view["regions"]] == ["R%02d" % i for i in range(1, 10)],
          "区域按 R01..R09 顺序")

    # ───────────── 4 事件只含当日 ─────────────
    today_ids = [event["id"] for event in view["events_today"]]
    check(today_ids == ["E0004", "E0005"], "events_today 只含当日（%s）" % today_ids)
    check(all(set(event) == {"id", "type", "text", "region_id"} for event in view["events_today"]),
          "每条事件字段 = {id,type,text,region_id}")
    check("E0001" not in today_ids and "E0003" not in today_ids, "往日事件被排除")

    # ───────────── 5 计数 ─────────────
    counts = view["counts"]
    expected_growing = sum(1 for r in REGIONS if r["state"] == "growing")
    expected_stalled = sum(1 for r in REGIONS if r["state"] == "stalled")
    check(counts == {"events": 2, "regions": 9, "growing": expected_growing, "stalled": expected_stalled},
          "counts 与数据一致（%s）" % counts)

    # ───────────── 6 指纹 ─────────────
    check(view["generated_from"]["time_sha8"] == digest(time_path)[:8], "time_sha8 = time.json 前 8 位")
    check(view["generated_from"]["state_sha8"] == digest(state_path)[:8], "state_sha8 = state.json 前 8 位")

    # ───────────── 7 确定性 ─────────────
    raw1 = json.dumps(tv.today(root=root), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    raw2 = json.dumps(tv.today(root=root), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    check(raw1 == raw2, "确定性：两次调用逐字节一致")

    # ───────────── 8 只读 ─────────────
    after = {path: digest(path) for path in watched}
    check(before == after, "只读：跑前后被读文件 sha256 不变")

    # ───────────── 9 缺 time.json 不抛 ─────────────
    with tempfile.TemporaryDirectory(prefix="today-missing-") as empty:
        # 只铺 settle，缺 clock/time.json
        os.makedirs(os.path.join(empty, "modules", "m-w3-settle", "data"), exist_ok=True)
        with open(os.path.join(empty, "modules", "m-w3-settle", "data", "state.json"),
                  "w", encoding="utf-8") as stream:
            json.dump({"version": "1.1", "day": 1, "regions": []}, stream)
        try:
            missing = tv.today(root=empty)
            raised = False
        except Exception:  # noqa: BLE001 - 明确断言「不抛」
            missing, raised = None, True
        check(not raised, "缺 time.json 不抛栈")
        check(isinstance(missing, dict) and isinstance(missing.get("error"), str) and missing["error"],
              "缺 time.json → {error: ...}（%s）" % (missing or {}).get("error", "")[:40])

    # ───────────── 10 只读 HTTP（子进程 + 随机端口）─────────────
    proc = subprocess.Popen(
        [sys.executable, SCRIPT, "--serve", "--port", "0", "--root", root],
        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
        encoding="utf-8", errors="replace",
    )
    try:
        banner = proc.stderr.readline()
        match = re.search(r"127\.0\.0\.1:(\d+)", banner or "")
        check(bool(match), "服务在子进程里起来并报出随机端口（%s）" % (banner or "").strip())
        port = int(match.group(1)) if match else 0
        base_url = "http://127.0.0.1:%d" % port

        with urllib.request.urlopen(base_url + "/today", timeout=5) as response:
            body = response.read().decode("utf-8")
            check(response.getcode() == 200, "GET /today → 200")
            check(response.headers.get("Cache-Control") == "no-store", "GET /today 带 Cache-Control: no-store")
        served = json.loads(body)
        check(served["day"] == TIME["day"] and served["counts"]["events"] == 2,
              "GET /today 返回可解析 JSON 且内容正确（day=%d）" % served["day"])

        try:
            urllib.request.urlopen(base_url + "/nope", timeout=5)
            nope_code = 200
        except urllib.error.HTTPError as exc:
            nope_code = exc.code
        check(nope_code == 404, "GET /nope → 404（%d）" % nope_code)

        try:
            urllib.request.urlopen(urllib.request.Request(base_url + "/today", data=b"", method="POST"), timeout=5)
            post_code = 200
        except urllib.error.HTTPError as exc:
            post_code = exc.code
        check(post_code == 405, "POST /today → 405（%d）" % post_code)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
        if proc.stderr:
            proc.stderr.close()
        check(proc.poll() is not None, "测完服务已关掉")

print("\n结果：" + ("全过" if ok else "有失败"))
sys.exit(0 if ok else 1)
