# -*- coding: utf-8 -*-
"""记忆面确定性补丁 2026-12-09。

三原语：del（按锚点整行删）、sub（行内唯一子串替换）、repl（整行重写）、ins（插入）。
每步 fail-closed 断言；--dry-run 只打印匹配上下文；--apply 才落盘。
删除必先归档全文到 topics（满足「删除走快照+归档非清除」红线）。
"""
import io, os, sys, time, shutil

PROJ_MEM = r"D:\FluxGroup\.codely-cli\memory.md"
PROJ_CODELY = r"D:\FluxGroup\CODELY.md"
TOPICS = r"D:\FluxGroup\.codely-cli\memory\topics"
GLASS_TOPIC = os.path.join(TOPICS, "xidudu-gui-glass-lessons.md")
MAC_TOPIC = os.path.join(TOPICS, "mac-startup-whitelist-retired-20261111.md")
VOXEL_TOPIC = os.path.join(TOPICS, "silicon-voxel-3a-direction-20261207.md")
SNAP = r"D:\FluxGroup-store\backups\memory-snapshot-20261209"

APPLY = "--apply" in sys.argv
NOW = time.strftime("%Y-%m-%d %H:%M")

log = []


def say(s):
    log.append(s)
    try:
        print(s)
    except Exception:
        print(s.encode("ascii", "replace").decode("ascii"))


FAILURES = []


class Doc(object):
    def __init__(self, path):
        self.path = path
        with io.open(path, "r", encoding="utf-8", newline="") as f:
            raw = f.read()
        self.bom = u"\ufeff" if raw.startswith(u"\ufeff") else u""
        if self.bom:
            raw = raw[1:]
        # 只按 \n 切（不用 splitlines：它会在 \u2028/\x0c/\x85 等奇异字符处额外断行，
        # 导致行号与 dump 不一致；本文件确实含 \u2212 等非常规 Unicode）
        parts = raw.split("\n")
        self.lines = [p + "\n" for p in parts[:-1]] + ([parts[-1]] if parts[-1] else [])
        self.before_lines = len(self.lines)
        self.before_bytes = os.path.getsize(path)

    # ---- 定位 ----
    def idx(self, anchor):
        hits = [i for i, ln in enumerate(self.lines) if ln.startswith(anchor)]
        if len(hits) != 1:
            FAILURES.append("ANCHOR %r matched %d lines in %s" % (anchor[:50], len(hits), self.path))
            return hits[0] if hits else None
        return hits[0]

    def has(self, anchor):
        return any(ln.startswith(anchor) for ln in self.lines)

    # ---- 原语 ----
    def del_line(self, anchor, why):
        i = self.idx(anchor)
        if i is None:
            return
        body = self.lines[i].rstrip("\r\n")
        say("  DEL  %-34s %s" % (anchor[:34], why))
        say("       | %s" % (body[:110] + (" ...[%d]" % len(body) if len(body) > 110 else "")))
        if APPLY:
            del self.lines[i]

    def sub_in_line(self, anchor, old, new, why):
        i = self.idx(anchor)
        if i is None:
            return
        ln = self.lines[i]
        c = ln.count(old)
        if c != 1:
            FAILURES.append("SUB %r occurs %d times in %s line %r" % (old[:60], c, os.path.basename(self.path), anchor[:40]))
            say("  !!!SUB FAIL %-26s %s (occurs %d)" % (anchor[:26], why, c))
            return
        say("  SUB  %-34s %s" % (anchor[:34], why))
        say("       - %s" % old[:100])
        say("       + %s" % new[:100])
        if APPLY:
            self.lines[i] = ln.replace(old, new, 1)

    def repl_line(self, anchor, new_body, why):
        i = self.idx(anchor)
        if i is None:
            return
        old = self.lines[i]
        term = "\r\n" if old.endswith("\r\n") else ("\n" if old.endswith("\n") else "")
        say("  REPL %-34s %s" % (anchor[:34], why))
        say("       - %s" % old.rstrip("\r\n")[:110])
        say("       + %s" % new_body[:110])
        if APPLY:
            self.lines[i] = new_body + term

    def ins_before(self, anchor, new_lines, why):
        i = self.idx(anchor)
        if i is None:
            return
        say("  INS  before %-26s %s" % (anchor[:26], why))
        for nl in new_lines:
            say("       + %s" % nl[:110])
        if APPLY:
            self.lines[i:i] = [nl + "\n" for nl in new_lines]

    def get_body(self, anchor):
        i = self.idx(anchor)
        return self.lines[i].rstrip("\r\n") if i is not None else u""

    def save(self):
        if FAILURES:
            say("  !! 存在 %d 处失败，拒绝落盘 %s" % (len(FAILURES), self.path))
            return
        if not APPLY:
            return
        out = self.bom + u"".join(self.lines)
        with io.open(self.path, "w", encoding="utf-8", newline="") as f:
            f.write(out)
        say("  SAVED %s  lines %d->%d  bytes %d->%d"
            % (os.path.basename(self.path), self.before_lines, len(self.lines),
               self.before_bytes, os.path.getsize(self.path)))


def archive(entries, topic_path, title, note):
    """entries=[(tag, body)]；topic 不存在则建，存在则追加。"""
    say("  ARCHIVE -> %s (%d 条)" % (os.path.basename(topic_path), len(entries)))
    if not APPLY:
        for tag, body in entries:
            say("       + [%s] %s" % (tag, body[:90]))
        return
    exists = os.path.isfile(topic_path)
    with io.open(topic_path, "a", encoding="utf-8", newline="\n") as f:
        if not exists:
            f.write(u"# %s\n\n" % title)
            f.write(u"> %s\n\n" % note)
        f.write(u"## 归档批次 %s\n\n" % NOW)
        for tag, body in entries:
            f.write(u"### %s\n\n%s\n\n" % (tag, body))


# ===================== 预检 =====================
say("=== 预检 ===")
say("APPLY=%s  NOW=%s" % (APPLY, NOW))
for p in (PROJ_MEM, PROJ_CODELY, TOPICS):
    say("  exists %-6s %s" % (os.path.exists(p), p))
if APPLY:
    if not os.path.isdir(SNAP):
        raise AssertionError("快照目录不存在，先建快照再 --apply：%s" % SNAP)
    for p in (PROJ_MEM, PROJ_CODELY):
        dst = os.path.join(SNAP, "prepatch-" + os.path.basename(p))
        shutil.copy2(p, dst)
        say("  SNAPSHOT -> %s" % dst)

# ===================== 锚点预检（一次报全，不逐个撞） =====================
say("")
say("=== 锚点预检 ===")
PM_ANCHORS = [
    "- [2026-12-08 11:54:59] [2026-12-02] 【已作废·仅存档",
    "- [2026-12-08 11:55:06] [2026-12-07] 【2026-12-07 已停止·仅存档",
    "- [2026-12-08 11:55:20] [2026-12-07] 【体素线已停·仅存档",
    "- [2026-12-03 19:00:01] 记忆治理·手动瘦身+清退",
    "- [2026-12-04 00:30:30] [2026-12-04] 吸嘟嘟 PV 线接管指针",
    "- [2026-12-03 17:55:02] [2026-12-03] 吸嘟嘟项目「唯一行为准则」",
    "- [2026-12-03 20:23:31] [2026-12-03] 硅基世界·居民本地模型生成",
    "- [2026-12-03 22:46:09] [2026-12-03 22:45 勘正",
    "- [2026-12-03 23:10:10] [2026-12-03 CEO 令「单独科学推进居民智能",
    "- [2026-12-03 23:19:55] [2026-12-03 CEO 令「还远远不够",
    "- [2026-12-03 23:53:51] [2026-12-03 全授权·闭环推进]",
    "- [2026-12-04 00:14:05] [2026-12-03 CEO 令「哪怕只有玩家一个真人",
    "- [2026-12-04 00:31:29] [2026-12-04 CEO 令「经常检查仓库更新",
    "- [2026-12-04 13:09:05] [2026-12-04] UGC 三分支拓扑",
    "- [2026-12-04 13:18:25] [2026-12-04] 商业化域现状与 B26",
    "- [2026-12-05 00:19:59] [2026-12-05] 居民生产已落到",
    "- [2026-12-08 16:09:05] [2026-12-08] 【SiliconToon 第二轮",
    "- [2026-12-08 17:08:39] [2026-12-08] 【硅基世界工程重组·已落地】",
    "- [2026-12-08 23:05:17] 【策略更正·2026-12-08】",
    "- [2026-12-08 19:13:53] [2026-12-08 晚 吸嘟嘟 PV v10 重构]",
    "- [2026-12-09 00:19:21] [2026-12-09 00:3x 吸嘟嘟 PV v10a 已交付]",
    "- [2026-12-04 00:31:02] [2026-12-04] CEO 令「这些你需要建立游戏委员会",
    "### Feedback",
] + [a for a, _ in [
    ("- [2026-12-03 23:51:57] [2026-12-03] 吸嘟嘟液态玻璃 GUI v2 已对齐", 0),
    ("- [2026-12-04 01:26:00] [2026-12-04 更新，取代 12-03", 0),
    ("- [2026-12-04 09:41:07] [2026-12-04 10:xx] 吸嘟嘟卡通液态玻璃", 0),
    ("- [2026-12-04 11:51:28] [2026-12-04] 首页 GUI 验收取证工具链", 0),
    ("- [2026-12-04 02:14:06] [2026-12-04 03:xx] 吸嘟嘟液态玻璃委员会闭环", 0),
    ("- [2026-12-04 08:57:46] [2026-12-04 09:xx] 吸嘟嘟「高级卡通液态」v3 批次", 0),
    ("- [2026-12-04 11:18:44] [2026-12-04 上午] 并行车道「卡通液态批次」状态", 0),
    ("- [2026-12-05 00:26:39] 2026-12-04 登录页", 0),
]]
PC_ANCHORS = [
    "- [2026-11-11 立 · 2026-11-19 校订] 本机自启白名单",
    "- [2026-12-08] 【卡通渲染 shader 定案】",
    "- [2026-11-07 00:26:02] [2026-11-07 00:3x] CEO 需求总账 v1",
    "- [memory-gate] 记忆分层主题索引",
    "- xidudu-cognition-20261203.md（0 条）=",
]


def count_anchor(path, anchor):
    with io.open(path, "r", encoding="utf-8", newline="") as f:
        raw = f.read()
    if raw.startswith(u"\ufeff"):
        raw = raw[1:]
    return sum(1 for ln in raw.split("\n") if ln.startswith(anchor))


bad_anchors = []
for path, anchors in [(PROJ_MEM, PM_ANCHORS), (PROJ_CODELY, PC_ANCHORS)]:
    say("  %s" % os.path.basename(path))
    for a in anchors:
        c = count_anchor(path, a)
        flag = "OK " if c == 1 else "BAD"
        if c != 1:
            bad_anchors.append((path, a, c))
        say("    %s x%d  %s" % (flag, c, a[:66]))
if bad_anchors:
    say("")
    say("!!! 锚点异常 %d 处，先修锚点再跑：" % len(bad_anchors))
    for p, a, c in bad_anchors:
        say("    %s x%d  %r" % (os.path.basename(p), c, a))
    raise SystemExit(2)

# ===================== 归档 1：玻璃 GUI 八条 =====================
say("")
say("=== 归档：吸嘟嘟玻璃 GUI 八条 ===")
GLASS_ANCHORS = [
    ("- [2026-12-03 23:51:57] [2026-12-03] 吸嘟嘟液态玻璃 GUI v2 已对齐", "L26 v2 对齐设计稿"),
    ("- [2026-12-04 01:26:00] [2026-12-04 更新，取代 12-03", "L30 v2 取代 v1 + 委员会五席判 FAIL"),
    ("- [2026-12-04 09:41:07] [2026-12-04 10:xx] 吸嘟嘟卡通液态玻璃", "L31 卡通液态玻璃提交 98d9b789"),
    ("- [2026-12-04 11:51:28] [2026-12-04] 首页 GUI 验收取证工具链", "L34 首页 GUI 验收取证工具链"),
    ("- [2026-12-04 02:14:06] [2026-12-04 03:xx] 吸嘟嘟液态玻璃委员会闭环", "L106 委员会闭环 3684dd82 + RECHECK"),
    ("- [2026-12-04 08:57:46] [2026-12-04 09:xx] 吸嘟嘟「高级卡通液态」v3 批次", "L108 高级卡通液态 v3 批次 + TOON_V3_SPEC"),
    ("- [2026-12-04 11:18:44] [2026-12-04 上午] 并行车道「卡通液态批次」状态", "L111 并行车道卡通液态批次状态"),
    ("- [2026-12-05 00:26:39] 2026-12-04 登录页", "L116 登录页四层版规格 + 机器自检"),
]
pm = Doc(PROJ_MEM)
glass_entries = [(tag, pm.get_body(a)) for a, tag in GLASS_ANCHORS]
archive(glass_entries, GLASS_TOPIC,
        "吸嘟嘟液态玻璃 GUI 工艺归档（2026-12-09 自 memory.md 迁入）",
        "迁入原因：证据目录 `D:\\FluxGroup\\build\\qa\\glass\\` 已整目录删除，"
        "委员会决议/RECHECK/TOON_V3_SPEC/HANDOFF 等唯一正身随之灭失；"
        "设计正身仍在 `GimmeAll/subsidiaries/cph4/docs/architecture/LIQUID-GLASS-v1.md`。"
        "本文保留全部可复用工艺判例（背光来源验证、QaShot 取证坑、委员会机制）。")

# ===================== 归档 2：Mac 自启白名单 =====================
say("")
say("=== 归档：Mac 自启白名单（proj-CODELY L52）===")
pc = Doc(PROJ_CODELY)
MAC_ANCHOR = "- [2026-11-11 立 · 2026-11-19 校订] 本机自启白名单"
mac_entries = [("L52 本机自启白名单（LaunchAgent 4 项恒定白名单）", pc.get_body(MAC_ANCHOR))]
archive(mac_entries, MAC_TOPIC,
        "Mac 自启白名单归档（2026-12-09 自 CODELY.md 迁出）",
        "迁出原因：①本机（公司生产力机）为 Windows，LaunchAgent 机制不适用，注入本机每会话属错位信息；"
        "②留档件 `STARTUP-INVENTORY-20261111.{json,md}` 2026-12-09 实测已不在盘；"
        "③2026-11-30 自动化暂停令后该白名单机制已变。全文保留备查。")

# ===================== 归档 3：禁 LOD（体素线） =====================
say("")
say("=== 归档：体素线禁 LOD（proj-memory L358）===")
LOD_ANCHOR = "- [2026-12-08 11:55:20] [2026-12-07] 【体素线已停·仅存档"
lod_entries = [("L358 体素线禁止 LOD（CEO 原话「不要做LOD，我俯视角你做什么lod」）", pm.get_body(LOD_ANCHOR))]
archive(lod_entries, VOXEL_TOPIC,
        "硅基世界体素 3A 方向（2026-12-07）",
        "2026-12-08 CEO 令「停止体素这一块，准备转向」后本线已停并归库；本文仅存档，勿据此开工。")

# ===================== proj-memory 补丁 =====================
say("")
say("=== proj-memory 补丁 ===")

# --- 删：仅存档/错误条目 ---
say(" [删除·仅存档与错误机制]")
pm.del_line("- [2026-12-08 11:54:59] [2026-12-02] 【已作废·仅存档",
            "引擎 t17 已作废（全文已在 topics/fleet-repo-governance-20261130-1203.md）")
pm.del_line("- [2026-12-08 11:55:06] [2026-12-07] 【2026-12-07 已停止·仅存档",
            "体素 3A 方向已停（全文已在 topics/silicon-voxel-3a-direction-20261207.md）")
pm.del_line(LOD_ANCHOR, "体素禁 LOD 已停（已归档到体素 topic）")
pm.del_line("- [2026-12-03 19:00:01] 记忆治理·手动瘦身+清退",
            "含错误注入机制说法（memory.md 实测不进注入）+ 执行态叙事")

# --- 删：玻璃八条（已归档） ---
say(" [删除·玻璃八条已归档]")
for a, tag in GLASS_ANCHORS:
    pm.del_line(a, "已归档 -> xidudu-gui-glass-lessons.md（%s）" % tag)

# --- 改：L9 整行重写 ---
say(" [重写·L9]")
L9 = (u"- [2026-12-04 00:30:30] [2026-12-04 立·2026-12-09 勘正] 吸嘟嘟 PV 线接管指针（覆盖 12-03 17:5x 旧条目）："
      u"工程根=D:\\FluxGroup\\subsidiaries\gaming\\work\\GimmeAll\\subsidiaries\cph4\tools\\pv\\（glob 会把该工程当外仓忽略·目录须用 shell 列）。"
      u"现行正本全在 storyboard/：**PV-MASTER-PLAN-v3（死线模式·2026-12-04 覆盖 v2 §一 阶段表；v2 §〇 质量口径与 §四 铁律仍有效）**"
      u"→ SCRIPT-PV-v3（剧本·规则：肚窗认能量/天窗认方向/光两头透）→ STORYBOARD-PV-v3（v2 已被 v3 取代）"
      u"→ ERRORS-CANON-v1（错案正本·CEO 原话 23 条·十八类根因·十二门）→ PROMPT-TEMPLATE-KF-v1 / SELFCHECK-KF-v1（出图前后两道闸）"
      u"→ PROMPTS-KF-ACT3-v2（7 条整条可提交）→ I2V-ACT2-v3（5 条整条可提交）→ COORD-20261204.md（接管声明·另一会话资产照收、旧结构不用）；"
      u"状态机=PV-STATE.json（含 quota 字段）。提示词闸：`py subsidiaries/cph4/tools/pv/pv_lint.py blocks --file <md> --mode kf|video`"
      u"（12-03 扩：降频词/弱效词/覆盖式/百分比/嘟嘟锁逐字/COLOUR LOCK/串项目/车厢结构/后视正脸；按 ``` 块逐条体检；旧提示词 6/6 块 FAIL 作负控）。"
      u"**额度事实（2026-12-09 实测勘正）**：现行额度=账户级 80,000 积分/滚动 24h，图像与视频两路同限；撞满后次日 00:05 实测仍未恢复，"
      u"**非零点重置**（12-04「每日 100 任务」的零点/UTC 推测已作废）。"
      u"**夜班 DuduPV-Produce 计划任务已不存在**（12-07 删 125 个计划任务时一并删除，2026-12-09 实测 Get-ScheduledTask 查无此任务）；"
      u"ENABLE-UNATTENDED.cmd 仍在盘但已无任务可改，夜班机制已死。")
pm.repl_line("- [2026-12-04 00:30:30] [2026-12-04] 吸嘟嘟 PV 线接管指针", L9,
             "PV 正本 v2→v3 + 额度口径勘正 + 夜班死机制")

# --- 改：L12 ---
say(" [改·L12]")
pm.sub_in_line("- [2026-12-03 17:55:02]",
               u"项目全景底稿=同目录 mem-20261130-xidudu-car.md（三版本拓扑/玩法/车机铁律/首屏坑/归档事故处置法）",
               u"项目全景底稿=同目录 mem-20261130-xidudu-car.md（三版本拓扑/玩法/车机铁律/首屏坑/归档事故处置法）"
               u"**——2026-12-09 实测该文件已不在 topics（97 份清单无此项），需从 git 历史取回**",
               "失效 topic 指针标注")

# --- 改：modules 前缀 ---
say(" [改·modules 现址 engine/SiliconEarth/modules]")
MP = u"engine/SiliconEarth/modules/"
pm.sub_in_line("- [2026-12-03 20:23:31]",
               u"silicon-earth/modules/m-p1-resident/subsidiaries/cph4/docs/LLM-GENERATION-RULES-v1.md",
               u"silicon-earth/" + MP + u"m-p1-resident/subsidiaries/cph4/docs/LLM-GENERATION-RULES-v1.md",
               "L90 modules 前缀")
pm.sub_in_line("- [2026-12-03 22:46:09]",
               u"python modules/m-a4-engine/subsidiaries/cph4/docs/engine_base_check.py",
               u"python " + MP + u"m-a4-engine/subsidiaries/cph4/docs/engine_base_check.py",
               "L92 engine_base_check 前缀")
pm.sub_in_line("- [2026-12-03 22:46:09]",
               u"`modules/m-a4-engine/subsidiaries/cph4/docs/verify_region_view.py`",
               u"`" + MP + u"m-a4-engine/subsidiaries/cph4/docs/verify_region_view.py`",
               "L92 verify_region_view 前缀")
pm.sub_in_line("- [2026-12-03 23:10:10]",
               u"silicon-earth/modules/m-p1-resident/subsidiaries/cph4/docs/AGENT-ARCHITECTURE-v1.md",
               u"silicon-earth/" + MP + u"m-p1-resident/subsidiaries/cph4/docs/AGENT-ARCHITECTURE-v1.md",
               "L95 AGENT-ARCHITECTURE 前缀")
pm.sub_in_line("- [2026-12-03 23:19:55]",
               u"`modules/m-p1-resident/subsidiaries/cph4/docs/AGENT-ARCHITECTURE-v1.md`",
               u"`" + MP + u"m-p1-resident/subsidiaries/cph4/docs/AGENT-ARCHITECTURE-v1.md`",
               "L96 AGENT-ARCHITECTURE 前缀")
pm.sub_in_line("- [2026-12-03 23:53:51]",
               u"`modules/m-p1-resident/data/behavior/agent-<day>.json`",
               u"`" + MP + u"m-p1-resident/data/behavior/agent-<day>.json`",
               "L99 behavior 前缀")
pm.sub_in_line("- [2026-12-03 23:53:51]",
               u"`m-w2-clock/engine.py`",
               u"`" + MP + u"m-w2-clock/engine.py`",
               "L99 m-w2-clock engine 前缀")
pm.sub_in_line("- [2026-12-03 23:53:51]",
               u"`m-w2-clock/data/intent-conversions.jsonl`",
               u"`" + MP + u"m-w2-clock/data/intent-conversions.jsonl`",
               "L99 m-w2-clock data 前缀")
pm.sub_in_line("- [2026-12-04 00:14:05]",
               u"`modules/m-p1-resident/src/cognition/opportunities.py`",
               u"`" + MP + u"m-p1-resident/src/cognition/opportunities.py`",
               "L101 opportunities 前缀")
pm.sub_in_line("- [2026-12-04 00:31:29]",
               u"`modules/m-a1-tile/data/voxel/tile12m/`",
               u"`" + MP + u"m-a1-tile/data/voxel/tile12m/`",
               "L105 tile12m 前缀")
pm.sub_in_line("- [2026-12-04 13:09:05]",
               u"`modules/m-a1-tile/data/voxel/tile12m-hd/`",
               u"`" + MP + u"m-a1-tile/data/voxel/tile12m-hd/`",
               "L120 tile12m-hd 前缀")
pm.sub_in_line("- [2026-12-04 13:18:25]",
               u"modules/m-b4-billing/MODULE.md",
               MP + u"m-b4-billing/MODULE.md",
               "L121 m-b4-billing 前缀")
pm.sub_in_line("- [2026-12-05 00:19:59]",
               u"modules/m-p1-resident/src/census/gen_wave3.py",
               MP + u"m-p1-resident/src/census/gen_wave3.py",
               "L132 gen_wave3 前缀")

# --- 改：资产位置 ---
say(" [改·资产位置与证据路径]")
pm.sub_in_line("- [2026-12-08 16:09:05]",
               u"截图 Showcase\\Polygon\\）",
               u"截图（**2026-12-09 实测 Assets\\Showcase\\Polygon 已不在盘，截图件需从 git 历史取回**）",
               "L205 Showcase Polygon 失效")
pm.sub_in_line("- [2026-12-08 16:09:05]",
               u"截图 Showcase\\Water\\；",
               u"截图（**2026-12-09 实测 Assets\\Showcase\\Water 已不在盘，截图件需从 git 历史取回**）；",
               "L205 Showcase Water 失效")
pm.sub_in_line("- [2026-12-08 17:08:39] [2026-12-08] 【硅基世界工程重组·已落地】",
               u"搬到 Assets/_Reference/{POLYGON,COZY,StylizedWater2,MK-Toon} + Assets/_Archive/VoxelForge（5 MOVE-OK，GUID 保全）",
               u"搬到 Assets/_Reference/{POLYGON,COZY,StylizedWater2,MK-Toon} + Assets/_Archive/VoxelForge（5 MOVE-OK，GUID 保全）"
               u"**——2026-12-09 实测现行分布：POLYGON 与 MK-Toon 仍在 _Reference，COZY 已移至 Assets/ThirdParty/VFX/COZY、"
               u"StylizedWater2 已移至 Assets/ThirdParty/Water/StylizedWater2（见本文件 12-08 23:30 条）**",
               "L212 资产分布过时")
pm.sub_in_line("- [2026-12-08 23:05:17]",
               u"本地 Assets/_Reference/ 已有完整商业资产：Stylized Water 2 v1.7.1（491 文件、5 demo、完整 Runtime/Editor，ShaderConfigurator 原生集成 COZY 雾）、"
               u"COZY Weather 3.6.23（1852 文件、四季 diorama）、MK Toon 3.4.2B、POLYGON 48 包。",
               u"本地商业资产（**2026-12-09 实测现行位置**）：Stylized Water 2 v1.7.1→Assets/ThirdParty/Water/StylizedWater2"
               u"（491 文件、5 demo、完整 Runtime/Editor，ShaderConfigurator 原生集成 COZY 雾）、"
               u"COZY Weather 3.6.23→Assets/ThirdParty/VFX/COZY（1852 文件、四季 diorama）、"
               u"MK Toon 3.4.2B→Assets/_Reference/MK-Toon、POLYGON 48 包→Assets/_Reference/POLYGON。",
               "L219 商业资产位置过时")

# --- 改：G 盘符 + 额度 ---
say(" [改·错盘符 G: 与额度口径]")
pm.sub_in_line("- [2026-12-08 19:13:53]",
               u"在 G:\\subsidiaries\cph4\tools\\pv\\build\\02_clip\\v10",
               u"在 subsidiaries\cph4\tools\\pv\\build\\02_clip\\v10（工程根下）",
               "L217 错盘符 G: 修正")
pm.sub_in_line("- [2026-12-08 19:13:53]",
               u"**平台每日积分硬限 80,000 晚间撞满（TaskLimitExceeded，零点重置）**",
               u"**平台额度=账户级 80,000 积分/滚动 24h（晚间撞满 TaskLimitExceeded，次日 00:05 实测仍未恢复，非零点重置）**",
               "L217 额度口径勘正")
pm.sub_in_line("- [2026-12-09 00:19:21]",
               u"回执=G\\subsidiaries\cph4\tools\\pv\\storyboard\\V10-RECEIPT-20261209.md",
               u"回执=D:\\FluxGroup\\subsidiaries\gaming\\work\\GimmeAll\\subsidiaries\cph4\tools\\pv\\storyboard\\V10-RECEIPT-20261209.md",
               "L228 错盘符 G\\ 修正")

# --- 改：L301 委员会证据路径 ---
say(" [改·委员会证据路径]")
pm.sub_in_line("- [2026-12-04 00:31:02]",
               u"报告与决议在 D:\\FluxGroup\\build\\qa\\glass\\committee\\。",
               u"报告与决议原在 D:\\FluxGroup\\build\\qa\\glass\\committee\\（**2026-12-09 实测整个 build\\qa\\glass 已删除**），"
               u"首届委员会全文已归档到 .codely-cli/memory/topics/xidudu-gui-glass-lessons.md。",
               "L301 证据路径失效")

# --- 增：记忆面现状 ---
say(" [增·记忆面现状与治理口径]")
NEW_ENTRY = (
    u"- [%s] 【记忆面现状与治理口径·2026-12-09 实测】四层：注入面=全局 CODELY.md（9.3KB/42 行）+ 项目 CODELY.md（39.5KB/128 行，git 跟踪）；"
    u"**memory.md 不进注入**（项目 275KB/382 行/298 条，超 L1 预算 7 倍，git 未跟踪），它只是平台工具面；"
    u"L2 topics=项目 97 份（git 跟踪 71，26 份未入库；本次治理再归档 2 份 → 99 份）+ 全局 35 份，导航一律走 `.codely-cli/memory/topics/_INDEX.md`。"
    u"`subsidiaries/cph4/tools/memory-budget-gate.py` 在盘但 12-07 删 125 个计划任务后无人调度，4h 闸与日班均已停，治理改由会话接令手动执行。"
    u"三条铁律：①改 memory.md 前先快照到 `D:\\FluxGroup-store\\backups\\memory-snapshot-<date>\\`；"
    u"②删条目必先归档全文到 topics；③写任何指针前必先实测该路径存在（PowerShell Select-String 对反斜杠路径会零命中，须用 Python 兜底）。"
) % NOW
pm.ins_before("### Feedback", [NEW_ENTRY], "记忆面现状条目（Project 区末尾）")

# --- 增：玻璃指针条目 ---
say(" [增·玻璃 GUI 指针条目]")
GLASS_PTR = (
    u"- [%s] 吸嘟嘟液态玻璃 GUI 工艺已归 L2：全文（v1→v2→卡通液态→v3 批次、委员会五席决议/RECHECK/TOON_V3_SPEC/HANDOFF、"
    u"QaShot 取证工具链与四坑、登录页四层版规格）=`.codely-cli/memory/topics/xidudu-gui-glass-lessons.md`；"
    u"设计正身仍在 `GimmeAll/subsidiaries/cph4/docs/architecture/LIQUID-GLASS-v1.md`（配套 UI-LAYERS-v1 / UI-AESTHETICS-v1 / ART-BACKLOG-v1）。"
    u"证据帧目录 `D:\\FluxGroup\\build\\qa\\glass\\` 已整目录删除，勿再引用其下 committee\\ / r4\\ / r6\\ / t2_*.jpg 等路径。"
) % NOW
pm.ins_before("### Feedback", [GLASS_PTR], "玻璃 GUI 指针条目（Project 区末尾）")

pm.save()
if FAILURES:
    say("")
    say("!!! 失败 %d 处（已拒绝落盘）:" % len(FAILURES))
    for x in FAILURES:
        say("    %s" % x)
    say("--- 目标行原文（供修正子串）---")
    for a in ["- [2026-12-08 16:09:05]", "- [2026-12-08 17:08:39]", "- [2026-12-08 23:05:17]",
              "- [2026-12-08 19:13:53]", "- [2026-12-09 00:19:21]", "- [2026-12-04 00:31:02]"]:
        i = pm.idx(a)
        if i is not None:
            say("  [%s]" % a)
            say("  %s" % pm.lines[i].rstrip("\r\n"))
    raise SystemExit(3)

# ===================== proj-CODELY 补丁 =====================
say("")
say("=== proj-CODELY 补丁 ===")

say(" [删除·Mac 自启白名单已归档]")
pc.del_line(MAC_ANCHOR, "本机为 Windows 不适用 + 留档件已不在盘（已归档）")

say(" [改·MK Toon 现址]")
pc.sub_in_line("- [2026-12-08] 【卡通渲染 shader 定案】",
               u"Assets\\MK\\MKToon\\Shader\\URP\\",
               u"engine\\Assets\\_Reference\\MK-Toon\\MKToon\\Shader\\URP\\",
               "L40 MK Toon URP 现址")
pc.sub_in_line("- [2026-12-08] 【卡通渲染 shader 定案】",
               u"Shader\\Lib\\",
               u"engine\\Assets\\_Reference\\MK-Toon\\MKToon\\Shader\\Lib\\",
               "L40 MK Toon Lib 现址（37 个 HLSL 实测在 MKToon\\Shader\\Lib）")

say(" [改·失效 fleet 指针]")
pc.sub_in_line("- [2026-11-07 00:26:02]",
               u"subsidiaries/cph4/fleet/AUTOMATION-MAX-v1.md",
               u"subsidiaries/cph4/fleet/AUTONOMY-SYSTEM-v1.md（**AUTOMATION-MAX-v1.md 2026-12-09 实测已不在盘**）",
               "L48 人读件指针")
pc.sub_in_line("- [2026-11-07 00:26:02]",
               u"CEO-DEMAND-BOARD.md",
               u"subsidiaries/cph4/fleet/INDEX.md（**CEO-DEMAND-BOARD.md 2026-12-09 实测已不在盘**）",
               "L48 一屏看板指针")

say(" [改·主题索引块 70 行 → 2 行指针]")
IDX_HEAD = "- [memory-gate] 记忆分层主题索引"
IDX_TAIL = "- xidudu-cognition-20261203.md（0 条）="
hi = pc.idx(IDX_HEAD)
ti = pc.idx(IDX_TAIL)
n_idx = ti - hi + 1
say("  索引块行数=%d（L%d..L%d）" % (n_idx, hi + 1, ti + 1))
NEW_IDX = [
    u"- [memory-gate] 记忆分层主题索引（按需读·2026-12-09 重生成）：项目与全局主题全清单（文件名/字节/mtime）见 "
    u"`.codely-cli/memory/topics/_INDEX.md`；注入面只留本行指针，不再逐条列名（省约 6KB 注入成本）。",
    u"- [memory-gate] 索引生成器=`.codely-cli/memory/curator/gen-topic-index.py`：新增/删除 topic 后必须重跑，否则导航与磁盘不一致。",
]
if APPLY:
    pc.lines[hi:ti + 1] = [nl + "\n" for nl in NEW_IDX]
say("  REPL 索引块 %d 行 -> %d 行" % (n_idx, len(NEW_IDX)))
for nl in NEW_IDX:
    say("       + %s" % nl[:110])

pc.save()

# ===================== 后检 =====================
say("")
say("=== 后检 ===")
if not APPLY:
    say("  dry-run 模式：文件未改动，后检跳过（--apply 时执行）")
else:
  for path, gone, kept in [
    (PROJ_MEM,
     ["- [2026-12-08 11:54:59]", "- [2026-12-08 11:55:06]", "- [2026-12-08 11:55:20]",
      "- [2026-12-03 19:00:01]", "- [2026-12-03 23:51:57]", "- [2026-12-04 01:26:00]",
      "- [2026-12-04 09:41:07]",
      "- [2026-12-04 11:51:28] [2026-12-04] 首页 GUI 验收取证工具链（build/qa",
      "- [2026-12-04 02:14:06]",
      "- [2026-12-04 08:57:46]", "- [2026-12-04 11:18:44]", "- [2026-12-05 00:26:39]"],
     ["- [2026-12-04 00:30:30]", "- [2026-12-03 20:23:31]", "- [2026-12-08 19:13:53]",
      "- [2026-12-09 00:19:21]", "- [2026-12-04 00:31:02]", "- [2026-12-03 15:40:11]",
      "- [2026-12-02 11:42:58]", "- [2026-12-08 11:55:38]", "- [2026-12-04 13:09:12]",
      "### Reference", "### Project", "### Feedback", "### User"]),
    (PROJ_CODELY,
     ["- [2026-11-11 立 · 2026-11-19 校订] 本机自启白名单",
      "- agent-ownership-mechanism.md（0 条）="],
     ["- [2026-12-08] 【卡通渲染 shader 定案】", "- [2026-11-07 00:26:02]",
      "- [2026-11-07 立 · 2026-11-20 压缩] 堵/坏/卡点闭环 16 类",
      "- [2026-11-11 14:24:20] 两条机队级定案",
      "## Codely Structured Memories", "### User", "### Feedback", "### Project", "### Reference"]),
]:
    with io.open(path, "r", encoding="utf-8", newline="") as f:
        txt = f.read()
    bad = [a for a in gone if a in txt]
    lost = [a for a in kept if a not in txt]
    say("  %s" % os.path.basename(path))
    say("    应消失仍存在: %s" % (bad if bad else "无"))
    say("    应保留却丢失: %s" % (lost if lost else "无"))
    if bad or lost:
        raise AssertionError("后检失败 %s bad=%s lost=%s" % (path, bad, lost))

# 残留 modules/ 与 G 盘符扫描
with io.open(PROJ_MEM, "r", encoding="utf-8", newline="") as f:
    txt = f.read()
import re
say("  残留裸 `modules/`（未带 engine/SiliconEarth 前缀）:")
hits = [m.start() for m in re.finditer(r"(?<!SiliconEarth/)modules/", txt)]
for h in hits:
    seg = txt[max(0, h - 60):h + 60].replace("\n", " ")
    say("    ... %s ..." % seg)
say("    共 %d 处" % len(hits))
say("  残留 G 盘符:")
gh = [m.start() for m in re.finditer(r"(?<![A-Za-z0-9])G\\", txt)]
for h in gh:
    say("    ... %s ..." % txt[max(0, h - 60):h + 60].replace("\n", " "))
say("    共 %d 处" % len(gh))

# ===================== 回执 =====================
RECEIPT = r"D:\FluxGroup\.codely-cli\memory\curator\patch-receipt-20261209.txt"
with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(log))
say("")
say("回执 -> %s" % RECEIPT)
say("APPLY=%s" % APPLY)
