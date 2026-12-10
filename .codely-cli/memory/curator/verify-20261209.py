# -*- coding: utf-8 -*-
"""核验所有待改路径的真值 + 导出补充行。只读。"""
import io, os, json

OUT = r"D:\FluxGroup\.codely-cli\memory\curator\verify-20261209.txt"
PROJ_MEM = r"D:\FluxGroup\.codely-cli\memory.md"

# (标签, 路径, 期望)  期望: 'dir' / 'file' / None=只报存在性
CHECKS = [
    # ---- PV 工程根 ----
    ("PV根", r"D:\FluxGroup\subsidiaries\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll\subsidiaries\cph4\tools\pv", "dir"),
    ("PV v10clip", r"D:\FluxGroup\subsidiaries\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll\subsidiaries\cph4\tools\pv\build\02_clip\v10", "dir"),
    ("PV 09_pv", r"D:\FluxGroup\subsidiaries\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll\subsidiaries\cph4\tools\pv\build\09_pv", "dir"),
    ("PV V10RECEIPT", r"D:\FluxGroup\subsidiaries\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll\subsidiaries\cph4\tools\pv\storyboard\V10-RECEIPT-20261209.md", "file"),
    ("PV build_v10", r"D:\FluxGroup\subsidiaries\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll\subsidiaries\cph4\tools\pv\build_v10.py", "file"),
    ("PV up60_v10", r"D:\FluxGroup\subsidiaries\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll\subsidiaries\cph4\tools\pv\up60_v10.py", "file"),
    ("PV cuts_json", r"D:\FluxGroup\subsidiaries\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll\subsidiaries\cph4\tools\pv\build\09_pv\PV_v10_cuts.json", "file"),
    ("PV pv_lint", r"D:\FluxGroup\subsidiaries\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll\subsidiaries\cph4\tools\pv\pv_lint.py", "file"),
    ("PV STATE", r"D:\FluxGroup\subsidiaries\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll\subsidiaries\cph4\tools\pv\PV-STATE.json", "file"),
    ("PV MASTER v2", r"D:\FluxGroup\subsidiaries\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll\subsidiaries\cph4\tools\pv\storyboard\PV-MASTER-PLAN-v2.md", "file"),
    ("PV MASTER v3", r"D:\FluxGroup\subsidiaries\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll\subsidiaries\cph4\tools\pv\storyboard\PV-MASTER-PLAN-v3.md", "file"),
    ("PV night_produce", r"D:\FluxGroup\subsidiaries\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll\subsidiaries\cph4\tools\pv\night_produce.md", "file"),
    # ---- silicon-earth modules 现址 ----
    ("OLD modules", r"D:\FluxGroup\silicon-earth\modules", "dir"),
    ("NEW modules", r"D:\FluxGroup\silicon-earth\engine\SiliconEarth\modules", "dir"),
    ("m-p1-resident", r"D:\FluxGroup\silicon-earth\engine\SiliconEarth\modules\m-p1-resident", "dir"),
    ("m-a1-tile", r"D:\FluxGroup\silicon-earth\engine\SiliconEarth\modules\m-a1-tile", "dir"),
    ("m-b4-billing", r"D:\FluxGroup\silicon-earth\engine\SiliconEarth\modules\m-b4-billing", "dir"),
    ("m-w2-clock", r"D:\FluxGroup\silicon-earth\engine\SiliconEarth\modules\m-w2-clock", "dir"),
    ("m-a4-engine", r"D:\FluxGroup\silicon-earth\engine\SiliconEarth\modules\m-a4-engine", "dir"),
    ("m-a3-scene", r"D:\FluxGroup\silicon-earth\engine\SiliconEarth\modules\m-a3-scene", "dir"),
    ("m-f1-contracts", r"D:\FluxGroup\silicon-earth\engine\SiliconEarth\modules\m-f1-contracts", "dir"),
    ("SE tools", r"D:\FluxGroup\silicon-earth\tools", "dir"),
    ("SE ugc", r"D:\FluxGroup\silicon-earth\ugc", "dir"),
    ("SE DOMAINS", r"D:\FluxGroup\silicon-earth\DOMAINS.md", "file"),
    # ---- engine assets ----
    ("ASSETS _Reference", r"D:\FluxGroup\silicon-earth\engine\Assets\_Reference", "dir"),
    ("MK-Toon URP", r"D:\FluxGroup\silicon-earth\engine\Assets\_Reference\MK-Toon\MKToon\Shader\URP", "dir"),
    ("MK-Toon Lib", r"D:\FluxGroup\silicon-earth\engine\Assets\_Reference\MK-Toon\Shader\Lib", "dir"),
    ("OLD Assets\\MK", r"D:\FluxGroup\silicon-earth\engine\Assets\MK", "dir"),
    ("_Ref POLYGON", r"D:\FluxGroup\silicon-earth\engine\Assets\_Reference\POLYGON", "dir"),
    ("_Ref COZY", r"D:\FluxGroup\silicon-earth\engine\Assets\_Reference\COZY", "dir"),
    ("_Ref SW2", r"D:\FluxGroup\silicon-earth\engine\Assets\_Reference\StylizedWater2", "dir"),
    ("TP Water SW2", r"D:\FluxGroup\silicon-earth\engine\Assets\ThirdParty\Water\StylizedWater2", "dir"),
    ("TP VFX COZY", r"D:\FluxGroup\silicon-earth\engine\Assets\ThirdParty\VFX\COZY", "dir"),
    ("COZY prefab A", r"D:\FluxGroup\silicon-earth\engine\Assets\ThirdParty\VFX\COZY\Packages\com.distantlands.cozy.core\Content\Prefabs\Cozy Weather Sphere.prefab", "file"),
    ("COZY prefab B", r"D:\FluxGroup\silicon-earth\engine\Assets\ThirdParty\VFX\COZY\Packages\com.distantlands.cozy.core\Content\Resources\Cozy Prefabs\Cozy Weather Sphere.prefab", "file"),
    ("SiliconToon", r"D:\FluxGroup\silicon-earth\engine\Assets\SiliconToon", "dir"),
    ("SiliconWeather", r"D:\FluxGroup\silicon-earth\engine\Assets\SiliconWeather", "dir"),
    ("_Archive VoxelForge", r"D:\FluxGroup\silicon-earth\engine\Assets\_Archive\VoxelForge", "dir"),
    ("engine Tools", r"D:\FluxGroup\silicon-earth\engine\Tools", "dir"),
    ("ProjectVersion", r"D:\FluxGroup\silicon-earth\engine\ProjectSettings\ProjectVersion.txt", "file"),
    # ---- fleet ----
    ("fleet dir", r"D:\FluxGroup\subsidiaries\cph4\fleet", "dir"),
    ("AUTOMATION-MAX-v1", r"D:\FluxGroup\subsidiaries\cph4\fleet\AUTOMATION-MAX-v1.md", "file"),
    ("AUTONOMY-SYSTEM-v1", r"D:\FluxGroup\subsidiaries\cph4\fleet\AUTONOMY-SYSTEM-v1.md", "file"),
    ("AUTONOMY-V3", r"D:\FluxGroup\subsidiaries\cph4\fleet\AUTONOMY-V3.md", "file"),
    ("CEO-DEMAND-BOARD", r"D:\FluxGroup\subsidiaries\cph4\fleet\CEO-DEMAND-BOARD.md", "file"),
    ("CEO-DEMAND-LEDGER", r"D:\FluxGroup\subsidiaries\cph4\fleet\CEO-DEMAND-LEDGER-v1.json", "file"),
    ("BLOCKER-LOOP", r"D:\FluxGroup\subsidiaries\cph4\fleet\BLOCKER-LOOP.md", "file"),
    ("BLOCKER-TAXONOMY", r"D:\FluxGroup\subsidiaries\cph4\fleet\BLOCKER-TAXONOMY-v1.json", "file"),
    ("TAXONOMY-v1", r"D:\FluxGroup\subsidiaries\cph4\fleet\TAXONOMY-v1.json", "file"),
    ("MODEL-COMPUTE", r"D:\FluxGroup\subsidiaries\cph4\fleet\MODEL-COMPUTE.json", "file"),
    ("OS-MATRIX", r"D:\FluxGroup\subsidiaries\cph4\fleet\OS-MATRIX-v1.json", "file"),
    ("LINES-v1", r"D:\FluxGroup\subsidiaries\cph4\fleet\LINES-v1.json", "file"),
    ("DELETED-20261202", r"D:\FluxGroup\subsidiaries\cph4\fleet\DELETED-20261202.md", "file"),
    ("demand_audit", r"D:\FluxGroup\subsidiaries\cph4\tools\fleet\demand_audit.py", "file"),
    ("blocker_loop", r"D:\FluxGroup\subsidiaries\cph4\tools\fleet\blocker_loop.py", "file"),
    ("work_matrix", r"D:\FluxGroup\subsidiaries\cph4\tools\fleet\work_matrix.py", "file"),
    ("station_drive", r"D:\FluxGroup\subsidiaries\cph4\tools\fleet\station_drive.py", "file"),
    ("os_matrix", r"D:\FluxGroup\subsidiaries\cph4\tools\fleet\os_matrix.py", "file"),
    ("vault", r"D:\FluxGroup\subsidiaries\cph4\tools\fleet\vault.py", "file"),
    ("budget-gate", r"D:\FluxGroup\subsidiaries\cph4\tools\memory-budget-gate.py", "file"),
    ("restore-startup", r"D:\FluxGroup\subsidiaries\cph4\tools\restore-startup.sh", "file"),
    ("machine-state", r"D:\FluxGroup\.codely-cli\machine-state.ps1", "file"),
    # ---- topics 项目 ----
    ("T voxel3a", r"D:\FluxGroup\.codely-cli\memory\topics\silicon-voxel-3a-direction-20261207.md", "file"),
    ("T fleet-repo-gov", r"D:\FluxGroup\.codely-cli\memory\topics\fleet-repo-governance-20261130-1203.md", "file"),
    ("T xidudu-cog", r"D:\FluxGroup\.codely-cli\memory\topics\xidudu-cognition-20261203.md", "file"),
    ("T pv-v3-lessons", r"D:\FluxGroup\.codely-cli\memory\topics\mem-20261204-pv-v3-pipeline-lessons.md", "file"),
    ("T pv-master-drift", r"D:\FluxGroup\.codely-cli\memory\topics\pv-master-ref-drift-20261207.md", "file"),
    ("T sitoon-weather", r"D:\FluxGroup\.codely-cli\memory\topics\silicon-toon-weather-selfdeveloped-20261208.md", "file"),
    ("T cozy-uprp", r"D:\FluxGroup\.codely-cli\memory\topics\cozy-weather-uprp-landing-20261208.md", "file"),
    ("T cartoon-sel", r"D:\FluxGroup\.codely-cli\memory\topics\cartoon-shader-selection-20261208.md", "file"),
    ("T se-dir-canon", r"D:\FluxGroup\.codely-cli\memory\topics\silicon-earth-directory-canon-20261208.md", "file"),
    ("T se-reorg", r"D:\FluxGroup\.codely-cli\memory\topics\silicon-earth-reorg-exec-20261208.md", "file"),
    ("T se-world-canon", r"D:\FluxGroup\.codely-cli\memory\topics\silicon-world-canon-20261203.md", "file"),
    # ---- topics 全局 ----
    ("G T pipeline-disc", r"C:\Users\sjs20\.codely-cli\memory\topics\mem-20261120-pipeline-change-discipline.md", "file"),
    ("G topics dir", r"C:\Users\sjs20\.codely-cli\memory\topics", "dir"),
    # ---- 备份 / 已删 ----
    ("BK retired-1203", r"D:\FluxGroup-store\backups\memory-retired-20261203", "dir"),
    ("BK snapshot-1209", r"D:\FluxGroup-store\backups\memory-snapshot-20261209", "dir"),
    ("BK git-mirrors", r"D:\FluxGroup-store\backups\git-mirrors", "dir"),
    ("build qa glass", r"D:\FluxGroup\build\qa\glass", "dir"),
    ("Desktop FluxGroup", r"C:\Users\sjs20\Desktop\FluxGroup", "dir"),
    ("Desktop 吸嘟嘟", r"C:\Users\sjs20\Desktop\吸嘟嘟", "dir"),
]

buf = []
buf.append("########## PATH VERIFY")
ok = miss = wrong = 0
for label, p, kind in CHECKS:
    ex = os.path.exists(p)
    if not ex:
        miss += 1
        buf.append("MISSING  %-22s %s" % (label, p))
        continue
    if kind == "dir" and not os.path.isdir(p):
        wrong += 1
        buf.append("NOTDIR   %-22s %s" % (label, p))
        continue
    if kind == "file" and not os.path.isfile(p):
        wrong += 1
        buf.append("NOTFILE  %-22s %s" % (label, p))
        continue
    ok += 1
    buf.append("OK       %-22s %s" % (label, p))
buf.append("# ok=%d missing=%d wrongtype=%d total=%d" % (ok, miss, wrong, len(CHECKS)))
buf.append("")

# ---- 补充行导出 ----
with io.open(PROJ_MEM, encoding="utf-8") as f:
    lines = f.read().split("\n")
buf.append("########## EXTRA LINES (proj-memory)")
for n in [228, 229, 230, 10, 11, 12, 13, 15]:
    if 1 <= n <= len(lines):
        buf.append("=== L%d ===" % n)
        buf.append(lines[n - 1])
        buf.append("")

# ---- topics 目录清单 ----
for tag, d in [("PROJ-TOPICS", r"D:\FluxGroup\.codely-cli\memory\topics"),
               ("GLOB-TOPICS", r"C:\Users\sjs20\.codely-cli\memory\topics")]:
    buf.append("########## %s :: %s" % (tag, d))
    if os.path.isdir(d):
        names = sorted(x for x in os.listdir(d) if x.lower().endswith(".md"))
        buf.append("# count=%d" % len(names))
        for n in names:
            buf.append(n)
    else:
        buf.append("# DIR MISSING")
    buf.append("")

with io.open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(buf))
print("WROTE %s  ok=%d missing=%d wrong=%d" % (OUT, ok, miss, wrong))
