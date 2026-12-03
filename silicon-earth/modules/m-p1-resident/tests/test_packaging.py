# -*- coding: utf-8 -*-
"""包装闸（AD-019）：公开文本出现实制度指涉词即失败。

薄封装：真逻辑在 tools/packaging_check.py（平台层机检），本文件只做两件事：
 1) 让 run_all 能把它当一层跑；
 2) 自证这个闸不是恒绿的——注入一个必然命中的样本，确认它真的会红。

跑法：python modules/m-p1-resident/tests/test_packaging.py
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(MODULE))
TOOL = os.path.join(ROOT, "tools", "packaging_check.py")

sys.path.insert(0, HERE)
from harness import Suite, cleanup, fresh_dir  # noqa: E402


def main():
    s = Suite("包装闸")
    if not os.path.exists(TOOL):
        s.check("包装机检脚本存在", False, TOOL)
        return s.done()

    r = subprocess.run([sys.executable, TOOL], capture_output=True)
    out = r.stdout.decode("utf-8", errors="replace")
    s.check("公开面无硬禁指涉词（rc=0）", r.returncode == 0,
            "；".join(l.strip() for l in out.splitlines()
                      if "「" in l)[:150])

    # 负控：把闸拿到一个含硬禁词的临时目录上跑，必须判失败
    # （证明 rc=0 不是恒真；用 subprocess 改 cwd + 临时 CONTRACTS 不可行，
    #  改为直接调用其 HARD 词表构造文本自测）
    tmp = fresh_dir("packaging-neg-")
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("packaging_check", TOOL)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        sample = "该机构负责对敌区实施制裁与禁运。"
        hit = [w for w, pat in mod.HARD if pat.search(sample)]
        s.check("负控：含硬禁词的样本必须被词表命中", bool(hit), "命中 " + "、".join(hit[:3]))
        soft_only = "硅基生命的芯片与刻线产线。"
        soft_hit = [w for w, pat in mod.HARD if pat.search(soft_only)]
        s.check("负控反向：硅基自有工业词不得判硬禁（避免误伤设定）",
                not soft_hit, "误伤 " + "、".join(soft_hit) if soft_hit else "未误伤")
        s.check("豁免层含设计分析目录（DESIGN 允许直白）",
                "DESIGN" in open(TOOL, encoding="utf-8").read())
    finally:
        cleanup(tmp)
    return s.done()


if __name__ == "__main__":
    sys.exit(main())
