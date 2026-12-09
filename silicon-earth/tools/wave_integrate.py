# -*- coding: utf-8 -*-
"""wave_integrate · 波次集成（全速节律，2026-12-04）：把功能分支逐个 --no-ff 合入当前分支，每合一个跑三闸，
红则自动退回该次合并（reset --hard 到合并前），分支保留。一条命令完成一波。

用法：python tools/wave_integrate.py feat/a feat/b ...        rc=0 全部合入 / 1 有分支被退回
三闸=validate + 本线测试集（test_agent_core / test_intent_loop / test_opportunities / test_director / ugc_package_check / engine_base_check 存在的才跑）
+ sim_test（--full 时）。"""
import json
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
REPO = os.path.abspath(os.path.join(ROOT, ".."))
GATES = [["python", "tools/world_ops.py", "validate"],
         ["python", "tools/sim_test.py"],
         ["python", "modules/m-p1-resident/tests/test_agent_core.py"],
         ["python", "modules/m-p1-resident/tests/test_intent_loop.py"],
         ["python", "modules/m-p1-resident/tests/test_opportunities.py"],
         ["python", "modules/m-v3-interact/tests/test_director.py"],
         ["python", "tools/ugc_package_check.py"],
         ["python", "tools/adoption_check.py"],
         ["python", "modules/m-p1-resident/tests/test_codex.py"],
         ["python", "modules/m-p1-resident/tests/test_rituals.py"],
         ["python", "modules/m-p1-resident/tests/test_ritual_event.py"],
         ["python", "modules/m-w3-settle/tests/test_supply.py"],
         ["python", "modules/m-b1-output/tests/test_chronicle.py"],
         ["python", "modules/m-b1-output/tests/test_daily.py"],
         ["python", "modules/m-p1-resident/tests/test_wave3_factions.py"],
         ["python", "modules/m-b4-billing/tests/test_ledger.py"],
         ["python", "modules/m-b4-billing/tests/test_order_entry.py"],
         ["python", "modules/m-b4-billing/tests/test_pricing.py"],
         ["python", "modules/m-b3-archive/tests/test_archive.py"],
         ["python", "modules/m-b3-archive/tests/test_yearbook.py"],
         ["python", "modules/m-v3-interact/tests/test_memory_chain.py"],
         ["python", "modules/m-v3-interact/tests/test_multi_player.py"],
         ["python", "modules/m-w4-history/tests/test_history.py"],
         ["python", "modules/m-r2-translate/tests/test_lexicon.py"],
         ["python", "modules/m-f2-service/tests/test_today.py"]]
# 注：engine_base_check 的"包内快照与世界同日"是产物新鲜度检查（世界每 10 分钟推进，包永远是昨天的），
# 属于每日路线里的"重建"项，不作为代码合并闸。


def run(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def gates(full):
    bad = []
    for g in GATES:
        path = os.path.join(ROOT, g[1])
        if not os.path.exists(path):
            continue
        rc, out = run(g, ROOT)
        if rc != 0:
            bad.append("%s rc=%d %s" % (g[1], rc, out.strip()[-160:]))
    if full and not bad:
        rc, out = run(["python", "tools/sim_test.py"], ROOT)
        if rc != 0:
            bad.append("sim_test rc=%d %s" % (rc, out.strip()[-200:]))
    return bad


def lane_overlaps(only):
    """合入前先问车道看板：要合的这条分支，有没有和别的在飞分支改同一个文件。
    撞车就不合——先收口，再排队（否则合并当场冲突，回滚成本更高）。返回 {branch: 说明}。"""
    rc, out = run(["python", "tools/lanes.py", "--json"], ROOT)
    try:
        # 只认第一段 JSON：看板后面可能跟 stderr 的杂音，整串 json.loads 会因 Extra data 失败
        board, _ = json.JSONDecoder().raw_decode(out[out.index("{"):])
    except Exception:
        return {}   # 看板算不出来不拦人：闸还照跑
    bad = {}
    for c in board.get("conflicts") or []:
        for side, other in ((c.get("a"), c.get("b")), (c.get("b"), c.get("a"))):
            if side in only:
                bad[side] = "与 %s 撞车 %d 个文件（例：%s）" % (other, c.get("count"), "、".join((c.get("files") or [])[:2]))
    return bad


def main(argv):
    full = "--full" in argv
    branches = [a for a in argv if not a.startswith("--")]
    if not branches:
        print(__doc__)
        return 2
    clashes = lane_overlaps(set(branches))
    _, head = run(["git", "rev-parse", "HEAD"], REPO)
    base = head.strip()
    failed = []
    for b in branches:
        if b in clashes:
            failed.append((b, clashes[b]))
            print("✗ %s 先别合：%s" % (b, clashes[b]))
            continue
        rc, out = run(["git", "merge", "--no-ff", "-q", b, "-m", "merge: %s into silicon-earth (wave integration)" % b], REPO)
        if rc != 0:
            run(["git", "merge", "--abort"], REPO)
            failed.append((b, "merge conflict: " + out.strip()[-200:]))
            print("✗ %s 合并冲突，已中止" % b)
            continue
        bad = gates(full)
        if bad:
            run(["git", "reset", "--hard", base], REPO)
            run(["git", "clean", "-fdq", "-e", "!*.log"], os.path.join(REPO, "silicon-earth"))
            failed.append((b, "; ".join(bad)))
            print("✗ %s 三闸红，已退回：%s" % (b, bad[0][:160]))
            continue
        _, head = run(["git", "rev-parse", "HEAD"], REPO)
        base = head.strip()
        print("✓ %s 合入并通过三闸 → %s" % (b, base[:9]))
    run(["python", "tools/lanes.py"], ROOT)   # 合完刷新车道看板（信息同步别等下一轮）
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
