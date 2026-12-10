# 硅基宇宙卡通 PBR 风格化渲染 · 推进路线图 v2（2026-12-10 修订）

> 本文是**推进面**：把「卡通 PBR 风格化渲染」拆到可执行的波次，每波带验收判据。
> **项目定性（CEO 2026-12-10 令）**：3D 俯视角（正交相机）· 卡通风格化 PBR · URP · **团结引擎**。**不做 2D。**
> 上游正典：`RENDER-TAXONOMY-v1.md`（八域划分）· `ARCHITECTURE.md`（体系全貌）· `../../Tools/closure-reports/TOON-RENDER-20261209.md`（上一轮交付回执）。
> 铁律不变：一支 shader 只服务一个渲染域；域内 pass 集合固定；物类差异走材质参数；变体 ≤ 预算。

## 0 一句话现状（2026-12-10 实测）

10 支域 shader + 后处理在盘、8 个 3D 域全部有实现、后处理单 pass 全屏已像素级证明生效（MAD 5.0/4.3/5.4）。
**最后一条 P0 pass 契约违例（Terrain 缺 Shadow+Depth）本轮已补**。剩余是变体治理、双水体合并、真机性能三类工程收口，以及视觉精度（Ramp 贴图/顶点色）的最后一公里。

## 1 八域状态表（当前 → 缺口 → 本波动作）

| 域 | shader | pass 契约 | 状态 | 本波 |
|---|---|---|---|---|
| D1 不透明 T3 | Ground/Building/Character | Forward+Shadow+Depth(+Outline) | ✅ 全 pass | 保持 |
| D1 不透明 T1 | Simple | Forward+Shadow+Depth+Outline | ✅ 全 pass | 保持 |
| D2 植被 | Foliage | Forward+Shadow+Depth | ✅ 已补（12-09） | 保持 |
| D3 地形 | Terrain | Forward+Shadow+Depth | ✅ **本轮补齐**（12-10） | 保持 |
| D4 水体 | Water / WaterSurface | Forward+DepthOnly | ⚠️ 双支重复 | Wave 2 合并 |
| D5 天空 | Sky | Forward | ⚠️ 无星/云变体 | Wave 3 |
| D6 粒子 | Particle | Forward（3 混合态） | ⚠️ 无软粒子/溶解 | Wave 3 |
| D8 后处理 | Post | 1 pass | ✅ 像素级 PASS | 保持 |
| D9 贴花 | 复用 URP Decal | — | ⚠️ 未接 | Wave 3 |

## 2 本轮已执行（DONE · 带证据）

### 2.1 Terrain 补 ShadowCaster + DepthOnly（P0 闭合）
- 文件：`Assets/SiliconToon/Shaders/SiliconToon_Terrain.shader`
- 做法：新增两个最小 pass；`UnityPerMaterial` CBUFFER 与 ForwardLit **逐字一致**（SRP Batcher 硬要求）；地表 Opaque 无顶点位移，阴影 pass 用 `ApplyShadowBias` + 近裁剪钳制。
- 静态门禁：`engine/Tools/verify_toon_static.py` → **fails=0 VERDICT=PASS**
  - `cbuffer.identical:SiliconToon_Terrain.shader passes=3`
  - `pass.shadow:SiliconToon_Terrain.shader shadow=True depth=True`
  - `terrain.passes = ForwardLit,ShadowCaster,DepthOnly` · `braces 53/53` · `cbuffer_count=3`

### 2.2 门禁硬化（堵「闸不覆盖缺口」）+ 2D 域清退
- `Assets/Editor/SiToonPostContract.cs`：C2 `shadowableShaders` 由 5 支 → **6 支**（纳入 Terrain），缺 pass 即 FAIL；`expectShaders` 移除 `SiliconToon/Sprite`。
- `Assets/Editor/SiToonVerifyAll.cs`：编译诊断 targets 纳入 Foliage/Terrain（**移除 Sprite**）。
- **2D 清退（2026-12-10 令）**：删除 `SiliconToon_Sprite.shader`（无任何 .mat 引用，死代码）；`RENDER-TAXONOMY-v1.md` 去 D7 2D 域。
- 意义：Terrain 缺 pass 缺口 + 2D 域漂移均无法再静默回归。

### 2.3 NPR 基础库 v2（对标米哈游 · 2026-12-10 落地）
- **`SiliconToonCore.hlsl` 追加米哈游级函数**（全加法、零回归）：
  - `SiliconToonRampLUT` — 1D Ramp 渐变查表（Genshin 核心：手绘渐变控制明暗过渡），`_SiRampOn=0` 回退程序化三段色。
  - `SiliconToonMatcap` — 环境球贴图（金属/玻璃反射）。
  - `SiliconToonRimG` — 全局 Fresnel 边缘光（俯视角把物体从街景分离）。
  - `SiliconToonDither` — 抖动溶解（LOD 淡出）。
  - `SiliconToonAnisoSpec` — 各向异性高光（头发/拉丝金属）。
- **接线**：Ground / Building / Simple 的 Frag 各加一行 `lit += SiliconToonRimG(...)`（中性默认 `_SiRimStrengthG=0` 零回归）；Character 已有材质级 Rim，保留。
- **全局驱动**：`Runtime/SiToonExtensionDriver.cs` 经 `Shader.SetGlobal*` 写 `_SiRim*G / _SiRampOn / _SiMatcap*`（同 `_SW_*` 天气通道口径），零 CBUFFER 改动。
- **静态闸 v2**：`engine/Tools/verify_toon_static.py` 扩容——Core 五函数 + 2 纹理声明 + 六支 CBUFFER 一致 + 三支 Rim 接线 + 驱动结构，**fails=0 VERDICT=PASS**。

## 3 待验证（诚实列出 · 不得当绿）

| 项 | 原因 | 复验动作 |
|---|---|---|
| Terrain 真编译 `hasError=false` | 编辑器被并行会话占用（大量 ShaderCompiler 在跑），禁开第二实例 | 编辑器空闲后 `SiToonVerifyAll.Run` |
| 契约闸真跑 | 同上 | `SiToonPostContract.Run` |
| 地表投影落到街区（视觉） | 需真实场景 + 定妆图 | 首街 `SiliconEarth_Main` 定妆 |
| 1440p60 真机性能 | headless 无 GPU 计时 | 真机采样 |

## 4 推进波次（按性价比，每波自带判据）

### Wave 1 · 闭合验证（等编辑器空闲，~30min）
1. 跑 `SiToonVerifyAll.Run`（9 支）→ `SHADER_ERRORS=0`。
2. 跑 `SiToonPostContract.Run` → `pass.shadow:Terrain` 在内全 PASS，写 `toon-contract.json`。
3. 首街定妆图 `SiToonPostProof` 四相位，MAD 与亮度带内。
- **判据**：两份 json 退出码 0 + 定妆图肉眼过。

### Wave 2 · 双水体合并（P1，~1 天）
1. `SiliconWaterSurface` 并入 `SiliconToon/Water`，用 `_UNDERWATER` keyword 区分水面/水下。
2. 材质迁移器批量换 shader（DRY-RUN → apply，写 JSON 快照可回滚）。
- **判据**：变体与维护减半；水面/水下四时刻像素对照无回归。

### Wave 3 · 变体治理与 D5/D6/D9 收官（P1，~2 天）
1. 剥离器扩 3 条（`_ADDITIONAL_LIGHT_SHADOWS` 仅 T1/T2、`_RECEIVE_SHADOWS_OFF`、`_LIGHT_LAYERS`）——**须先 build 实测变体数再定**（盲剥会让夜间路灯停投影，风险）。
2. 天空星/云变体、粒子软粒子/溶解、URP Decal 雨湿/脚印。
- **判据**：出包变体实测 ≤ 预算；各域视觉对照。

### Wave 4 · 视觉精度最后一公里（High+ 档，~2 天）
1. ~~1D Ramp 贴图~~ **已落 Core**（`SiliconToonRampLUT` + 全局 `_SiRampTex`/`_SiRampOn`）：材质/全局可覆盖三色色阶；余下是美术出 ramp 图并接线驱动。
2. **顶点色**：POLYGON/Synty 资产 AO/色偏驱动（D1 已部分消费 vcol，补齐 Simple/Prop）。
3. **四档画质 Volume 变体**：Low/Medium/High/Ultra 由 `SiQualityBinder` 切 Volume，不动 shader 变体。
- **判据**：同机位 High+ 对照 MAD 提升可量化；顶点色资产不偏色。

### Wave 5 · 真机性能与发布收口（发布前）
1. 1440p60 真机采样，按 `PERF-BASELINE-1440P60.md` §七 降级顺序（后处理 → 植被 → 阴影 → renderScale）。
2. 全量 build 出变体实测；旧 shader 标 `[Obsolete]` → 阶段 C 删除。
3. 版权闸 `check_ip_originality.py` PASS + MIT NOTICE 落盘。

## 5 三条不可倒置的纪律（复用 §0 铁律）

1. **pass 集合域内固定**：Terrain 补进不透明域后，六支不透明 shader 全 forward+shadow+depth，任何新增物类走材质参数不再加 pass。
2. **变体预算是硬门**：每支 ≤ 768；软阴影 5 档 → 只留 1 档（剥离器已做）。
3. **颜色空间 Linear 已满足**（`m_ActiveColorSpace=1`，纠 ARCHITECTURE 笔误）；Tonemapping 用 Neutral 不用 ACES。
