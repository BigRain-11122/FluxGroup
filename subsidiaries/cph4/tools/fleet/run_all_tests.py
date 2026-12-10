#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""run_all_tests.py - 全量测试总入口（一条命令跑完所有可跑的层）。

分层（由快到慢，任一层失败就继续跑完再汇总，不中断取证）：
  L0 回归用例      regression.py（历史故障固化的 RG-*，含负控）
  L1 单元自检      各工具 --self-test（21 套）
  L2 场景          station_qa（12 工况）/ fleet_rehearsal（14 场景）
  L3 一致性        integrity_check（17 项）/ situation_audit（情况台账）
  L4 总评分        quality_score（六维 100 分，外部阻塞单列）

纪律：
  - 每条都记录 rc、耗时、尾部输出；失败项单独列出并带修复提示
  - 不隐藏 SKIP：谁能跑谁不能跑都要写出来
  - 只读为主；唯一会写盘的是各套自检自己的临时目录
用法：
  python3 subsidiaries/cph4/tools/fleet/run_all_tests.py                 # 全量
  python3 subsidiaries/cph4/tools/fleet/run_all_tests.py --layer L0,L1    # 只跑指定层
  python3 subsidiaries/cph4/tools/fleet/run_all_tests.py --json
Exit: 0 全绿；1 有失败
"""
import argparse
import json
import os
import subprocess
import sys
import time

def _fg_root():
    """仓库根：向上找 .git（2026-12-09 两条线重排后不再数点点）。"""
    import subprocess as _s
    try:
        o = _s.run(["git", "rev-parse", "--show-toplevel"],
                   cwd=os.path.dirname(os.path.abspath(__file__)),
                   capture_output=True, text=True)
        if o.returncode == 0 and o.stdout.strip():
            return o.stdout.strip().replace("/", os.sep)
    except Exception:
        pass
    return os.path.dirname(os.path.abspath(__file__))
ROOT = _fg_root()
TOOLS = os.path.join(ROOT, "subsidiaries", "cph4", "tools", "fleet")

# kind: "check" = 返回码必须 0；"report" = 只要跑通即可（rc 0/1 都是正常判决，
# 例如情况台账有 OPEN 项、总评分有扣分项——那是状态，不是工具坏了）
CASES = [
    # (层, 名称, 脚本, 附加参数)
    ("L0", "回归用例 RG-*", "regression.py", []),
    ("L1", "shards 分片/锁", "station_shards.py", ["--self-test"]),
    ("L1", "drive 自驱", "station_drive.py", ["--self-test"]),
    # 2026-11-12：单轮自检照不到"多轮×多分片×新旧格式"的缺陷（重复建卡、僵尸卡、
    # 执行体失联）。这一套专门跑连续工况，每条关键断言都配负控。
    ("L2", "chain 全链路工况", "chain_cases.py", []),
    ("L1", "social risk 风险标注", "social_risk.py", ["--self-test"]),
    ("L1", "social topics 选题", "social_topics.py", ["--self-test"]),
    ("L1", "res_alloc 资源仲裁/平台租约", "res_alloc.py", ["--self-test"]),
    ("L1", "account_plan 开号清单对账", "account_plan.py", ["--self-test"]),
    ("L1", "deai 去AI感闸（104 词分级）", "deai_check.py", ["--self-test"]),
    ("L1", "gzh_topics 选题可兑现判据", "gzh_topics.py", ["--self-test"]),
    ("L1", "gzh_quality 长文质量闸", "gzh_quality.py", ["--self-test"]),
    # 2026-11-29 重构：状态机与闸收成唯一入口，两者都必须自带正控与负控
    ("L1", "gzh_core.state 八阶段状态机", "gzh_core/state.py", ["--selftest"]),
    ("L1", "gzh_core.gates 唯一闸入口", "gzh_core/gates.py", []),
    ("L1", "gzh_core.metrics 唯一指标源", "gzh_core/metrics.py", ["--selftest"]),
    ("L1", "gzh_core.runner 唯一调度", "gzh_core/runner.py", ["--selftest"]),
    ("L1", "gzh.py CLI 唯一入口", "gzh.py", ["--selftest"]),
    # 资源护栏：阈值必须按本机 swap 总量收口（4GB 机器上 8GB 的线永远碰不到）
    ("L1", "fleet governor 资源护栏", "fleet_governor.py", ["--self-test"]),
    # CPU 车道：governor 喊 CPU-WORK 时的执行体（此前这个信号没有消费方）
    ("L1", "cpu lane CPU 活执行体", "cpu_lane.py", ["--selftest"]),
    ("L1", "gzh_score 单篇 100 分口径", "gzh_score.py", ["--selftest"]),
    # 2026-12-01：打磨不再只是"重排"，加了定点删改 + 分层验收/回滚
    ("L1", "gzh_polish 定点打磨与回滚", "gzh_polish.py", ["--selftest"]),
    ("L1", "gzh_shift 7x24 班次（单例/暂停/挑活）", "gzh_shift.py", ["--self-test"]),
    ("L1", "gzh_retro 复盘（零收获入结论）", "gzh_retro.py", ["--self-test"]),
    ("L1", "gzh_roster 智能体名册（执行体/节拍/证据）", "gzh_roster.py", ["--self-test"]),
    ("L1", "gzh_images_fetch 真实图源（授权/相关性/留空）", "gzh_images_fetch.py", ["--self-test"]),
    ("L1", "gzh_e2e 十篇闭环（选题/命名/不重跑）", "gzh_e2e.py", ["--self-test"]),
    ("L1", "eval_trend 训练趋势账", "eval_trend.py", ["--self-test"]),
    ("L1", "seg_policy 按段车道策略", "seg_policy.py", ["--self-test"]),
    ("L1", "train_pipeline 训练后评测", "train_pipeline.py", ["--self-test"]),
    ("L1", "reply_tick 回复观众", "reply_tick.py", ["--self-test"]),
    ("L1", "own_videos 自有作品清单", "own_videos.py", ["--self-test"]),
    ("L1", "compute offer 算力商品", "compute_offer.py", ["--self-test"]),
    ("L1", "storage 存储分级", "storage_curator.py", ["--self-test"]),
    ("L1", "copy 合规闸", "copy_compliance.py", ["--self-test"]),
    ("L1", "fleet control 群控", "fleet_control.py", ["--self-test"]),
    ("L1", "fleet brief 简报", "fleet_brief.py", ["--self-test"]),
    ("L1", "voice train 话术度量", "voice_train.py", ["--self-test"]),
    # 本地模型产出侧：事实由规则分桶、模型只写不带数字的解读，数字由代码从源卡注入
    ("L1", "recon recipe 配方", "recon_recipe.py", ["--self-test"]),
    ("L1", "recon analysis 拆解", "recon_analysis.py", ["--self-test"]),
    # 改善台账：扫描真实事实 -> 合并 -> 校验。rc=1 表示还有待办（正常状态），
    # 只有 rc=2（假完成/证据缺失）才是问题，所以按 report 型跑。
    ("L3", "improve 改善台账", "improve_drive.py", ["--check"], "report"),
    # 主控职责履行：每项必须有执行体、有证据、在周期内。红=有职责没履行。
    ("L3", "duties 主控职责履行", "duties_audit.py", []),
    # 机队闭环验收：有回执但产物/哈希对不上才算红（假完成）；没产出只是 IDLE。
    ("L3", "loop 闭环验收", "fleet_loop_verify.py", []),
    ("L1", "panel 评审团", "panel_review.py", ["--self-test"]),
    ("L1", "agent 席位", "agent_team.py", ["--self-test"]),
    ("L1", "local loop 本地闭环", "local_loop_check.py", ["--self-test"]),
    ("L1", "view 一屏", "fleet_view.py", ["--self-test"]),
    ("L1", "cmd 命令面", "fleet_cmd.py", ["--self-test"]),
    ("L1", "work matrix 颗粒度", "work_matrix.py", ["--selftest"]),
    ("L1", "drama rules 漫剧闸", "drama_rules.py", ["--self-test"]),
    ("L1", "voice gate 语感", "voice_gate.py", ["--selftest"]),
    ("L1", "make index 索引", "make_index.py", ["--self-test"]),
    ("L1", "os matrix 跨系统", "os_matrix.py", ["--self-test"]),
    ("L1", "cpu alloc 分配", "cpu_alloc.py", ["--self-test"]),
    # 养号线：这四件此前一条都没进回归，等于养号线没有回归保护
    ("L1", "social loop 自驱环路", "social_loop.py", ["--self-test"]),
    ("L1", "social 24x7 闭环", "social_24x7.py", ["--self-test"]),
    ("L1", "adapter router 选件", "adapter_router.py", ["--self-test"]),
    ("L3", "train eval 分段评测", "train_eval.py", ["--self-test"]),
    ("L1", "env probe 环境采集", "env_probe.py", ["--self-test"]),
    ("L1", "env align 环境对齐", "env_align.py", ["--self-test"]),
    ("L1", "fleet doc 文档生成", "fleet_doc.py", ["--self-test"]),
    ("L1", "compute alloc 算力调度", "compute_alloc.py", ["--self-test"]),
    ("L1", "mac hygiene 本机体检", "mac_hygiene.py", ["--self-test"]),
    ("L1", "brain stress 端点阶梯", "brain_stress.py", ["--mode", "ladder"]),
    ("L1", "quality score 评分器", "quality_score.py", ["--self-test"]),
    ("L1", "self loop 回环", "self_loop.py", ["--self-test"]),
    ("L1", "condition matrix 环境矩阵", "condition_matrix.py", ["--self-test"]),
    ("L1", "parallel sim 并发模型", "parallel_sim.py", ["--self-test"]),
    ("L1", "cmd latency 命令通道", "cmd_latency.py", ["--self-test"]),
    ("L1", "docs curate 文档整理", "docs_curate.py", ["--self-test"]),
    ("L1", "automation plan 排班校验", "automation_plan.py", ["--self-test"]),
    ("L1", "identity 身份唯一权威", "fleet_identity.py", ["--self-test"]),
    ("L1", "state machine 状态机权威", "state_machine.py", ["--self-test"]),
    ("L1", "drive agent 执行体生成", "install_drive_agent.py", ["--self-test"]),
    ("L1", "automation runner 调度器", "automation_runner.py", ["--self-test"]),
    ("L2", "工况 QA 12 例", "station_qa.py", []),
    ("L2", "鲁棒性 10 例", "robustness_suite.py", []),
    ("L2", "养号判据守卫（改坏必翻）", "social_guard.py", ["--self-test"]),
    ("L2", "职责审计断言引擎", "agent_audit.py", ["--self-test"]),
    ("L2", "统一内存判据（换页必红）", "mem_probe.py", ["--self-test"]),
    ("L2", "反思/审查/迭代/创新判据", "evolve_audit.py", ["--self-test"]),
    ("L2", "出稿闭环压测 2 轮", "loop_test.py", ["--rounds", "2"]),
    ("L2", "训练让路（真停真续）", "train_forever.py", ["--self-test-yield"]),
    ("L2", "条件矩阵 80 格", "condition_matrix.py", ["--rounds", "2"]),
    ("L2", "并发争用模型", "parallel_sim.py", ["--hours", "1"]),
    # 可达性受真实机器开关影响（外部状态），按 report 处理：只要求跑通，判决写进输出
    ("L2", "命令下发延迟", "cmd_latency.py", [], "report"),
    ("L2", "预演 14 场景", "fleet_rehearsal.py", []),
    ("L3", "一致性 17 项", "integrity_check.py", []),
    ("L3", "情况台账", "situation_audit.py", [], "report"),
    ("L3", "文档库/正典指针", "docs_curate.py", ["--check"]),
    ("L3", "深度审计（P0 才判红）", "audit_deep.py", []),
    ("L3", "测试目录新鲜", "test_catalog.py", ["--check"]),
    ("L3", "文档与配置一致", "fleet_doc.py", ["--check"]),
    ("L4", "总评分", "quality_score.py", [], "report"),
]


def run_one(layer, name, script, args, kind="check", timeout=240):
    path = os.path.join(TOOLS, script)
    if not os.path.exists(path):
        return {"layer": layer, "name": name, "script": script, "rc": 127,
                "sec": 0, "tail": "脚本不存在"}
    t0 = time.time()
    try:
        p = subprocess.run([sys.executable, path] + args, capture_output=True,
                           text=True, timeout=timeout)
        rc = p.returncode
        out = ((p.stdout or "") + (p.stderr or "")).strip()
    except subprocess.TimeoutExpired:
        rc, out = 124, "超时 %ss" % timeout
    ok = (rc == 0) if kind == "check" else (rc in (0, 1))
    return {"layer": layer, "name": name, "script": script, "rc": rc, "kind": kind,
            "ok": ok, "sec": round(time.time() - t0, 1), "tail": out[-500:]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--layer", default="L0,L1,L2,L3,L4")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    want = set(x.strip().upper() for x in a.layer.split(",") if x.strip())

    rows = []
    for case in CASES:
        layer, name, script, args = case[:4]
        kind = case[4] if len(case) > 4 else "check"
        if layer not in want:
            continue
        r = run_one(layer, name, script, args, kind)
        rows.append(r)
        if not a.json:
            mark = "ok  " if r["ok"] else "FAIL"
            extra = "" if r["ok"] else "rc=%d" % r["rc"]
            if kind == "report" and r["rc"] == 1:
                extra = "（状态未达标，非故障）"
            print("[%s] %-28s %5.1fs %s" % (mark, name, r["sec"], extra))

    bad = [r for r in rows if not r["ok"]]
    if a.json:
        print(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "total": len(rows),
                          "passed": len(rows) - len(bad), "rows": rows,
                          "failed": [{k: r[k] for k in ("layer", "name", "rc", "tail")} for r in bad]},
                         ensure_ascii=False, indent=1))
    else:
        print("\n合计 %d / 通过 %d / 失败 %d｜耗时 %.1fs"
              % (len(rows), len(rows) - len(bad), len(bad), sum(r["sec"] for r in rows)))
        for r in bad:
            print("\n== 失败：%s（%s, rc=%d）\n%s" % (r["name"], r["script"], r["rc"], r["tail"][-300:]))
    try:
        os.makedirs(os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "state"), exist_ok=True)
        with open(os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "state", "all-tests.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                       "passed": len(rows) - len(bad), "total": len(rows),
                       "failed": [r["name"] for r in bad]}, f, ensure_ascii=False, indent=1)
    except Exception:
        pass
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
