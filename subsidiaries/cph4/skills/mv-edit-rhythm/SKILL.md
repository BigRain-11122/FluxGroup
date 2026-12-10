---
name: mv-edit-rhythm
description: MV 剪辑节奏席技能（KTV 时代语法：剪在词上、持在乐句里）。Use when cutting or auditing a music video edit — cut placement, shot-length by BPM bars, density curve, dissolve budget, same-source reuse, cut-on-action. 含切点重吸附工具与四曲实测。正身=research/SEAT-editor-20261020.md + subsidiaries/cph4/tools/mv_cut_resnap.py
---

# MV 剪辑节奏席（mv-edit-rhythm）

## 一句话
这个年代不是"剪得碎"，是**剪在词上、持在乐句里**；密度峰值在**预副歌**，不在副歌。

## 硬判据
- **切点吸附**：先吸词窗行首、再吸拍点，冲突保音乐；落刀必须**在拍上**（词头选位、拍点落刀）。工具：`python subsidiaries/cph4/tools/mv_cut_resnap.py`。
- **镜长按段配、BPM 唯一参数**：`bar=4×60/BPM`；前奏 2.9-6.7s／主歌 2-3s 上限／pre 3→2→1.5s 递缩／**副歌 2-4 小节**／尾奏 3.3-10s。
- **硬切正身**：≥90%；叠化 ≤10% 且 100% 落段界/时空跳 ±1.0s；同空间跳感用改景别机位解决。
- **动作中段切入**：跨切口后镜首 6 帧与前镜末 6 帧光流夹角 <45°、位移量比 0.5-2.0x；刀不落速度峰 ±0.3s。
- **同源记账**：同 source ≤2 次/曲、相邻复现 ≥8s、同窗重复行=0。
- **段界呼吸**：段界前 0.5-1.0s 余弦爬升；副歌进点前 0.5s 静场 hold（不塞新镜）。
- **慢放**：入口落 downbeat、ramp 0.25-0.5s、必插值；0.5x 只给词锚关键句。

## 四曲实测（2026-10-20）
旧吸附率：初见的她 76%／朴素的爱 44%／风之回旋 33%／星夜晴朗 29%。
重吸附后：切点 100% 落拍，词头偏移均值 0.068-0.232s（详见 RESNAP-REPORT-20261020.md）。源数据坏行（风之回旋 31 行重复、朴素的爱 22 行/星夜晴朗 9 行零长度）已记账，需词面校准恢复。

## 流程
1. 跑重吸附产出 `-resnap.json`。
2. 按段查镜长分布（P50/P90 落区间）。
3. 排切点表，检查同源重复。
4. 装配后抽切口看动作接续。

## 禁用
碎剪轰炸｜白光/闪白转场｜空镜拼贴（>20%、连续两空镜、用空镜扛副歌）｜同时长切（按网格行数平均分）｜同主体同景别硬接｜运动中段+0.05s 假硬切｜无插值慢放｜花式转场｜照塌陷网格剪。

## 验收（可机检）
切点间隔分布（median 落区间、P90 不越上限）｜硬切 ≥90%｜吸附 100% 落拍｜动作重合帧｜同镜重复率 0｜速度方差 >0、PTS 非均匀=0、连切 <0.3s =0、峰值 ≤2.5 次/秒。

## 来源分级
A=CEO 六段模板与 CRAFT-SPEC、本片逐镜判读、四曲 shotgrid 实测；B=Nick Redfern 2022（ASL 不足以描述节奏）；C=beat2cut 等厂商文（数值不采信）。GitHub=librosa 8.7k★ISC、PySceneDetect 5.3k★BSD-3 可用；madmom 模型 CC BY-NC-SA 禁商用。

## 可跑自查（自动生成·2026-11-03）
判据：下面这条命令必须能在本机真跑起来（rc∈{0,1,2} 且有输出）；跑不起来说明技能指向的工具已失效，先修工具再谈技能。

```
python3 subsidiaries/cph4/tools/mv_cut_resnap.py --help
```
实测：rc=0，输出 15 行，首行 `伊斯坦堡	 lines=45	cuts=72	on_beat=72	mean_onset_offset=0.072s	max=0.191s	dedup=2	degen_repair`。
