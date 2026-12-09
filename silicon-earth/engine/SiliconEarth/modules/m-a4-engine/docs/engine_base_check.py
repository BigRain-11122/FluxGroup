# -*- coding: utf-8 -*-
"""engine_base_check · 引擎基座体检（ENGINE-BASE v1 §五）。只读，rc=0 全过 / 1 任一失败。

查：编辑器版本钉死 · 包清单只含已登记依赖 · packages-lock 在 · .gitignore 拦生成物 ·
   运行时脚本零磁盘写（不得写世界数据）· 上次构建产物存在且区域视图与导出同日 · verify 脚本可运行。
用法：python modules/m-a4-engine/docs/engine_base_check.py
"""
import json
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, ".."))
PROJ = os.path.abspath(os.path.join(MOD, "..", "..", "engine"))
SE = os.path.abspath(os.path.join(MOD, "..", ".."))
PIN = "2022.3.62t19"
ALLOWED = {"com.unity.2d.sprite", "com.unity.2d.tilemap", "com.unity.feature.2d", "com.unity.test-framework",
           "com.unity.textmeshpro", "com.unity.ugui", "com.unity.ide.visualstudio", "com.unity.ide.vscode",
           "com.unity.render-pipelines.universal"}
ok = True


def check(cond, msg):
    global ok
    print(("PASS  " if cond else "FAIL  ") + msg)
    ok = ok and cond


def read(p):
    return open(p, encoding="utf-8").read() if os.path.exists(p) else ""


ver = read(os.path.join(PROJ, "ProjectSettings", "ProjectVersion.txt"))
check(ver.startswith("m_EditorVersion: " + PIN), "编辑器版本钉死 %s" % PIN)
man = json.loads(read(os.path.join(PROJ, "Packages", "manifest.json")) or "{}").get("dependencies", {})
extra = sorted(k for k in man if not k.startswith("com.unity.modules.") and k not in ALLOWED)
check(not extra, "包清单只含已登记依赖（多出：%s）" % (extra or "无"))
check(os.path.exists(os.path.join(PROJ, "Packages", "packages-lock.json")), "packages-lock.json 在（包版本锁定）")
gi = read(os.path.join(PROJ, ".gitignore"))
check(all(x in gi for x in ("Library/", "Temp/", "Build/", "UserSettings/", "obj/")), ".gitignore 拦 Library/Temp/Build/UserSettings/obj")
check(os.path.exists(os.path.join(PROJ, "OWNERS.json")), "OWNERS.json 在（D17 所有权表，集成席独占）")
check(os.path.exists(os.path.join(SE, "tools", "engine_guard.py")), "tools/engine_guard.py 在（越界机械判）")
bad = []
for root, _, files in os.walk(os.path.join(PROJ, "Assets", "Scripts")):
    for f in files:
        if f.endswith(".cs") and re.search(r"File\.(Write|Append|Create|Delete|Move|Copy)|StreamWriter\(|Directory\.(Create|Delete)", read(os.path.join(root, f))):
            bad.append(f)
check(not bad, "运行时脚本不写盘（命中：%s）" % (bad or "无"))
exe = os.path.join(PROJ, "Build", "Windows", "SiliconEarth.exe")
snap = os.path.join(PROJ, "Build", "Windows", "region-view.json")
have = os.path.exists(exe) and os.path.exists(snap)
check(have, "上次构建产物在（exe + region-view.json）——不在就跑 FirstStreetBuild.BuildWindows")
if have:
    try:
        day = json.load(open(snap, encoding="utf-8")).get("day")
        t = json.load(open(os.path.join(SE, "modules", "m-w2-clock", "data", "time.json"), encoding="utf-8")).get("day")
        check(day == t, "包内区域视图与世界同日（包 %s / 世界 %s）——不同就重建" % (day, t))
    except Exception as e:
        check(False, "读快照失败 " + type(e).__name__)
r = subprocess.run([sys.executable, os.path.join(HERE, "verify_region_view.py")], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
check(r.returncode == 0, "verify_region_view rc=0")
print("结论：" + ("通过" if ok else "有失败项"))
sys.exit(0 if ok else 1)
