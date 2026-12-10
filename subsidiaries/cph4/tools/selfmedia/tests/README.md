# MV 引擎回归测试（资产先行·逐镜过闸）

全部在临时目录里跑，不写真实队列/状态/ComfyUI。一条命令跑全套（任一失败退出码 1）：

    python subsidiaries/cph4/tools/selfsubsidiaries/media/tests/run_all.py

| 文件 | 覆盖面 |
|---|---|
| `test_loop5.py` | 旧补丁回归：KF 闸败三次终态拦截且不改提示词、停滞、成镜体检失配换盐重烧、LoRA 跟随角色、看门狗自动解锁 |
| `test_loop6.py` | 空转只记一条 PRODUCER-VIOLATION |
| `test_loop7.py` | SOP-v3 状态机全程：480 试烧签字才进 768、成镜体检+尾帧对位、终审裁决卡、按片取尺 |
| `test_loop8.py` | 底图规则（auto 永不落角色板）、尾帧重绘强度、负向词、字形回压 |
| `test_glyph_layer.py` | 真字层出字/压印/金字自测 |

依赖本机环境：`D:\ComfyUI\ComfyUI\output\mvloop_00103_.png`、`subsidiaries/media/mv-album-001-jay/kf-loop/stone-Q11_B.png`（test_loop5 的两张真帧）、`subsidiaries/cph4/fleet/mv-album-001-original/kf-gate-thresholds.json`、`kf-workflows/wf_dreamshaper_xl_lightning_8steps.json`。
