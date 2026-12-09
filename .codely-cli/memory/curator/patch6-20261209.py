# -*- coding: utf-8 -*-
"""patch6：11 条硅基世界线执行态条目摘要化（保留判例与指针，去掉交付清单/过程数字）。

红线：全文先归档到 topics/memory-slim-archive-20261209.md（与 patch5 同一归档文件，追加）。
保留：L9（PV 接管导航指针，law）、L85（引擎主责定位，law）——两者是导航条目，不压。
"""
import io
import os
import shutil
import sys

APPLY = "--apply" in sys.argv
MEM = r"D:\FluxGroup\.codely-cli\memory.md"
ARCHIVE = r"D:\FluxGroup\.codely-cli\memory\topics\memory-slim-archive-20261209.md"
SNAP = r"D:\FluxGroup-store\backups\memory-snapshot-20261209\prepatch6-memory.md"
RECEIPT = r"D:\FluxGroup\.codely-cli\memory\curator\patch6-receipt-20261209.txt"
PTR = u"topics/silicon-earth-exec-archive-20261209.md"

A = u"- [2026-12-03 22:54:55] [2026-12-03 CEO 令「你要做一个真正的UGC"
B = u"- [2026-12-03 23:53:51] [2026-12-03 全授权·闭环推进]"
C = u"- [2026-12-04 00:19:52] [2026-12-04 CEO 令「借鉴爆款"
D = u"- [2026-12-04 00:31:29] [2026-12-04 CEO 令「经常检查仓库更新"
E = u"- [2026-12-04 08:50:03] [2026-12-04 CEO 令「仓库经常整理"
F = u"- [2026-12-04 10:39:36] [2026-12-04 CEO 令「复盘以前所有问题"
G = u"- [2026-12-04 11:57:24] [2026-12-04 波次推进实绩"
H = u"- [2026-12-04 13:18:25] [2026-12-04] 商业化域现状与 B26"
I = u"- [2026-12-04 13:31:33] [2026-12-04] 车道制"
J = u"- [2026-12-04 18:22:11] [2026-12-04] 3D 生成探针"
K = u"- [2026-12-05 01:03:09] [2026-12-05] 周末作战"

REPLS = [
    (A, u"- [2026-12-03 22:54:55] UGC 开放世界元宇宙架构（D18，全文=`" + PTR + u"`）："
        u"四层＝世界权威（Python 单写者，**采用是权威事件不是客户端动作**）→读模型→"
        u"客户端（engine 只读不发明状态）→创作工具（按 `CONTRACTS/ugc-package.schema.json` v1 出包，"
        u"包=清单+资产**不含代码**，采用前须 sandbox.passed 且 approved）。"
        u"地址＝九区→街区→地块（12m tile）三级，新增街区=内容包+区登记不改编译。"
        u"判例：新增 .cs 首次 batchmode 先编译后导入、EditMode 测试连跑第二次才出结果；"
        u"文件夹 meta（X.meta）路径不在 X/ 前缀内须单独登记写集。"),
    (B, u"- [2026-12-03 23:53:51] S1 居民意图闭环（全文=`" + PTR + u"`）：advance.py 先出全体居民当日意图清单 "
        u"agent-<day>.json（幂等不写世界），时钟每天按 Random(day*104729+17) 确定性抽 **≤1 条**转世界事件"
        u"（repay→help、help_neighbor→help、attend_street→repair、recharge/seek_company→build，内心动作不转），"
        u"意图层缺失世界照常推进。调研结论：无 LLM 规则内核（需求/日程/关系/记忆三元检索分数）+ LLM 只做表达反思"
        u"是当前最强做法；第一步该抄三元检索（新近度×0.995/h + 重要度 + 相关性）+ 重要度阈值触发反思。"
        u"判例：跨模块闭环拆两任务并各给不耦合验收；领取后再提交共享文件会让守卫判越界→先 release 再 claim 刷新基线。"),
    (C, u"- [2026-12-04 00:19:52] 玩法缝合四闸（CEO 令「缝得自然不反感」，D20，全文=`" + PTR + u"`）："
        u"①表达本世界公理/势力/资源 ②结果进同一条模拟链 ③每天有来自模拟的入口 ④有可量化指标，缺一即拒。"
        u"一套动词（帮/问/记/建）、一套经济（记忆·关系·算力，无金币无抽卡）、一套美术（动物城读法 2D）、"
        u"教程在世界里；不缝抽卡/开箱/体力/数值墙。包装标准＝十秒看懂三十秒想玩；首十秒只有一个按钮「搭把手」。"
        u"正身=silicon-earth/DESIGN/GAME-DESIGN-SYNTHESIS-v1.md。"),
    (D, u"- [2026-12-04 00:31:29] 远端 UGC 产线接入 + 每日瞭望（全文=`" + PTR + u"`）："
        u"发现 origin/codex/ugc-import 系列是小钢炮的**独立历史分支**（与主仓无共同祖先），"
        u"已把 world/ugc/ 接入 silicon-earth/ugc/（其自带测试 45/45 通过）、按 12m/384px/PPU32/Pivot 左下"
        u"对齐把 tile 落到 m-a1-tile；`tools/intake_watch.py` 每日瞭望（fetch→对比→REPORTS/INTAKE.json，有新增 rc=1）。"
        u"判例：`git archive | tar -x` 在 PowerShell 里二进制被管道转码必坏——先 `git archive -o file.tar` 再 `tar -x -f`。"),
    (E, u"- [2026-12-04 08:50:03] 认知同步器 + 开工纪律（全文=`" + PTR + u"`）：`tools/cognition_sync.py` 每日把认知正本 "
        u"topics/silicon-world-canon-20261203.md 与盘上事实对账，自动改 §七数字口径，只报不改"
        u"（引用路径消失/新裁决未进正本/新顶层目录），有漂移 rc=1 写 REPORTS/COGNITION-DRIFT.json。"
        u"**开工纪律：先跑 cognition_sync.py 与读 HANDOFF，记忆只当索引不当事实**。"
        u"已吸收 D21 三判：UGC 线采纳地块工坊/块契约/12m tile，**不采纳**「3A 高清/实时重打光天气/可破坏 3D 碎块」；"
        u"世界节律 1 世界天≈1 现实小时；冻结新设计件直到首街可玩切片存在。"),
    (F, u"- [2026-12-04 10:39:36] 复盘 12 条根性模式→机制落点（RETRO-V3，全文=`" + PTR + u"`）："
        u"R1 检测到就停没人恢复｜R2 第二份真理｜R3 自报≠事实｜R4 跨模块耦合无契约｜R5 工具盲区｜"
        u"R6 旧记忆误导｜R7 过度门槛等人｜R8 设计缺陷被全绿掩盖｜R9 模型用错档位｜R10 队列空/脏/阻塞没出口｜"
        u"R11 测试台出错被当代码错｜R12 远方产出不接入等于不存在。自驱四层（世界/队列/治理/会话）均已有机在跑。"
        u"判例：`Register-ScheduledTask -RepetitionDuration ([TimeSpan]::MaxValue)` 报 XML 越界——"
        u"按分钟重复用 `schtasks /create /sc minute /mo 5 /f`。"),
    (G, u"- [2026-12-04 11:57:24] 三波合入实绩与流程判例（全文=`" + PTR + u"`）："
        u"结构发现——群体项只能在同层内改排序，全数据只有能量洲能量方满足两层结构"
        u"（street_base=0.26 → 500 人 group_shift_rate 0.034，未了的事 62.8%）。流程判例五条："
        u"①代理常在「代码完成、测试未跑/未提交」处因预算停下，集成席补测试再合入不重派；"
        u"②合并闸反复抓到过期假设（世界每日推进是常态，包与世界同日属正常）；"
        u"③引擎无头测试超工具 5 分钟无输出上限会被中断，用 Start-Process 分离+轮询结果 XML；"
        u"④T 标 done 必须有交付记录否则 validate 判「疑似手改」→走 claim/deliver；"
        u"⑤循环自产日报会让守卫判越界→housekeeping 列表持续补。"),
    (H, u"- [2026-12-04 13:18:25] 商业化域与 B26 结算脊柱（全文=`" + PTR + u"`）：商业化正典在 silicon-earth/DOMAINS.md §4，"
        u"四条红线＝禁炒地/禁包装溢价/共治权永不出售/订单与打赏不生成正式世界操作。m-b4-billing 落 ORDER-SETTLE v0.1，"
        u"四条不变量写死在代码里：①同一 request_id 幂等（被拒单重放仍是同一条拒绝）②授权名单+真人/代理须给 "
        u"authorization.kind/ref ③不超卖不透支、库存与钱包永不为负 ④金额=单价×数量、店铺收入=明细之和。"
        u"边界＝只结算 world-credit，不接真实收款/平台账号/分账；订单不自带价格、不收跨日单。"
        u"两个坑：Windows 锁文件「读到值后仍在 with 块内 os.remove」必 WinError 32（须出块再删）；"
        u"CLI 退出码只反映业务结论（成交 0/拒绝 3），不许因 replay 返回 0。"),
    (I, u"- [2026-12-04 13:31:33] 车道制（CEO「各司其职不要互相冲突」，全文=`" + PTR + u"`）："
        u"一个模块只属一条车道写在 PLAN.json 的 lane 字段（世界构建/UGC/商业化/表现引擎/平台），"
        u"跨车道只能走文件契约，分支命名 feat/<车道>-<主题>。信息同步=`python tools/lanes.py`"
        u"（LANES.md+LANES.json 盖 generated_at 与 head sha，>120 分钟未刷新即旧信息）。"
        u"**撞车判据唯一：两条 24h 内有提交的分支改同一文件 → rc=2，wave_integrate 直接拒绝合入**。"
        u"工具坑：wave_integrate 读看板 JSON 必须 `json.JSONDecoder().raw_decode(out[out.index(\"{\"):])`——"
        u"run() 把 stdout+stderr 拼一起，整串 json.loads 会因 Extra data 失败并被静默当成「无撞车」"
        u"（第一次实测因此漏放行一次合并，已回滚）。"),
    (J, u"- [2026-12-04 18:22:11] 3D 生成探针工艺链（CEO 令「拆分参考图→3D 大模型→几千面→PBR→赋 shader」，全文=`" + PTR + u"`）："
        u"①拆分 4 视图建筑拆前/右/后/左（裁掉标签与白边），拆分后必出 _contact.png 联系表人工核对，切太紧会毁部件；"
        u"②生成 provider=rodin + tier=Gen-2.5-High + hd_texture，**四视图必须走 multiview_to_model**，"
        u"单视角歧义件用 image_to_model 会出「倒扣盒子」，face_limit 5000–8000 实测 4924–7826 面；"
        u"③PBR→shader 必须打包成 MetallicGloss（R=metallic，A=1−roughness）否则全金属全反光，"
        u"本工程是内置管线用 Standard 不是 URP/Lit；"
        u"④合规口径：City3D 旧令「3D 资源禁云端生成」被本次指令覆盖（属一次性探针），"
        u"别拿旧令删这批件也别拿它冒充首发资产。"),
    (K, u"- [2026-12-05 01:03:09] 周末作战机制（全文=`" + PTR + u"`）：计划正身=silicon-earth/WEEKEND-20261206.md"
        u"（6 波×3 车道，每波判据=plan_check→world_ops validate→本线测试→lanes --check），"
        u"agent 在 D:\\FluxGroup-store\\wt\\w*-* 隔离工作树建 feat/<车道>-<主题>，集成席用 wave_integrate 合。"
        u"定价判据一句：看别人的世界免费；让世界为你保存/生成/持续占用资源才收费。"
        u"两条集成席补丁：m-f5-onboard 的 writes 补自身目录与 tools/deliver.py（否则 claim→deliver 判零工作量）；"
        u"world_ops 裸 text=True 捕获改 UTF-8。"),
]

log = []


def say(s):
    log.append(s)
    try:
        print(s)
    except UnicodeEncodeError:
        print(s.encode("ascii", "replace").decode("ascii"))


with io.open(MEM, "r", encoding="utf-8", newline="") as f:
    txt = f.read()
lines = txt.split("\n")
before_b = len(txt.encode("utf-8"))
before_l = len(lines)

say("=== patch6 锚点预检（11 条必须各命中 1 次） ===")
FAIL = []
for a, new in REPLS:
    c = sum(1 for ln in lines if ln.startswith(a))
    ok = (c == 1)
    say("  [%s] hits=%d newlen=%d :: %s" % (
        "OK" if ok else "FAIL", c, len(new.encode("utf-8")),
        a[:48].encode("ascii", "replace").decode("ascii")))
    if not ok:
        FAIL.append(a)
    if len(new.encode("utf-8")) > 1500:
        FAIL.append("OVERSIZE:" + a[:40])

if FAIL:
    say("")
    say("预检失败，拒绝落盘：%s" % FAIL)
    with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(log))
    sys.exit(1)

archived = []
out_lines = []
rmap = dict(REPLS)
for ln in lines:
    hit = next((a for a, _ in REPLS if ln.startswith(a)), None)
    if hit:
        archived.append((hit, ln))
        out_lines.append(rmap[hit])
        continue
    out_lines.append(ln)

say("")
say("=== 摘要化 11 条 ===")
tot_old = tot_new = 0
for a, new in REPLS:
    ol = sum(len(l.encode("utf-8")) for l in lines if l.startswith(a))
    nl = len(new.encode("utf-8"))
    tot_old += ol
    tot_new += nl
    say("  %5d -> %5d 字节 :: %s" % (ol, nl, a[:44].encode("ascii", "replace").decode("ascii")))
say("  合计 %d -> %d（省 %d）" % (tot_old, tot_new, tot_old - tot_new))

new_txt = "\n".join(out_lines)

say("")
say("=== 落盘 ===")
if not APPLY:
    say("  dry-run：文件未改动")
    say("  预计 lines %d->%d bytes %d->%d（省 %d）" % (
        before_l, len(out_lines), before_b, len(new_txt.encode("utf-8")),
        before_b - len(new_txt.encode("utf-8"))))
    with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(log))
    sys.exit(0)

# 追加归档（保留 patch5 已写内容）
with io.open(ARCHIVE, "a", encoding="utf-8", newline="\n") as f:
    f.write(u"\n## patch6 追加 · 硅基世界线执行态 11 条原文\n\n")
    for a, ln in archived:
        f.write(u"<!-- anchor=%s bytes=%d -->\n" % (a, len(ln.encode("utf-8"))))
        f.write(ln + u"\n\n")
say("  归档追加 -> %s" % ARCHIVE)

shutil.copyfile(MEM, SNAP)
say("  快照 -> %s" % SNAP)

with io.open(MEM, "w", encoding="utf-8", newline="") as f:
    f.write(new_txt)
say("  SAVED memory.md lines %d->%d bytes %d->%d" % (
    before_l, len(out_lines), before_b, len(new_txt.encode("utf-8"))))

say("")
say("=== 后检 ===")
t = io.open(MEM, "r", encoding="utf-8", newline="").read()
must = [u"## Codely Structured Memories", u"### Reference", u"### Project",
        u"### Feedback", u"### User",
        u"UGC 开放世界元宇宙架构（D18", u"S1 居民意图闭环", u"玩法缝合四闸",
        u"远端 UGC 产线接入", u"认知同步器 + 开工纪律", u"复盘 12 条根性模式",
        u"三波合入实绩与流程判例", u"商业化域与 B26 结算脊柱", u"车道制（CEO",
        u"3D 生成探针工艺链", u"周末作战机制"]
must_not = [u"波次推进实绩·三波 11 件合入", u"商业化域现状与 B26 v0.1 脊柱",
            u"周末作战（CEO「把周末 2 天任务规划好"]
bad = [a for a in must_not if a in t]
lost = [a for a in must if a not in t]
say("  应消失仍存在: %s" % (bad if bad else "无"))
say("  应保留却丢失: %s" % (lost if lost else "无"))
if bad or lost:
    say("  !! 后检失败")
    with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(log))
    sys.exit(1)

arc = io.open(ARCHIVE, "r", encoding="utf-8", newline="").read()
miss = [a for a, _ in REPLS if a not in arc]
say("  归档缺条: %s" % (miss if miss else "无"))
if miss:
    say("  !! 归档不完整")
    with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(log))
    sys.exit(1)

say("")
say("APPLY=True EXIT=0")
with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(log))
print("回执 -> %s" % RECEIPT)
