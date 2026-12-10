# -*- coding: utf-8 -*-
"""B16 · 1000 天长跑漂移观测的验收（小样本 --days 60）

验四件事：
  1. 副本跑完，真实世界零改动（本工作树 + 主工作树的 events.jsonl 等运行时文件 sha256 不变）；
  2. 六项指标齐全（事件类型 / positivity / 记忆 / 意图转换 / 速度 / 单调性）；
  3. 无越界（positivity 原始折叠值都在 0–100；60 天样本不判塌缩）；
  4. 报告字段与 JSON 一致（报告里每个数字锚点都能在 JSON 里对上）。

跑法：python modules/m-w2-clock/tests/test_drift_1000.py   → rc=0 全过 / 1 有失败
"""
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(MOD))  # silicon-earth/
PY = sys.executable
TOOL = os.path.join(MOD, "tools", "drift_1000.py")
REPORT = os.path.join(MOD, "docs", "DRIFT-1000D.md")
DAYS = 60

ok = True


def check(cond, msg):
    global ok
    print(("PASS  " if cond else "FAIL  ") + msg)
    ok = ok and bool(cond)


def load_tool():
    spec = importlib.util.spec_from_file_location("drift_1000_under_test", TOOL)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


tool = load_tool()

# ---- 1 先取真实世界的指纹（自己算，不信脚本自述）
trees = tool.real_trees()
before = tool.snapshot(trees)
check(len(before) > 0, "取到真实世界的运行时指纹（%d 个文件 / %d 棵树：%s）"
      % (len(before), len(trees), "、".join(l for l, _ in trees)))
check(any(k.startswith("main|") for k in before) or len(trees) == 1,
      "主工作树的运行时文件也在指纹里（找不到主树时至少覆盖本工作树）")

tmp = tempfile.mkdtemp(prefix="drift-test-")
js = os.path.join(tmp, "drift.json")
md = os.path.join(tmp, "drift.md")
p = subprocess.run([PY, TOOL, "--days", str(DAYS), "--seed", "0", "--json-out", js,
                    "--report-out", md],
                   cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
check(p.returncode == 0, "drift_1000.py --days %d rc=0%s"
      % (DAYS, "" if p.returncode == 0 else " · " + ((p.stdout or "") + (p.stderr or ""))[-300:]))
if p.returncode != 0:
    print((p.stdout or "")[-1500:])
    print((p.stderr or "")[-1500:])
    sys.exit(1)

# ---- 2 真树零改动
after = tool.snapshot(tool.real_trees())
dirty = {k: (before.get(k), after.get(k)) for k in set(before) | set(after) if before.get(k) != after.get(k)}
check(not dirty, "副本跑完真实世界零改动（%d 个运行时文件 sha256 全同）" % len(before)
      + ("" if not dirty else " · 变了：" + json.dumps(dirty, ensure_ascii=False)[:300]))

res = json.load(open(js, encoding="utf-8"))
check(res.get("isolation", {}).get("mode") == "temp-copy"
      and os.path.abspath(res["isolation"]["copy"]) != os.path.abspath(ROOT),
      "确实在临时副本里跑（%s）" % res["isolation"]["copy"])
check(res["isolation"].get("real_state_unchanged") is True, "脚本自述的真树零改动与本地复核一致")

# ---- 3 六项指标齐全
m = res.get("metrics", {})
want = {"event_types", "positivity", "memory", "intent_conversion", "speed", "monotonic"}
check(set(m) == want, "六项指标齐全：%s" % ("、".join(sorted(m))))

et = m["event_types"]
types9 = {"build", "help", "teach", "repair", "gather", "weather", "blackout", "slip", "breach"}
check(types9 <= set(et["baseline"]["counts"]) and types9 <= set(et["final"]["counts"])
      and types9 <= set(et["cumulative"]["counts"]),
      "事件类型分布覆盖九类（基线 %d 条 / 末期 %d 条 / 全程 %d 条）"
      % (et["baseline"]["total"], et["final"]["total"], et["cumulative"]["total"]))
check(abs(sum(et["cumulative"]["shares"].values()) - 1.0) < 0.01, "全程占比合计 ≈ 1")

po = m["positivity"]
check(len(po["regions"]) == 9, "九区 positivity 齐全（%d 区）" % len(po["regions"]))
check(0 <= po["baseline"]["mean"] <= 100 and 0 <= po["final"]["mean"] <= 100,
      "positivity 均值在 0–100（%s → %s）" % (po["baseline"]["mean"], po["final"]["mean"]))

me = m["memory"]
check(me["final"]["entries"] > me["baseline"]["entries"] and me["final"]["per_capita"] > 0,
      "记忆增长（%d → %d 条，人均 %s）" % (me["baseline"]["entries"], me["final"]["entries"],
                                        me["final"]["per_capita"]))

ic = m["intent_conversion"]
check(ic["cumulative"]["per_day"] > 0 and ic["cumulative"]["lines"] <= DAYS,
      "意图→事件转换率可算（累计 %d 行 / %d 天 = %s 行每天）"
      % (ic["cumulative"]["lines"], DAYS, ic["cumulative"]["per_day"]))

sp = m["speed"]
check(sp["total_sec"] > 0 and 0 < sp["sec_per_day"] < 60,
      "速度可测（%s 秒 / %d 天 = %s 秒每天）" % (sp["total_sec"], DAYS, sp["sec_per_day"]))

# ---- 4 无越界
mo = m["monotonic"]
check(not mo["out_of_range"], "无越界：%s" % (mo["out_of_range"] or "positivity 全程在 [%.1f, %.1f]"
                                             % (mo["positivity_range"]["min"], mo["positivity_range"]["max"])))
check(0 <= mo["positivity_range"]["min"] and mo["positivity_range"]["max"] <= 100, "positivity 越界判据本身有效（0–100）")
check(mo["collapse_checked"] is False and mo["collapse"] is False,
      "%d 天样本不足 200 天 → 不判塌缩（已按 min(200,天数) 记最高占比）" % DAYS)
check(res["verdict"]["out_of_range"] is False and res["verdict"]["real_state_unchanged"] is True,
      "verdict 两项结论与指标一致")

# ---- 5 报告字段与 JSON 一致
check(os.path.exists(md) and os.path.getsize(md) > 500, "报告已生成（%d 字节）" % (os.path.getsize(md) if os.path.exists(md) else 0))
text = open(md, encoding="utf-8").read()
missing = [k for k, v in res["report_anchors"].items() if str(v) not in text]
check(not missing, "报告与 JSON 的 %d 个数字锚点全对得上" % len(res["report_anchors"])
      + ("" if not missing else " · 缺：" + ",".join(missing)))
sections = ["## 结论", "### 2.1", "### 2.2", "### 2.3", "### 2.4", "### 2.5", "### 2.6", "## 4 复跑"]
lack = [s for s in sections if s not in text]
check(not lack, "报告结构完整（结论 + 六项指标 + 复跑）" + ("" if not lack else " · 缺：" + ",".join(lack)))

# 仓库里那份是 1000 天的正式报告：至少要能读、且声明了 1000 天
check(os.path.exists(REPORT), "库里报告存在：modules/m-w2-clock/subsidiaries/cph4/subsidiaries/cph4/docs/DRIFT-1000D.md")
if os.path.exists(REPORT):
    doc = open(REPORT, encoding="utf-8").read()
    check("1000" in doc and "## 结论" in doc and "### 2.6" in doc and "## 4 复跑" in doc,
          "库里报告是 1000 天版且结构齐全（%d 字节）" % os.path.getsize(REPORT))
    check("--days 1000" in doc, "库里报告给了 1000 天的复跑命令")

sys.exit(0 if ok else 1)
