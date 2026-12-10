# -*- coding: utf-8 -*-
"""patch5：同题多版合并 + 超长摘要化（A 组 PV 判例库 4→1，B 组 PBR 6→2）。

红线：删除必先归档全文（即使 topics 已有全文，仍归档一份带行号的全量）。
操作：del 7 条（归档后删）、repl 3 条（整行改写为 ≤1500B 摘要 + 指针）。
"""
import io
import os
import shutil
import sys

APPLY = "--apply" in sys.argv
MEM = r"D:\FluxGroup\.codely-cli\memory.md"
ARCHIVE = r"D:\FluxGroup\.codely-cli\memory\topics\memory-slim-archive-20261209.md"
SNAP = r"D:\FluxGroup-store\backups\memory-snapshot-20261209\prepatch5-memory.md"
RECEIPT = r"D:\FluxGroup\.codely-cli\memory\curator\patch5-receipt-20261209.txt"

# del：锚点 = 行首长前缀
DELS = [
    u"- [2026-12-07 19:04:39] 吸嘟嘟 PV 关键帧一致性事故的总根因",
    u"- [2026-12-07 19:23:46] 吸嘟嘟 PV R1 收口三条判例",
    u"- [2026-12-07 19:36:26] 吸嘟嘟 PV v8a/v8b 判废",
    u"- [2026-12-08 13:48:52] [2026-12-08] [团结/URP batchmode 离屏渲染四坑",
    u"- [2026-12-08 14:26:18] [2026-12-08] [卡通地表 PBR 辨识度优化",
    u"- [2026-12-08 14:41:35] [2026-12-08] [3A级卡通PBR贴图 v3 重制",
    u"- [2026-12-08 16:12:49] [2026-12-08] [呈审终审抓出的两类系统性假绿",
]

# repl：锚点 → 新整行
REPLS = [
    (u"- [2026-12-07 23:09:56] PV 关键帧审查判例库",
     u"- [2026-12-07 23:09:56] PV 关键帧审查判例库 §一~§十，全文=`topics/pv-master-ref-drift-20261207.md`"
     u"（已并入同日 19:04 REF 事故总根因、19:23 R1 三判例、19:36 v8 判废两判例）。跨项目六条："
     u"①机检假绿有三种形态（代码 bug／取样有偏／指标无效）——派生量先在已知正例验、判不了的项别硬造指标；"
     u"②判缺陷前先核定版参考图有没有该元素，撤销判定只需「参考图里有没有」；"
     u"③目视提问必须中性，预设立场会诱导模型顺着答——改用并排两图问「是否同一类东西」；"
     u"④定版图优先于正身文档（文档会互相矛盾且过期，定版图是唯一实物锚点）；"
     u"⑤角色锁文件本身不可信，每条规格回定版图核；"
     u"⑥REF 表指向废件＝事故总根因，母版「更新」≠「更好」，须先查它为满足什么而生成。"
     u"工具坑：read_image 预算耗尽改 analyze_video 且同图问两轮；edit_mode=local 蒙版外非零改动；"
     u"check_task 查无≠未产出；seedream_pro 的 image_size 非硬约束。"),
    (u"- [2026-12-08 22:50:18] [2026-12-08] [卡通地表PBR工艺判例",
     u"- [2026-12-08 22:50:18] 卡通地表 PBR 工艺判例（三席群审+终审四轮，全文=`topics/cartoon-terrain-pbr-20261208.md`，"
     u"已并入同日 URP batchmode 离屏四坑、辨识度四专家团诊断、v3 重制方法）。核心："
     u"①「卡通=删光细节」是错误等式，手绘感=被选择过的有向分档细节；"
     u"②原始手绘 albedo 是细节正源但反推前必须光照中和；③烘焙光不能当几何（corr(albedo,H)=0.836 须降到<0.6）；"
     u"④Roughness/AO 必须独立材质非明度副本；⑤albedo 反推 Height 只对块状硬质成立；"
     u"⑥源图 512 半幅周期须用可平铺低频位移场 warp；⑦脏旧写实原画先风格化清洗；"
     u"⑧URP 的 MR 打包 A=smoothness(=255−R)。铁律：单样件过闸≠全套过、作者自检全绿≠可呈、"
     u"独立终审每轮都抓互补问题、交付前必须全量重跑。"),
    (u"- [2026-12-08 15:52:34] [2026-12-08] [判据加固",
     u"- [2026-12-08 15:52:34] PBR 判据加固·「自洽重算型假绿」（跨项目复用，已并入同日终审两类系统性假绿）："
     u"质量席构造 5 类同时改「源与派生」保持自洽的坏样件，全部骗过构造性一致性闸。必须叠加三类判据："
     u"①分块统计（局部错位被全图 IoU 平均掉，8×8 分块最小 IoU 才抓到）；"
     u"②绝对值域（查 Height 动态范围 p95-p5、Roughness 中位）；"
     u"③有符号相关（abs(corr) 会放过符号翻转，须限定 ≤-0.85）。"
     u"阈值铁律：不能卡死已知样例的量化中点（如 0.14/0.16 间取 0.15），须取 good 上界与 bad 下界间留 ≥20% 余量；"
     u"标定脚本必须 import 最终闸自身函数。诚信铁律：docstring 写 DEPRECATED 不算废弃，"
     u"须 import-time raise 实测 rc=1；代码与文档口径全场统一。"
     u"版本 v1 单向→v2 构造性一致→v3 分块+值域+有符号→v4 唯一闸 25 项。"
     u"正身=subsidiaries/media/StylizedTerrain/qc_align_v4.py + WORKFLOW v7。"),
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

say("=== patch5 锚点预检 ===")
FAIL = []
for a in DELS:
    c = sum(1 for ln in lines if ln.startswith(a))
    say("  [del %s] hits=%d :: %s" % ("OK" if c == 1 else "FAIL", c,
                                      a[:52].encode("ascii", "replace").decode("ascii")))
    if c != 1:
        FAIL.append(("del", a))
for a, new in REPLS:
    c = sum(1 for ln in lines if ln.startswith(a))
    say("  [repl %s] hits=%d :: %s" % ("OK" if c == 1 else "FAIL", c,
                                       a[:52].encode("ascii", "replace").decode("ascii")))
    if c != 1:
        FAIL.append(("repl", a))

if FAIL:
    say("")
    say("锚点预检失败 %d 处，拒绝落盘：%s" % (len(FAIL), FAIL))
    with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(log))
    sys.exit(1)

# 应用
archived = []
out_lines = []
del_set = set(DELS)
repl_map = dict(REPLS)
for ln in lines:
    hit_del = next((a for a in DELS if ln.startswith(a)), None)
    if hit_del:
        archived.append((hit_del, ln))
        continue
    hit_repl = next((a for a, _ in REPLS if ln.startswith(a)), None)
    if hit_repl:
        out_lines.append(repl_map[hit_repl])
        continue
    out_lines.append(ln)

say("")
say("=== 删除 7 条（全文归档） ===")
for a, ln in archived:
    say("  归档 %d 字节 :: %s" % (len(ln.encode("utf-8")), a[:52].encode("ascii", "replace").decode("ascii")))

say("")
say("=== 重写 3 条 ===")
for a, new in REPLS:
    old_len = sum(len(ln.encode("utf-8")) for ln in lines if ln.startswith(a))
    say("  %d -> %d 字节 :: %s" % (old_len, len(new.encode("utf-8")),
                                   a[:46].encode("ascii", "replace").decode("ascii")))

new_txt = "\n".join(out_lines)

say("")
say("=== 落盘 ===")
if not APPLY:
    say("  dry-run：文件未改动（加 --apply 落盘）")
    say("  预计 lines %d->%d  bytes %d->%d（省 %d）" % (
        before_l, len(out_lines), before_b, len(new_txt.encode("utf-8")),
        before_b - len(new_txt.encode("utf-8"))))
    with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(log))
    sys.exit(0)

# 归档文件
with io.open(ARCHIVE, "w", encoding="utf-8", newline="\n") as f:
    f.write(u"# 瘦身归档 · 2026-12-09（patch5 同题合并删下的 7 条全文）\n\n")
    f.write(u"> 处置：同题多版合并，旧版全文归档至此，记忆面只留现行摘要 + topics 指针。\n")
    f.write(u"> 关联：A 组 PV 判例库 4→1（并入 L41）、B 组 PBR 6→2（并入 L203 / L193）。\n\n")
    for a, ln in archived:
        f.write(u"<!-- anchor=%s bytes=%d -->\n" % (a, len(ln.encode("utf-8"))))
        f.write(ln + u"\n\n")
say("  归档 -> %s" % ARCHIVE)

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
        u"PV 关键帧审查判例库 §一~§十",
        u"卡通地表 PBR 工艺判例（三席群审",
        u"PBR 判据加固·「自洽重算型假绿」"]
must_not = DELS + [u"团结/URP batchmode 离屏渲染四坑",
                   u"卡通地表 PBR 辨识度优化",
                   u"3A级卡通PBR贴图 v3 重制",
                   u"呈审终审抓出的两类系统性假绿"]
bad = [a for a in must_not if a in t]
lost = [a for a in must if a not in t]
say("  应消失仍存在: %s" % (bad if bad else "无"))
say("  应保留却丢失: %s" % (lost if lost else "无"))
if bad or lost:
    say("  !! 后检失败")
    with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(log))
    sys.exit(1)

# 归档完整性
arc = io.open(ARCHIVE, "r", encoding="utf-8", newline="").read()
miss = [a for a in DELS if a not in arc]
say("  归档缺条: %s" % (miss if miss else "无"))
if miss:
    say("  !! 归档不完整，拒绝")
    with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(log))
    sys.exit(1)

say("")
say("APPLY=True EXIT=0")
with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(log))
print("回执 -> %s" % RECEIPT)
