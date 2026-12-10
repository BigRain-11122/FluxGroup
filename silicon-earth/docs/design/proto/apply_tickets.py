# -*- coding: utf-8 -*-
"""DESIGN/proto/apply_tickets.py · 把页面导出的动作票交给世界 v1

## 它补的是哪一段

`entry.html` 是 file:// 快照，点「帮」只能出回执，写不了盘。所以回执里给一张**票**
（`ticket-<P编号>-d<天>-<票尾>.json`，落在浏览器下载目录）。这个脚本把票交给
`tools/act.py`——真正写事件流、派生记忆、重算结算的仍然是那一个工具，本脚本不复制它的逻辑。

## 边界（刻意不做）

· 不改 `tools/act.py`、不改 `modules/**`：本脚本只调用，不实现。
· 默认是**干跑**：只打印将要发生什么，一个字节都不写。要真写必须显式 `--write`。
· `--write` 的连招顺序照 `tools/advance.py`：事件（act.py）→ 记忆（居民 CLI derive）→ 结算（settle.py）→ 页面（build_entry.py）。
  少跑后两步，票就只兑现了事件那一条：被帮的人没记住、区里数值没动。
· 只认 `act: "help"`：问要新的 given 事件类型（契约变更）、记按 ENTRY-v1 只写你的册子（不进事件流），
  这两种票会被明确挡下并说明原因，不静默丢弃。

## 用法

    python DESIGN/proto/apply_tickets.py                       # 干跑，扫下载目录
    python DESIGN/proto/apply_tickets.py --dir D:\\somewhere     # 指定票所在目录（可多次）
    python DESIGN/proto/apply_tickets.py --write               # 真写，写完自动重建页面
    python DESIGN/proto/apply_tickets.py --write --no-rebuild   # 真写但先不重建
    python DESIGN/proto/apply_tickets.py --rebuild              # 只重建页面

幂等：票号 `ticket` 是键，记在台账里（默认 `%LOCALAPPDATA%\\silicon-world\\tickets-applied.json`）。
同一张票应用两次，第二次直接跳过——不写第二条事件。

退出码：0 全部成功或无事可做；1 有票失败；2 参数错误。
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))  # silicon-earth
ACT = os.path.join(ROOT, "tools", "act.py")
# 事件不是全部：记忆与结算都是从事件流派生的（顺序照 tools/advance.py）。
# 只追加事件就报"应用成功"，是被帮的人没记住、区里数值也没动（第 79 轮实测 act.py --verify 判两条 FAIL）。
RESIDENT_CLI = os.path.join(ROOT, "modules", "m-p1-resident", "cli.py")
SETTLE = os.path.join(ROOT, "modules", "m-w3-settle", "settle.py")
BUILD = os.path.join(HERE, "build_entry.py")
PEOPLE = os.path.join(ROOT, "modules", "m-p1-resident", "data", "people.json")

PID_RE = re.compile(r"^P\d{4,}$")   # 四位起步：第 10000 个人以后照样过（\d{4} 会在 9999 处断崖）
RID_RE = re.compile(r"^R\d{2}$")
EID_RE = re.compile(r"\b(E\d{4,})\b")


def _out():
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")


def default_ledger():
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    return os.path.join(base, "silicon-world", "tickets-applied.json")


def default_dirs():
    """票只会出现在两个地方：浏览器下载目录，或人手放进 proto/tickets/"""
    cands = [os.path.expanduser("~/Downloads"), os.path.join(HERE, "tickets")]
    return [p for p in cands if os.path.isdir(p)]


def read_json(p, default):
    if not os.path.exists(p):
        return default
    try:
        with open(p, encoding="utf-8") as f:
            v = json.load(f)
    except Exception as e:
        print("  ! 台账读不动（按空的走）：%s" % e)
        return default
    return v if isinstance(v, dict) else default


def write_json(p, obj):
    d = os.path.dirname(p)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)


def parse_ticket(path):
    """返回 (票, 出错原因)。票必须能独立看懂，不靠文件名。"""
    try:
        with open(path, encoding="utf-8") as f:
            t = json.load(f)
    except Exception as e:
        return None, "读不动：%s" % e
    if not isinstance(t, dict):
        return None, "不是一个对象"
    if t.get("v") != 1:
        return None, "版本不对：v=%r（只认 1）" % (t.get("v"),)
    tid = t.get("ticket")
    if not isinstance(tid, str) or not tid.strip():
        return None, "缺票号（ticket）——没有票号就不能去重"
    act = t.get("act")
    if act != "help":
        if act in ("ask", "mark"):
            return None, "「%s」还没接世界：问等新的 given 事件类型，记只写你的册子（设计如此）" % act
        return None, "不认识的动作：%r" % (act,)
    pid = t.get("person")
    if not isinstance(pid, str) or not PID_RE.match(pid):
        return None, "人编号不像 P####：%r" % (pid,)
    rid = t.get("region")
    if not isinstance(rid, str) or not RID_RE.match(rid):
        return None, "区编号不像 R##：%r" % (rid,)
    day = t.get("day")
    if not isinstance(day, int) or not (1 <= day <= 1000000):
        return None, "天数不成立：%r" % (day,)
    return t, None


def region_of():
    """人 → 他真实所在的区。票是浏览器里生成的，可以被改，落盘前按盘上的事实核一次。"""
    try:
        with open(PEOPLE, encoding="utf-8") as f:
            ppl = json.load(f).get("people", [])
    except Exception as e:
        print("  ! 人册读不动（跳过对区校验）：%s" % e)
        return None
    return {p.get("id"): p.get("region_id") for p in ppl if isinstance(p, dict)}


def run(cmd):
    """子进程一律读干净再返回：capture_output 会读完管道，不会写满死锁。"""
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True)
    return p.returncode, (p.stdout or b"").decode("utf-8", "replace").strip(), \
        (p.stderr or b"").decode("utf-8", "replace").strip()


def build_cmd(a):
    """重建页面时把台账路径带上：页面要靠它销掉本机预演的那一笔（不然票应用后双计）。
       默认台账不传也行（两边默认路径一致），但 --ledger 改过的必须跟着走，否则页面读到的是另一本账。"""
    cmd = [sys.executable, BUILD]
    if getattr(a, "ledger", None):
        cmd += ["--ledger", a.ledger]
    return cmd


def collect(dirs):
    seen, out = set(), []
    for d in dirs:
        if not os.path.isdir(d):
            continue
        for name in sorted(os.listdir(d)):
            if not (name.startswith("ticket-") and name.lower().endswith(".json")):
                continue
            p = os.path.join(d, name)
            key = os.path.abspath(p)
            if key in seen:
                continue
            seen.add(key)
            out.append(p)
    return out


def main():
    _out()
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", action="append", default=[], help="票所在目录，可多次；不给就扫下载目录")
    ap.add_argument("--write", action="store_true", help="真写进事件流（默认干跑）")
    ap.add_argument("--no-rebuild", action="store_true", help="真写后不重建 entry.html（记忆与结算照跑）")
    ap.add_argument("--rebuild", action="store_true", help="只重建页面")
    ap.add_argument("--ledger", default=None, help="台账路径，默认 %%LOCALAPPDATA%%\\silicon-world\\tickets-applied.json")
    a = ap.parse_args()

    if a.rebuild:
        rc, out, err = run(build_cmd(a))
        print(out or err)
        return rc

    if not os.path.exists(ACT):
        print("✗ 找不到 %s" % ACT, file=sys.stderr)
        return 2

    dirs = a.dir or default_dirs()
    files = collect(dirs)
    ledger_path = a.ledger or default_ledger()
    ledger = read_json(ledger_path, {})

    print("票目录：%s" % ("；".join(dirs) if dirs else "（没有可扫的目录）"))
    print("台账：%s" % ledger_path)
    print("模式：%s" % ("真写" if a.write else "干跑（一个字节都不写）"))
    print("找到 %d 张票" % len(files))

    if not files:
        print("· 没有票可应用。页面里点「下载这张票」，票会落在浏览器下载目录。")
        return 0

    applied, skipped, failed = 0, 0, 0
    where = region_of()
    for path in files:
        name = os.path.basename(path)
        t, err = parse_ticket(path)
        if err:
            print("  – %s：%s" % (name, err))
            skipped += 1
            continue
        tid = t["ticket"]
        if tid in ledger:
            rec = ledger.get(tid) or {}
            print("  = %s：已经应用过（%s%s），跳过" % (
                name, rec.get("eid") or "无事件号",
                "，第 %s 天" % rec.get("day") if rec.get("day") else ""))
            skipped += 1
            continue
        if where is not None:
            real = where.get(t["person"])
            if real is None:
                print("  – %s：世界里没有这个人 %s" % (name, t["person"]))
                skipped += 1
                continue
            if real != t["region"]:
                print("  – %s：票上说 %s，%s 其实在 %s（票被改过或过期）"
                      % (name, t["region"], t["person"], real))
                skipped += 1
                continue

        cmd = [sys.executable, ACT, "--act", "help", "--person", t["person"]]
        if not a.write:
            cmd.append("--dry-run")
        rc, out, err = run(cmd)
        head = "%s → %s（%s · 第 %d 天）" % (name, t["person"], t.get("where") or t["region"], t["day"])
        if rc != 0:
            why = ((err or out).splitlines() or ["（没有输出）"])[0]
            print("  ✗ %s：act.py rc=%d · %s" % (head, rc, why))
            failed += 1
            continue
        m = EID_RE.search(out)
        eid = m.group(1) if m else None
        if a.write:
            ledger[tid] = {"eid": eid, "day": t["day"], "person": t["person"],
                           "region": t["region"], "at": time.strftime("%Y-%m-%d %H:%M:%S")}
            write_json(ledger_path, ledger)
            print("  ✓ %s：%s" % (head, eid or "（act.py 没报事件号）"))
            applied += 1
        else:
            print("  · %s：将写入 %s" % (head, eid or "一条 help 事件"))
            applied += 1

    print("小计：%d 张可应用 · %d 张跳过 · %d 张失败" % (applied, skipped, failed))

    if a.write and applied:
        # 派生两腿：不跑就不是"应用"，只是往事件流里塞了一行。
        # 顺序照 tools/advance.py（事件 → 记忆 → 结算 → 总览），这里把总览换成页面重建。
        for args, label in (([RESIDENT_CLI, "derive"], "记忆派生"), ([SETTLE], "结算")):
            # run() 不收裸脚本路径：必须显式带解释器，否则 Windows 直接 CreateProcess 一个 .py
            rc, out, err = run([sys.executable, *args])
            if rc != 0:
                print("✗ %s失败：事件已经落盘，但派生没跟上。" % label, file=sys.stderr)
                print((out or err)[-500:], file=sys.stderr)
                print("  补跑：python modules/m-p1-resident/cli.py derive → python modules/m-w3-settle/settle.py → "
                      "python DESIGN/proto/build_entry.py", file=sys.stderr)
                return 1
            print("· %s：%s" % (label, ((out or err).splitlines() or [""])[0]))
        if not a.no_rebuild:
            rc, out, err = run(build_cmd(a))
            print(out or err)
            if rc != 0:
                print("✗ 重建失败：页面还是旧的", file=sys.stderr)
                return 1
        print("· 重开 entry.html，今天的事已经换成这一次。")
    elif not a.write and applied:
        print("· 干跑不落盘。确认无误后加 --write 再跑一次。")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
