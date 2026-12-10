# W6 本地通道链打通（2026-12-06）

## 结果

已打通 `--mode local` 的确定性通道链，绕开 ComfyUI 队列挂住的问题。

- 工具：`K:\Fluxgroup\FluxGroup\world\ugc\tools\silicon_channels.py`（v2.0.0，agent 在失败前已落盘）
- 输入：`subsidiaries\media\silicon-art\r1\bld-repair-01-p55-x96-s42-q192.png`（1152² RGBA，190 色，sha256 `d32a8a33…`）
- 命令：`python tools\silicon_channels.py --image <图> --out-dir subsidiaries\media\silicon-art\r1 --mode local`
- 输出（同目录）：
  - `*.mask.png` 28,055 B（L）
  - `*.depth.png` 303,791 B（L）
  - `*.normal.png` 920,433 B（RGB）
  - `*.material.png` 27,131 B（L）
  - `*.channels.qc.json` 3,334 B（schema `flux.silicon-channels/1`）
- rc=0，输出 `[done] mode=local channels=depth,mask,material,normal`

## 方法边界（必须写清）

- `depth` = luma-height 代理 + style.camera.eulerDeg.x 的正交投影近似；
- `normal` = luma-height 的 Sobel 梯度伪法线（screen-space-like），**不是世界 gbuffer 真值**；
- `material` = 按 style.paletteRoles 最近色映射；
- `mask` = 源 alpha。
- QC verdict=`CANDIDATE`。这些通道可以做风格/皮肤候选，**不得当作 G3/G4 的几何真值**。

## ComfyUI 模式现状

- 旧工作流 `3851363f…`（DepthAnythingV2 + DSINE）在队列中长时间 running，未产出图片；不能作为稳定通道源。
- v2 工具已加 `--mode comfy` 的队列忙检查（默认拒绝排队）与 2700s 超时；若以后预处理器权重/推理恢复，可切回该模式取单目估计。
- 本轮使用 `--mode local`，零 GPU 队列占用、零额度。

## 100 件/夜批产估算（不编数字）

- 本地模式单件为纯 CPU/PIL 运算，当前未做 100 件压测；上限 **NOT ASSESSED**。
- 理论链路：`silicon_art_batch.py`（30.2s/件 生图）+ `silicon_art_post.py`（18.5s/件 抠图限色）+ 本脚本 local 通道；实际吞吐需跑一轮 20 件压测再定，不接受"应该能"的说法。

## 未完成

- 无 depth/normal 的几何真值；真正的 8 通道生产仍应走 `voxel-render2.mjs` 体素原生。
- 未接入 `judge` 判据（本轮只完成工具与一次实跑）；接线由 W7/主代理决定。

生成：2026-12-06 · W6 agent 因 runner settlement 超时失败，报告由主代理依据实测产物补写。
