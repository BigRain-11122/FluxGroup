# R-20261207 · 团结引擎体素 3A 大世界 + UGC 共创总方案

> **【2026-12-07 修订·范围收窄，优先级高于正文】** CEO 后续澄清：「我不会去做无限大的世界，大概率还是分地区加载，俯视角，摄像机剔除什么的」＋「我很讨厌大世界没有内容填充度和玩法填充的时候 无所事事的感觉」。
> 解读：**不做面积竞赛，做密度竞赛**。主线 = 有限地区 + 满载内容 + 俯视剔除；无限生长从 P0 降为未来可选（不删）。真因不是技术，是体验——空旷世界=无所事事。见第八节。
>
> **【2026-12-07 再澄清·边界】** CEO：「我现在只是替换底层美术架构和管线，之前好的 UGC 工具思维和硅基世界的想法并没有变」＋「别啊 好好打磨美术管线和表现，把他们好的全部给我弄过来，尤其是体素的表现，我希望完全复原和实现最好的」。
> **边界 = 换底层美术架构与管线；UGC 工具思维和硅基世界想法一个字不动。规模收敛 ≠ 表现缩水——不做无限面积省下的产能全部投入表现打磨，目标是完全复原最好的体素表现，不是「够用就好」。** 见第九节（不动清单）与第十节（表现最大化清单）。
>
> CEO 令（2026-12-07）：「体素 3A 大世界、能程序化、能无限生长、能 UGC 玩家共创」「不要纠结之前怎么样，有必要重构底层，要有随时推翻的勇气」「要 MagicaVoxel 材质感和密度、光追、风格化、GI，用好团结引擎底层技术」。
> **只覆盖 D12/D21 里的「固定俯视 2D 贴片 + 预烘焙 + 不采纳 3A 表现」这条表现层裁决**；俯视角本身、公理、玩法、UGC、治理均不动。证据来自 11 路独立调研（2026-12-07，GitHub API / 官方文档 / 论文 / 本地实测），冲突已逐条裁决。

## 〇 一句话结论

**目标 = 完全复原最好的体素表现，不打折扣。** 分档实现而非降级实现：旗舰档（Steam 高配）HDRP + DX12 + RTX + TuanjieGI HWRT 上**真硬件光追**（官方标 Preview，是风险不是降级）；主档 URP 上**烘焙 GI + 顶点 AO + SSAO + SDF 软阴影 + 风格化 LUT** 逼近 MagicaVoxel 观感。规模上不做无限面积，做有限地区满载——把产能全留给表现密度和玩法密度。唯一不碰的红线是「把体素做成低多边形贴图游戏」——那是我们要超越的，不是要模仿的。

## 一 现状根因与现成底座（实测）

- 当前工程 `silicon-earth/world/ugc/tuanjie/FluxStreet`：团结 2022.3.62t15（=Unity 2022.3.62f1）+ URP 14.2.0-t1。
- **伪 3D 是密度上不去的根因**：`render-voxel.mjs` 把 3D 体素模型正交 56° 投影烘焙成 384px PNG，运行时 Light2D + SpriteRelight 伪光照，深度在投影步丢失。
- **但底层已有一半**：①`voxel-models.mjs` 有真 3D 体素 `Map<"x,y,z",[r,g,b]>`（8 件 2056 体素）；②`VOXEL-ART-PIPELINE-v1.md` 有 44 色板 + 六类尺度 + 贪心合并 + 顶点 AO 工艺，P0 沙盒实测 238 draw / 75.4k 三角 / 129.8k 体素全绿；③`m-w2-clock → events.jsonl → m-w3-settle → state.json` 单写者权威链已做到逐字节确定性重放；④D18 `ugc-package.schema.json` v1.1 + 7/7 EditMode 测试已落地。
- **不是从零开始**：要改的是「投影成图」这一环，不是重建世界。

## 二 目标架构（五层，自上而下）

| 层 | 选型 | 确证依据 |
|---|---|---|
| 表现层 | URP（保留团结特性）+ 真 3D 体素网格；离线烘焙 GI（Progressive GPU/CPU）+ 顶点 AO + SSAO + 反射探针 + 自写 SDF 软阴影/体积雾 + ColorLookup 风格化 LUT | 团结特性表：URP 烘焙 GI 三管线均 Yes；SSAO/屏幕空间阴影为 Renderer Feature；ColorLookup API 确证 |
| 光追档（可选） | Steam 高配：`1.11.2 + HDRP + DX12 + RTX + TuanjieGI HWRT`（官方标 Preview）；中低配回退烘焙 | 团结 1.10 起 HWRT，仅 Windows/DX12/DXR；Web/小游戏无解 |
| 世界内核 | `16³` 逻辑块（对齐 Luanti）+ `32³` 渲染 chunk；Job System + Burst + NativeArray；**不做 LOD**（CEO 令：俯视角固定距离，LOD 无意义且引入 popping）；floating origin（阈值 1024m） | Luanti MAP_BLOCKSIZE=16 确证；Unity Job/Burst 官方文档确证 |
| 程序化 | 绝对整数坐标 + seed 哈希 + OpenSimplex2(CC0) fBm + iq domain warping；洞穴=双 3D noise 求交 + 有界随机游走；确定性生成 + 稀疏覆盖 | OpenSimplex2 710★ CC0；Luanti cavegen.cpp 确证范式 |
| 数据层 | 编辑期 `.vox` v150 + manifest；传输 GLB+EXT_mesh_gpu_instancing / 自定义 `.vxl`（RLE+zstd+sha256）；运行时 32³ dense 缓冲 + 稀疏覆盖 + greedy mesh 缓存；持久化 seed+delta+Merkle | glTF instancing 已批准；.vox 规范 MIT；zstd patch-from + RFC6962 确证 |

## 三 关键裁决（冲突已解决，不打架）

1. **URP 有没有光追/GI？** 第三路说「无」（用标准 Unity 文档），第四路说「有」（团结 unity.cn 官方直证）。**以第四路为准**：团结自研 TuanjieGI / APS / URT / TJSR / VRS / 虚拟几何体，是定制分支不是标准 URP。但真 DXR 光追仍需 HDRP+DX12+RTX，且是 Preview。
2. **Meshing 用 GPU 还是 Burst CPU？** 分阶段：M1/M2 用 Burst greedy meshing（vercidium/meshing 682★ MIT 可移植，稳）；M3 再评估 GPU compute meshing + `DrawProceduralIndirect`（artnas 范例 4090 上 650FPS，但**禁 GPU readback**）。不一次性上 GPU。
3. **TuanjieGI 与程序化体素冲突**：TuanjieGI 只认导入时 Assets/FBX 的光照元数据，运行时生成 Mesh 拿不到 GI。**结论**：大世界地形走烘焙 GI + 顶点 AO；“英雄建筑/角色”用 MagicaVoxel 导出 FBX 入库走 APS/TuanjieGI。
4. **圆润 vs 体素锯齿**：Zootopia 读法要圆润，本仓正典要保留体素锯齿。**裁决留 CEO/美术席**：建议角色/生物 1 体素倒角做圆润剪影（SDF smooth-min 编辑期生成），建筑/地表保留硬棱面。不自行改正典。
5. **UGC 走不走 CRDT**：MVP 用 chunk 乐观锁 + 服务端串行化；生产级体素 CRDT 库不存在（仅 0★ 概念验证）。规模上来再用 ydotnet(C#) 80★。禁 JS-only Yjs 进 IL2CPP。
6. **网络**：从零天就把变更收敛到不可变事件流 + 单写者派生；网络库只做传输。团结端小房间用 NGO 1.15.1（2022.3）或 Mirror/FishNet；大世界 MMO 无现成 Unity 库，自研分片。

## 四 UGC 共创设计（对齐你已有裁决）

- **契约**：D18 v1.1 只加不破——加 `api_min/max`、`engine_build_min/max`、`payload[]{sha256}`、`features_used/required`（仿 glTF 可降级/拒载二分）、`signature`。
- **采用四段流水线**：隔离沙盒试跑出 evidence → 权威 append 采用事件 → 后果进世界结算 → 回滚用追加事件不删历史。**绝不把采用判定放客户端**。
- **分发**：作品包 = `.vxl`（列式 RLE+调色板+zstd，文件名 sha256）+ 元数据 DB；**不用 Addressables/AssetBundle 做 UGC 交换**（平台相关、不向前兼容、Editor 构建链）。Addressables 只承载官方 DLC。
- **首版数据不带代码**：绕开 IL2CPP AOT（C# DLL 不能动态加载）；逻辑=数据驱动规则 ID。二期玩家脚本用 HybridCLR（8032★ MIT，唯一支持团结）+ Lua/TS 沙箱。
- **创作工具 P0**：不在空白画布起步——「在世界里按一键进入改造态」，从视野取样（材质+1m 网格+锚点）建世界副本；点/线/框/面四按钮 + XZ 双轴镜像 + 屏幕取色；F5 原地试跑看居民用不用；提交采用飞回锚点。规则卡（触发→条件→反馈）不暴露代码。
- **治理**：预商业化轻量顾问模式，内部零摩擦；AIGC 双标识复用 `subsidiaries/cph4/tools/aigc_label.py`；零真人脸/虚构品牌/儿童四无复用吸嘟嘟 `family_compliance_check.py`；付费只填「档案/纪念/创作服务」空位，禁地块/共治权/进度/二级炒作。

## 五 落地路线（三个 4 周里程碑 + 并行 UGC）

- **M1 世界内核**：16³ 确定性生成 + seed 哈希、稀疏 override、floating origin、JS `.vox` exporter + C# importer。验收：同 seed 两次块哈希一致；±1,000,000 坐标无抖动；2056 体素 round-trip 像素 diff 全绿。
- **M2 流式与性能**：Burst greedy meshing + 32³ 合批 + 圈层加载；**不做 LOD**（俯视角固定距离）。验收：16³ 生成+mesh <5ms；500 chunk 稳定 60fps；draw <200；无 >50ms 尖峰。
- **M3 3A 观感**：44 色板 biome、顶点 AO、烘焙 GI、instancing 植被道具、URP 雾/后处理/LUT、SDF 软阴影。验收：内存 <1.5GB；5 分钟飞行无 hitch；与 ephtracy 截图并排评审通过。
- **UGC 并行**：D18 契约已落地 → M2 补 Addressables 官方包 + 采用事件入 world.schema（B27）→ M3 补 `.vxl` 分发 + 规则卡编辑器 + 治理四件套。

## 六 风险与不做清单

- **最大风险**：确定性生成版本漂移（算法改了旧档地形变）——generator version 写进 chunk 头，M1 就固化块哈希测试。
- **性能风险**：Burst NativeArray 生命周期、indirect draw 不自动视锥剔除（要 compute 自己做）、上传尖峰。
- **平台现实**：Web/小游戏无光追无实时 GI（升级 Unity6 也救不了），必须两套光照；微信主包 ≤4MB、URL 不带 `?`、AB 名带 hash。
- **明确不做**：Mesh Shader（团结 2022.3 无官方支持）、运行时神经地形、全量 gpu readback、Teardown 级全破坏、跨端浮点物理 lockstep、AI 直出终版体素/自由取色。
- **升级判断**：在团结线内升 1.11.2 比转标准 Unity 6 现实（转=换引擎，丢 TuanjieGI/TJSR/VRS/车机/小游戏全部专有能力）。

## 七 证据与来源（分级）

- A 级确证：团结官方文档（unity.cn/cn/tuanjiemanual，特性对照表/TuanjieGI/APS/Addressables/小游戏缓存）、Unity 2022.3 官方 API、GitHub 仓库元数据（stars/license 2026-12-07 快照）、论文（arXiv 2412.04459 SVRaster / 2505.02017 Aokana）、ephtracy 官网更新日志、本地源码与实测。
- B 级推断：性能预算数字、观感百分比、工期估算——均标注需实测校准。
- 11 路调研原始输出存于会话后台任务记录；相关截图 `D:\FluxGroup-store\voxel-screenshots\`、`ephtracy-shots\`；官网清单 `magica-voxel-spec-notes.md`。

## 八 范围收窄：密度优先于面积（覆盖正文相关表述）

「大世界无所事事」是体验判据，不是规模判据。修正后的设计锚点：

1. **不做面积竞赛，做密度竞赛**：有限地区 + 每区满载，优于无限空地。空的生长是负资产。
2. **俯视角 + 摄像机剔除保留**：正交俯视是已经验证的读法，不因换 3D 而改视角；剔除是性能手段，不是玩法妥协。
3. **地区 = 内容单元**：一个地区交付前必须有填充度验收——可见细节密度（体素/道具/AO）、可玩密度（机会数/居民主动性/可接续事件）、回访有变化。沿用 D19「每区 ≤5 分钟首动作 + 九区永不断档机检」作为硬闸。
4. **程序化降为「填充工具」**：不再是「生成无限世界」，而是「在有限地区里快速填满细节」——biome 调色、道具散布、居民委托，所有生成结果仍过 D19 机会机检。
5. **无限生长留作未来可选**：如果以后要做，走「分地区按需求扩展」，不是运行时无缝无限流送——与本次管线不冲突，但不占当前产能。

## 九 变与不变（CEO 边界令，策划/UGC 不动）

**变的只有表现层与美术管线：**

| 项 | 从 | 到 |
|---|---|---|
| 体素表示 | 3D 模型 → 正交投影 → PNG 贴片（深度丢失） | 真 3D 体素网格送 GPU |
| 光照 | Light2D + SpriteRelight 伪光照 | 烘焙 GI + 顶点 AO + SSAO/反射探针 + 风格化 LUT |
| 资产格式 | atlas.png 2D 图集 | .vox / GLB / .vxl |
| 相机 | 正交俯视 56° | **不变**（正交俯视，只剔除） |

**不变（一个字不改）：**

- 世界六条公理、九区九归属、居民七面/记忆四型/关系 bonds、死亡=记忆断裂（CHARTER / 认知正本第一节）。
- Python 世界权威单写者：`m-w2-clock → events.jsonl → m-w3-settle → state.json`，确定性重放（第 2/3 节证据）。
- 首街玩法与玩家机会矩阵：两名真人 + 居民合伙维修店、离线后果可追溯、D19「每区 ≤5 分钟首动作」。
- **UGC 工具思维与共创闭环**：D18 `ugc-package.schema.json` v1.1、采用四段流水线（沙盒→权威事件→后果→追加回滚）、永久署名、内容寻址分发、玩家规则卡——全部沿用，只是作品从「贴片包」变成「体素包」。
- 商业裁决：买断首发、档案/纪念/创作服务三空位、共治权永不出售、禁地块/共治权/进度/二级炒作。
- 治理：预商业化轻量顾问模式、AIGC 双标识、零真人脸、儿童四无。

**一句话**：这次是**换引擎里的"显卡"，不是换"游戏"**——底层渲染换了，硅基世界的灵魂和 UGC 玩法原封不动。

## 十 表现最大化清单（把好的全部弄过来）

> CEO 令：「好好打磨美术管线和表现，把他们好的全部给我弄过来，尤其是体素的表现，我希望完全复原和实现最好的」。以下逐条来自 11 路调研，全部纳入——**分档实现，不删项**。

### 10.1 MagicaVoxel 质感五要素（全复刻，不挑着做）

| 要素 | 官网确证机制 | 我方实现 |
|---|---|---|
| 逐格材质 ID | 调色板行绑定 Blend/SSS/Media 材质，非纯色 | per-voxel `materialClass + paletteIndex`，44 色板扩为材质表（matte/metal/glass/emissive/foliage） |
| 类 Disney BRDF | 0.99.6.2 Metal/Plastic/Glass/Cloud 加权混合 | URP Lit + 自定义 HLSL 混合，高 roughness 哑光为主、玻璃/金属点缀 |
| 多次反弹颜色渗透 | 8+ bounce + Sample->GI 随机采样 | 烘焙期 DDA path tracer 算一次反弹 + 颜色渗透 → per-face SH；旗舰档 TuanjieGI 实时补 |
| AO + 软阴影烘焙 | 0.97.2 bake 写进导出网格（per-face/per-vertex） | 顶点 AO 写色 + 烘焙 lightmap，静止资产保留质感 |
| IBL + 高采样降噪 | HDR 环境光 + OIDN + MRT (albedo/normal) | Reflection Probe/HDRI + URP 后处理 + 降噪；旗舰档 HDRP 全套 |

### 10.2 圆角/风格化（Zootopia 读法，全管线）

- **编辑期 SDF 圆角**：EmmetOT/IsoMesh（333★ MIT）compute SDF → surface nets/dual contouring；MagicaCSG 的 Variable Fillet/Groove/Chamfer/Dual Materials/Scattering 工艺 → 角色/生物用 1 体素倒角做真实圆润剪影（不是 shader 假圆角）。
- **建筑/地表**保留硬棱面（体素辨识度），两者按 9 节裁决分工。
- **风格化三件套**：ColorLookup 3D LUT 调色 + Toon Outline（官方两法：后处理 Sobel + hull mesh）+ bloom/exposure/vignette。
- **SDF 软阴影/体积雾**：自写 Full Screen Pass + HLSL raymarching，采样 `_CameraDepthTexture` 重建世界坐标步进（iq soft shadow/fog 公式）。

### 10.3 光追/GI 分档全开（能上的都上）

- **旗舰档 T0（Steam 高配）**：团结 1.11.2 + HDRP + DX12 + RTX + TuanjieGI HWRT（官方 Preview，标注风险）+ ray-traced GI/Reflections/AO/Shadows + TJSR 超分 + DLSS。
- **主档 T1（Steam 主流）**：URP + Progressive GPU 烘焙 GI + APS 自适应探针（≈APV，SDF sector + voxel tree + 串流）+ SSAO + 屏幕空间阴影 + 反射探针 + 顶点 AO。
- **轻量档 T2（Web/小游戏）**：烘焙 GI + 顶点 AO + 传统探针（APS 无 Compute 时自动回退）+ 风格化 LUT；无光追无实时 GI，靠美术补观感。
- **英雄资产特权**：MagicaVoxel 导出的 FBX 入库走 APS/TuanjieGI，吃实时 GI 与反射——大世界地形走烘焙，两者并存不冲突。

### 10.4 渲染管线前沿（全部纳入，分阶段启用）

- **GPU meshing + indirect draw**：artnas/UnityVoxelMeshGPU（59★ Apache，4090 上 650FPS），compute 生成顶点/索引 → `Graphics.RenderMeshIndirect`；**禁 GPU readback**（5FPS）。
- **SVDAG LOD/streaming：不采用**（CEO 令「俯视角你做什么 LOD」）。Aokana 论文与 xandergos/SVO 只作知识备份，不进现役管线。
- **SVRaster 思想**：自适应稀疏体素分配 + Morton 排序（arXiv 2412.04459）——只借鉴视锥剔除/内存组织，不照搬，也不用于 LOD（是 radiance field 方法非游戏几何管线）。
- **团结平台增强**：GPU Resident Drawer + GPU Occlusion Culling + 虚拟几何体 VG + VRS（1.10 URP Image-Based VRS）——团结相对标准 Unity 的独占优势，全部启用。
- **视锥剔除**：俯视正交相机 + chunk 级剔除（indirect draw 不自动剔除，compute 自己做）+ 摄像机剔除。

### 10.5 内容密度（反「无所事事」，全部机检化）

- **可见密度**：每地区体素细节/道具/AO 密度验收；instancing 植被碎石填满空铺装（动物城读法：用道具填满，不是空地）。
- **可玩密度**：沿用 D19「每区 ≤5 分钟首动作 + 九区永不断档机检」+ 首街机会矩阵七种玩家状态；居民主动发起 + 离线后果可追溯（世界内核现成）。
- **回访密度**：每次回访有变化——居民决定/库存/账目/作品采纳后果，引用同一事件流。
- **程序化作填充工具**：OpenSimplex2 + domain warp 做 biome 调色/道具散布/委托生成，生成结果全过 D19 机检。

### 10.6 好东西来源清单（不漏项）

- **开源可借鉴**：vercidium/meshing（682★ MIT）、artnas/UnityVoxelMeshGPU（59★ Apache）、EmmetOT/IsoMesh（333★ MIT）、xandergos/unity-sparse-voxel-octrees（132★ MIT）、AdamYuan/SparseVoxelOctree（687★ MIT）、theromis/Froxel（17★ MIT，MagicaVoxel 渲染器最完整复刻）、KdotJPG/OpenSimplex2（710★ CC0）。
- **GPL 只学思想不拷代码**：VCTGI（65★ GPL-3.0）、Luanti（13941★ LGPL）、Veloren/Cubyz（GPL-3.0）。
- **商业标杆参照**：Teardown（体素即场景，自研引擎，学其质感不学其架构）、MagicaVoxel/MagicaCSG（ephtracy 官方，免费可用于任何项目）、Hytale/Roblox/Fortnite（UGC 共创闭环）。

### 10.7 性能预算（密度优先下的硬指标）

- Draw call <200（旗舰档可放宽到 300）、三角 2–5M/帧、活动 chunk 500–1500、单 chunk 生成+mesh <5ms（Burst）、无 >50ms 尖峰、内存 <1.5GB。
- 有限地区满载 → 每地区可预烘焙 GI/lightmap，这是「不做无限」换来的最大红利：**表现上限反而比无限世界更高**。
