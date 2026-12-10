# -*- coding: utf-8 -*-
"""第三轮核验：modules/engine 具体文件、玻璃正身、夜班任务、curator 报告。只读。"""
import io, os, subprocess

OUT = r"D:\FluxGroup\.codely-cli\memory\curator\verify3-20261209.txt"
buf = []

MOD = r"D:\FluxGroup\silicon-earth\engine\SiliconEarth\modules"
ENG = r"D:\FluxGroup\silicon-earth\engine"
SE = r"D:\FluxGroup\silicon-earth"
PV = r"D:\FluxGroup\subsidiaries\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll\subsidiaries\cph4\tools\pv"

CHECKS = [
    # modules 内部文件
    ("p1 LLM-RULES", os.path.join(MOD, r"m-p1-resident\subsidiaries\cph4\docs\LLM-GENERATION-RULES-v1.md"), "file"),
    ("p1 AGENT-ARCH", os.path.join(MOD, r"m-p1-resident\subsidiaries\cph4\docs\AGENT-ARCHITECTURE-v1.md"), "file"),
    ("p1 opportunities", os.path.join(MOD, r"m-p1-resident\src\cognition\opportunities.py"), "file"),
    ("p1 agent_core", os.path.join(MOD, r"m-p1-resident\src\cognition\agent_core.py"), "file"),
    ("p1 gen_wave3", os.path.join(MOD, r"m-p1-resident\src\census\gen_wave3.py"), "file"),
    ("p1 llm_fill", os.path.join(MOD, r"m-p1-resident\src\census\llm_fill.py"), "file"),
    ("p1 behavior dir", os.path.join(MOD, r"m-p1-resident\data\behavior"), "dir"),
    ("p1 voices", os.path.join(MOD, r"m-p1-resident\data\voices"), "dir"),
    ("p1 faction-profiles", os.path.join(MOD, r"m-p1-resident\spec\faction-profiles.json"), "file"),
    ("p1 tests agent_core", os.path.join(MOD, r"m-p1-resident\tests\test_agent_core.py"), "file"),
    ("w2 engine.py", os.path.join(MOD, r"m-w2-clock\engine.py"), "file"),
    ("w2 data dir", os.path.join(MOD, r"m-w2-clock\data"), "dir"),
    ("a1 tile12m", os.path.join(MOD, r"m-a1-tile\data\voxel\tile12m"), "dir"),
    ("a1 tile12m-hd", os.path.join(MOD, r"m-a1-tile\data\voxel\tile12m-hd"), "dir"),
    ("b4 MODULE.md", os.path.join(MOD, r"m-b4-billing\MODULE.md"), "file"),
    ("b4 ledger.py", os.path.join(MOD, r"m-b4-billing\src\ledger.py"), "file"),
    ("b4 order.schema", os.path.join(MOD, r"m-b4-billing\CONTRACTS\order.schema.json"), "file"),
    ("a4 engine_base_check", os.path.join(MOD, r"m-a4-engine\subsidiaries\cph4\docs\engine_base_check.py"), "file"),
    ("a4 verify_region_view", os.path.join(MOD, r"m-a4-engine\subsidiaries\cph4\docs\verify_region_view.py"), "file"),
    # engine 顶层
    ("eng OWNERS.json", os.path.join(ENG, "OWNERS.json"), "file"),
    ("eng ENGINE-BASE-v1", os.path.join(ENG, "ENGINE-BASE-v1.md"), "file"),
    ("eng DIRECTORY-CANON-v1", os.path.join(ENG, "DIRECTORY-CANON-v1.md"), "file"),
    ("eng SiliconToon ARCH", os.path.join(ENG, r"Assets\SiliconToon\ARCHITECTURE.md"), "file"),
    ("eng REUSE-FIRST-PLAN", os.path.join(ENG, r"subsidiaries\cph4\tools\REUSE-FIRST-PLAN.md"), "file"),
    ("eng CLOSURE-PLAN", os.path.join(ENG, r"subsidiaries\cph4\tools\CLOSURE-PLAN-20261208.md"), "file"),
    ("eng FULL-MIGRATION", os.path.join(ENG, r"subsidiaries\cph4\tools\FULL-MIGRATION-PLAN.md"), "file"),
    ("eng MIGRATION-STATUS", os.path.join(ENG, r"subsidiaries\cph4\tools\MIGRATION-STATUS.md"), "file"),
    ("eng ITERATION-STATUS", os.path.join(ENG, r"subsidiaries\cph4\tools\ITERATION-STATUS.md"), "file"),
    ("eng REVIEW-SUMMARY", os.path.join(ENG, r"subsidiaries\cph4\tools\REVIEW-SUMMARY.md"), "file"),
    ("eng PROGRESS-1209", os.path.join(ENG, r"subsidiaries\cph4\tools\PROGRESS-20261209.md"), "file"),
    ("eng closure-reports", os.path.join(ENG, r"subsidiaries\cph4\tools\closure-reports"), "dir"),
    ("eng genshin-gap", os.path.join(ENG, r"subsidiaries\cph4\tools\genshin-mmorpg-shader-gap.md"), "file"),
    ("eng genshin-water", os.path.join(ENG, r"subsidiaries\cph4\tools\genshin-water-recipe.md"), "file"),
    ("eng sw2-analysis", os.path.join(ENG, r"subsidiaries\cph4\tools\stylizedwater2-analysis.md"), "file"),
    ("eng CozySiliconBridge", os.path.join(ENG, r"Assets\SiliconWeather\Runtime\CozySiliconBridge.cs"), "file"),
    ("eng THIRD-NOTICES", os.path.join(ENG, "THIRD-PARTY-NOTICES.md"), "file"),
    ("eng Showcase Polygon", os.path.join(ENG, r"Assets\Showcase\Polygon"), "dir"),
    ("eng Showcase Water", os.path.join(ENG, r"Assets\Showcase\Water"), "dir"),
    # silicon-earth tools
    ("se supervisor.py", os.path.join(SE, r"tools\supervisor.py"), "file"),
    ("se autoloop.py", os.path.join(SE, r"tools\autoloop.py"), "file"),
    ("se intake_watch.py", os.path.join(SE, r"tools\intake_watch.py"), "file"),
    ("se engine_guard.py", os.path.join(SE, r"tools\engine_guard.py"), "file"),
    ("se advance.py", os.path.join(SE, r"tools\advance.py"), "file"),
    ("se ugc INTAKE", os.path.join(SE, r"ugc\INTAKE.md"), "file"),
    ("se DECISIONS.md", os.path.join(SE, "DECISIONS.md"), "file"),
    # 玻璃 GUI 正身 / 证据
    ("GLASS LIQUID-GLASS-v1", r"D:\FluxGroup\subsidiaries\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll\subsidiaries\cph4\docs\architecture\LIQUID-GLASS-v1.md", "file"),
    ("GLASS ART-BACKLOG", r"D:\FluxGroup\subsidiaries\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll\subsidiaries\cph4\docs\architecture\ART-BACKLOG-v1.md", "file"),
    ("GLASS UI-LAYERS", r"D:\FluxGroup\subsidiaries\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll\subsidiaries\cph4\docs\architecture\UI-LAYERS-v1.md", "file"),
    ("GLASS UI-AESTHETICS", r"D:\FluxGroup\subsidiaries\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll\subsidiaries\cph4\docs\architecture\UI-AESTHETICS-v1.md", "file"),
    ("GIM root docs", r"D:\FluxGroup\subsidiaries\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll\docs", "dir"),
    ("GIM root", r"D:\FluxGroup\subsidiaries\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll", "dir"),
    # curator / 报告
    ("curator report-1203", r"D:\FluxGroup\.codely-cli\memory\curator\manual-20261203-report.json", "file"),
    ("curator dir", r"D:\FluxGroup\.codely-cli\memory\curator", "dir"),
    ("STARTUP-INV json", r"D:\FluxGroup\STARTUP-INVENTORY-20261111.json", "file"),
    ("STARTUP-INV md", r"D:\FluxGroup\STARTUP-INVENTORY-20261111.md", "file"),
    ("ART-IMPL-OWNER", r"D:\FluxGroup\subsidiaries\cph4\fleet\ART-IMPL-OWNER-20261127.md", "file"),
    # PV 杂项
    ("PV v39 reburn", os.path.join(PV, r"storyboard\PROMPTS-KF-REBURN-20261208-v39.md"), "file"),
    ("PV SCRIPT v3", os.path.join(PV, r"storyboard\SCRIPT-PV-v3.md"), "file"),
    ("PV STORYBOARD v2", os.path.join(PV, r"storyboard\STORYBOARD-PV-v2.md"), "file"),
    ("PV STORYBOARD v3", os.path.join(PV, r"storyboard\STORYBOARD-PV-v3.md"), "file"),
    ("PV CEO-ORDERS", os.path.join(PV, r"storyboard\CEO-ORDERS-PV-v1.md"), "file"),
    ("PV ENABLE-UNATT", os.path.join(PV, "ENABLE-UNATTENDED.cmd"), "file"),
    ("PV desktop pv10", r"C:\Users\sjs20\Desktop\吸嘟嘟\PV验收_20261207\pv10", "dir"),
    ("PV desktop 吸嘟嘟", r"C:\Users\sjs20\Desktop\吸嘟嘟", "dir"),
    ("PV desktop 首页", r"C:\Users\sjs20\Desktop\吸嘟嘟\首页", "dir"),
    ("PV desktop logo", r"C:\Users\sjs20\Desktop\吸嘟嘟\logo", "dir"),
]

buf.append("########## PATH VERIFY 3")
ok = miss = 0
for label, p, kind in CHECKS:
    ex = os.path.exists(p)
    if not ex:
        miss += 1
        buf.append("MISSING  %-24s %s" % (label, p))
        continue
    if kind == "dir" and not os.path.isdir(p):
        buf.append("NOTDIR   %-24s %s" % (label, p))
        continue
    if kind == "file" and not os.path.isfile(p):
        buf.append("NOTFILE  %-24s %s" % (label, p))
        continue
    ok += 1
    buf.append("OK       %-24s %s" % (label, p))
buf.append("# ok=%d missing=%d total=%d" % (ok, miss, len(CHECKS)))
buf.append("")

# ---- GimmeAll 顶层与 docs 树 ----
buf.append("########## LS GimmeAll")
g = r"D:\FluxGroup\subsidiaries\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll"
if os.path.isdir(g):
    for n in sorted(os.listdir(g)):
        buf.append(("D  " if os.path.isdir(os.path.join(g, n)) else "F  ") + n)
buf.append("")

buf.append("########## LS GimmeAll subsidiaries/cph4/docs/architecture")
da = os.path.join(g, r"subsidiaries\cph4\docs\architecture")
if os.path.isdir(da):
    for n in sorted(os.listdir(da)):
        buf.append(("D  " if os.path.isdir(os.path.join(da, n)) else "F  ") + n)
else:
    buf.append("# DIR MISSING")
buf.append("")

# ---- 计划任务 DuduPV-Produce ----
buf.append("########## SCHEDULED TASKS DuduPV")
try:
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "Get-ScheduledTask | Where-Object { $_.TaskName -like '*Dudu*' -or $_.TaskName -like '*PV*' -or $_.TaskName -like '*Memory*' } | Select-Object TaskName,State,LogonType | Format-Table -AutoSize | Out-String"],
                       capture_output=True, text=True, timeout=60)
    buf.append(r.stdout.strip() or "(empty)")
    if r.stderr.strip():
        buf.append("STDERR: " + r.stderr.strip()[:500])
except Exception as e:
    buf.append("ERR %s" % e)
buf.append("")

# ---- engine/Tools 清单 ----
buf.append("########## LS engine/Tools")
et = os.path.join(ENG, "Tools")
if os.path.isdir(et):
    for n in sorted(os.listdir(et)):
        buf.append(("D  " if os.path.isdir(os.path.join(et, n)) else "F  ") + n)
buf.append("")

# ---- curator 目录清单 ----
buf.append("########## LS curator")
cd = r"D:\FluxGroup\.codely-cli\memory\curator"
if os.path.isdir(cd):
    for n in sorted(os.listdir(cd)):
        buf.append(("D  " if os.path.isdir(os.path.join(cd, n)) else "F  ") + n)
buf.append("")

with io.open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(buf))
print("WROTE %s ok=%d missing=%d" % (OUT, ok, miss))
