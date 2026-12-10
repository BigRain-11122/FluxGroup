# -*- coding: utf-8 -*-
"""arch_doc · 由 ARCHITECTURE-v1.json 渲染人读正典（2026-12-09）"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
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
SRC = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "ARCHITECTURE-v1.json")
OUT = os.path.join(ROOT, "subsidiaries", "cph4", "fleet", "ARCHITECTURE-v1.md")
BT = chr(96)

d = json.load(open(SRC, encoding="utf-8"))
L = []
def code(s):
    return BT + s + BT

L.append("# 全集团分层架构 v1（2026-12-09）\n")
L.append("> 本文件由 " + code("subsidiaries/cph4/tools/fleet/arch_doc.py") + " 从 " + code("ARCHITECTURE-v1.json") + " 渲染，**不要手改**；改架构只改 JSON 再重跑。\n")
L.append("> 机检：" + code("python subsidiaries/cph4/tools/fleet/arch_check.py --check") + "（rc 0 通过 / 2 有错）。\n")
L.append("> 目的：" + d.get("purpose", "") + "\n")
L.append("---\n\n## 一、两条线\n")
L.append("| 线 | 名称 | 目录 | 仓库 | 正典 |")
L.append("|---|---|---|---|---|")
L.append("| A | 硅基宇宙 / Silicon Universe | " + code("silicon-earth") + " | 主仓 | " + code("silicon-earth/docs/ARCHITECTURE-MODULES-v1.md") + " |")
L.append("| B | 子公司条线 / Subsidiary Lines | 见下表 | 见下表 | 本文件 |")
L.append("\n---\n\n## 二、线 A：硅基宇宙（七层 · 19 模块）\n")
L.append("模块由各 " + code("silicon-earth/modules/*/module.json") + " 的 " + code("layer") + " 字段定义；机检 " + code("silicon-earth/tools/module_map.py") + "。\n")
L.append("| 层 | 名称 | 模块 | 可并行 | 硬约束 |")
L.append("|---|---|---|---|---|")
rows = [("L0","契约层","f1-contracts",1,"串行·冻结窗口"),
        ("L1","世界内核","w1-regions · w2-clock · w3-settle · w4-history",4,"写集并行·推进串行"),
        ("L2","居民与交互","p1-resident · v3-interact",2,"派生数据禁手写"),
        ("L3","内容生产","r1-intake · r2-translate · a1-tile · a2-bake",4,"GPU 排队"),
        ("L4","世界装配","a3-scene · a4-engine",2,"engine 单实例"),
        ("L5","服务与验收","f2-service · f4-qa · f5-onboard",3,"门禁须自检"),
        ("L6","商业","b1-output · b3-archive · b4-billing",3,"账本只追加")]
for r in rows:
    L.append("| %s | %s | %s | %d | %s |" % r)
L.append("\n---\n\n## 三、线 B：四个子公司\n")
subs = [s for line in d["lines"] if line["id"] == "B" for s in line["subsidiaries"]]
for sub in subs:
    n = sum(len(lay["modules"]) for lay in sub["layers"])
    L.append("### %s / %s\n" % (sub["name_cn"], sub["name_en"]))
    L.append("目录：%s ｜ 仓库：%s ｜ 正典：%s ｜ **可并行单元：%d**\n"
             % ("、".join(code(x) for x in sub["dirs"]), sub["repo"], code(sub["canon"]), n))
    L.append("| 层 | 名称 | 模块 | 写集 |")
    L.append("|---|---|---|---|")
    for lay in sub["layers"]:
        mods = "<br>".join("**%s** %s" % (m["id"], m.get("name","")) for m in lay["modules"])
        paths = "<br>".join(code(p) for m in lay["modules"] for p in m["paths"])
        L.append("| %s | %s | %s | %s |" % (lay["layer"], lay["name"], mods, paths))
    L.append("")
L.append("---\n\n## 四、规则（机检会拦）\n")
for r in d.get("rules") or []:
    L.append("- " + r)
units_b = sum(len(lay["modules"]) for s in subs for lay in s["layers"])
L.append("\n---\n\n## 五、并行度总账\n")
L.append("| 线 | 可并行单元 |")
L.append("|---|---|")
L.append("| A 硅基宇宙 | 19 |")
L.append("| B 子公司条线 | %d（%s） |" % (units_b, " / ".join("%s %d" % (s["name_cn"], sum(len(l["modules"]) for l in s["layers"])) for s in subs)))
L.append("| **合计** | **%d** |" % (19 + units_b))
L.append("\n真实瓶颈不是单元数，是：**engine 单实例（L4=1）**、**世界推进串行（L1=1）**、**GPU 单卡**。")
L.append("\n---\n\n## 六、仪器\n")
L.append(code("bash"))
L.append("python subsidiaries/cph4/tools/fleet/arch_check.py            # 一屏：线 → 子公司 → 层/单元")
L.append("python subsidiaries/cph4/tools/fleet/arch_check.py --check    # rc 0 / 2")
L.append("python subsidiaries/cph4/tools/fleet/arch_check.py --check --strict-paths  # 路径不在盘上也判错（配齐了的机器/发布前用）")
L.append("python subsidiaries/cph4/tools/fleet/arch_check.py --selftest # 负控：空写集必红 / 路径缺默认记警 / --strict-paths 必红")
L.append("python silicon-earth/tools/module_map.py --check  # 线 A 模块分层")
L.append(code(""))
open(OUT, "w", encoding="utf-8", newline="").write("\n".join(L) + "\n")
print("wrote", OUT, os.path.getsize(OUT), "bytes")
