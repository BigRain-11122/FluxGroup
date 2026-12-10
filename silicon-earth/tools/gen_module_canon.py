
# -*- coding: utf-8 -*-
"""gen_module_canon.py —— 由 module.json 生成模块正典（2026-12-09）

一个模块一本 CANON.md，AI 只读它就能接手：我是谁 / 能改哪些目录 / 读谁 / 怎么验 / 禁什么 / 下一步。
CANON.md 是派生件，禁手改；改内容先改 module.json 再跑本脚本。
用法：python silicon-earth/tools/gen_module_canon.py [--check]
"""
import argparse, json, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SE = os.path.dirname(HERE)
MOD = os.path.join(SE, "modules")
B = chr(96)


def c(s):
    return B + str(s) + B


def render(j):
    L = []
    A = L.append
    A("# %s · %s" % (j.get("id", "?"), j.get("name", "")))
    A("")
    A("> 本文件由 " + c("silicon-earth/tools/gen_module_canon.py") + " 从同目录 " + c("module.json") + " 生成，**禁手改**。")
    A("> 改内容：先改 " + c("module.json") + "，再跑 " + c("python silicon-earth/tools/gen_module_canon.py") + "。")
    A("")
    A("## 一、我是谁")
    A("")
    A("%s" % j.get("duty", "（module.json 未写 duty）"))
    A("")
    A("层 **%s · %s**　域 %s　状态 **%s**　owner **%s**" % (
        j.get("layer", "?"), j.get("layer_name", ""), j.get("domain", "-"),
        j.get("status", "?"), j.get("owner", "?")))
    A("")
    A("## 二、我能改哪些目录（写集，硬边界）")
    A("")
    w = j.get("writes") or []
    for x in w:
        A("- " + c(x))
    if not w:
        A("（空 —— 非 L0 模块写集不许为空，请补 module.json）")
    A("")
    A("未列出的目录一律不许改；要改先领租约，或开 worktree 后交集成席合。")
    A("")
    A("## 三、我读谁的")
    A("")
    for x in (j.get("reads") or ["（无声明）"]):
        A("- " + c(x))
    A("")
    A("## 四、产出与验收")
    A("")
    A("- 产出：" + str(j.get("outputs", "（未声明）")))
    A("- 跑法：" + (c(j["run"]) if j.get("run") else "（未声明）"))
    A("- 验收：" + (c(j["verify"]) if j.get("verify") else "**未声明 —— 这是缺口，必须补**"))
    A("")
    A("## 五、依赖的契约（改契约先改 L0）")
    A("")
    for x in (j.get("contracts") or ["（无）"]):
        A("- " + c(x))
    A("")
    A("## 六、禁做")
    A("")
    A(str(j.get("forbidden", "（未声明）")))
    A("")
    A("## 七、下一步")
    A("")
    A(str(j.get("next", "（未声明）")))
    A("")
    A("## 八、提交规矩")
    A("")
    A("1. 按路径提交：只 add 本模块 writes 里的路径；禁裸 git add -A。")
    A("2. 一分支一推送者；不同时开两个 engine 实例。")
    A("3. 推前跑闸：module_map / slices / plan_check / world_health / arch_check / doc_map / naming / canon_check。")
    A("4. 推后验 rev-list 左右计数必须 0 0。")
    A("")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if not os.path.isdir(MOD):
        print("缺 modules 目录: " + MOD, file=sys.stderr)
        return 2
    stale, rows = [], []
    for d in sorted(os.listdir(MOD)):
        p = os.path.join(MOD, d, "module.json")
        if not os.path.isfile(p):
            continue
        j = json.load(open(p, encoding="utf-8"))
        txt = render(j)
        out = os.path.join(MOD, d, "CANON.md")
        old = open(out, encoding="utf-8").read() if os.path.isfile(out) else None
        if old != txt:
            stale.append(d)
            if not a.check:
                open(out, "w", encoding="utf-8", newline="").write(txt)
        rows.append((j.get("layer", "?"), d, j.get("name", ""), j.get("owner", ""),
                     j.get("status", ""), len(j.get("writes") or [])))
    if a.check:
        if stale:
            print("CANON 落后于 module.json：" + ", ".join(stale))
            print("跑 python silicon-earth/tools/gen_module_canon.py 重新生成")
            return 2
        print("模块正典检查：通过（%d 个模块均为最新）" % len(rows))
        return 0
    idx = ["# 模块正典索引（19 个可并行单元）", "",
           "> 由 " + c("silicon-earth/tools/gen_module_canon.py") + " 生成，禁手改。",
           "> AI 接手一个模块只读三样：本表一行 → " + c("modules/<id>/CANON.md") + " → " + c("modules/<id>/module.json"), "",
           "| 层 | 模块 | 名称 | owner | 状态 | 写集 | 正典 |", "|---|---|---|---|---|---|---|"]
    for lay, d, name, own, st, nw in sorted(rows):
        idx.append("| %s | %s | %s | %s | %s | %d | %s |" % (
            lay, c(d), name, own, st, nw, c("modules/%s/CANON.md" % d)))
    idx += ["", "## 并行怎么用", "",
            "1. 在飞 ≤4（" + c("plan_check.py") + " 机检）；同机同时只做 1 个模块。",
            "2. 写集互斥是硬约束：只动本模块 writes 里的路径。",
            "3. 有切片的模块先看 " + c("slices.py --check") + "（当前 m-p1-resident / m-w2-clock 有切片）。",
            "4. 引擎单实例：只有持有 engine 的机器能开编辑器，其他机器改代码走 worktree。", ""]
    open(os.path.join(MOD, "README.md"), "w", encoding="utf-8", newline="").write("\n".join(idx))
    print("已生成 %d 个模块正典 + modules/README.md（本次更新 %d 个）" % (len(rows), len(stale)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
