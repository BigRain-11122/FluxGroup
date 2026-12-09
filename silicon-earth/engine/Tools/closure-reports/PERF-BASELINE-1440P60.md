# 性能基线：中等配置 × 2560×1440 × 60fps（2026-12-09 CEO 定档）

> 用户原话："中等配置2K 60帧是基础"。
> 含义：**Medium 画质档 + 2560×1440 原生 + 稳定 60fps 是必须下限**，不是"争取"。

## 一、基线定义

| 项 | 值 |
|---|---|
| 画质档 | Medium（PC_Medium） |
| 分辨率 | 2560×1440 原生（renderScale 1.0） |
| 帧率 | 60fps 稳定（avgFps ≥ 60 且 1% low ≥ 45） |
| 参考 GPU | RTX 3060 / 4060 / GTX 1660S 级 |
| 帧预算 | 16.6 ms（CPU ≈ 8ms，GPU ≈ 8–14ms） |

## 二、反推预算（待真机校准）

| 资源 | 预算 |
|---|---|
| Draw call | ≤ 2500（SRP Batcher 生效） |
| 可见三角面 | ≤ 3M |
| 纹理显存 | ≤ 2.5 GB |
| 主光阴影 | 2048 / cascade 3 / 距离 80m（已在 PC_Medium） |
| MSAA | Medium 2x（Low 关；1440p 下 4x 开销过大） |
| 后处理 | Bloom + ColorAdjustments（+Tonemapping） |
| 实时反射 | 仅 Medium+ 可选，分辨率 ≤ 512 |

## 三、植被预算

| 层 | 预算 | 做法 |
|---|---|---|
| L0 乔木 | ≤ 800 实例（视锥内） | GPU Instancing + chunk 剔除；仅乔木投阴影 |
| L1 灌木 | ≤ 1500 实例 | Instancing + 60m 距离剔除 |
| L2 地被（草） | 仅近 40m 渲染 | chunk 化，远处不渲染 |
| LOD | 树 >100m 用简化版或剔除 | 3D 线按需（体素"禁 LOD"判例不适用） |

## 四、地编预算

| 项 | 预算 |
|---|---|
| 单 chunk（32m×32m） | ≤ 120 drawcall，≤ 120k 三角面 |
| 城区密度 | 建筑 ≤ 12 栋/chunk，道具 ≤ 40/chunk |
| 道路 | 单 chunk 道路件 ≤ 20 |
| 水面 | 单块 ≤ 2 层（主水面+反射），反射 512 或关 |

## 五、验收方式

1. 真机采样（唯一可信）：SiPerfSampler 在 GUI Play 跑 1440p/Medium 20 秒，输出 avgFps/1% low/vram
2. 静态预算闸：资产规模超标即告警
3. 判据：avgFps ≥ 60 且 1% low ≥ 45；未实测不宣称达标

## 六、对现有配置的影响

- PC_Medium 当前 msaa=2 / scale=1.0 / shadow=80 / cascade=3 → 符合基线，保留
- PC_Low：msaa=1 / scale=0.8 → 给更弱机型
- PC_High/Ultra：2K/4K 向上扩展，不作为基础验收
- ⚠ 待验证：Medium 在 1440p 开 2x MSAA 能否真稳 60 —— 必须真机采样

## 七、冲突裁决顺序

1. 先降后处理（关非必要 pass）
2. 再降植被密度/距离
3. 再降阴影距离/级联
4. 最后才降 renderScale（1.0 → 0.9 → 0.85）
5. 不允许为视觉牺牲 60fps 下限