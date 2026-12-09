# 硅基世界体素方向大转弯（2026-12-07 CEO 令）

> 这是方向变更令，覆盖此前 D12/D21 的「固定俯视 2D + 预烘焙 + 不采纳 3A + 不引第二渲染栈」旧定案。旧认知正本 topics/silicon-world-canon-20261203.md 第八/九节里凡与此冲突的，以本页为准。

## 一、CEO 原话链（逐级加码，2026-12-07）

1. 「去调研最好的游戏体素表现，github最新最强大的」
2. 「如果能实现MagicaVoxel的体素体系，我就全部换成3D体素」
3. 「我要做体素 3A大世界！能程序化 能无限生长」
4. 「还要能UGC 玩家共创」「全面派出相关智能体去研究去调研，越多越好」
5. 前提授权：「不要纠结于之前怎么样。有必要可以重构底层。要有随时推翻的勇气。我不要那种很low的体素，要有MagicaVoxel 材质感和密度，要有光追，要有风格化，GI等等，用好团结引擎unity的底层技术。」

→ 目标 = **团结引擎上的体素 3A 大世界：MagicaVoxel 质感密度 + 光追感 + 风格化 GI + 程序化无限生长 + UGC 玩家共创**。允许重构底层、推翻旧裁决。

## 二、现状根因（实测，不是推断）

- 当前工程 `silicon-earth/ugc/tuanjie/FluxStreet`：团结 2022.3.62t15 / Tuanjie 1.10.3 + URP 14.2.0-t1。
- 现有「体素」是**伪 3D**：`ugc/tools/render-voxel.mjs` 把 3D 体素模型正交 56° 投影烘焙成 384px PNG 贴片（9 张 + atlas），运行时 Light2D + SpriteRelight 伪光照。**深度在投影那一步丢了**——这是密度/质感上不去的根因。
- **利好**：`ugc/tools/voxel-models.mjs` 里有真 3D 体素数据 `Map<"x,y,z",[r,g,b]>`（8 件模型，VOXEL_M=0.5m），不用从零建资产，只需把「投影成图」换成「体素直送 GPU」。
- 用户贴的 `StateRenderController`（guid 068b32e1...）盘上找不到，是编辑器未存盘组件。

## 三、MagicaVoxel 体系定义（官网第一手，非猜测）

- `ephtracy.github.io` 0.99.7.2（2025-07-12）= "GPU-based voxel art editor and **interactive path tracing renderer**"，免费可用于任何项目（禁转售软件本身）。
- 质感密度来源五件：①逐格材质 ID（非纯色）②类 Disney Principled BRDF 混合材质（Metal/Plastic/Glass/Cloud）③多次反弹颜色渗透（8+ bounce）④AO/软阴影烘焙 ⑤IBL+降噪。
- 关键证据：0.99.6.2 Unified Material System、SSS、0.97.2 bake AO/soft shadow、Sample->GI 需 3000+ 采样。
- 官网功能清单已落盘 `D:\FluxGroup-store\magica-voxel-spec-notes.md`。

## 四、已完成的调研结论（体素算法路，带证据）

- 团结 2022.3 确证支持 `Graphics.DrawMeshInstancedIndirect`/`DrawProceduralIndirect`；Unity 现成范例 artnas/UnityVoxelMeshGPU（compute 网格化+间接绘制，~650FPS）；**不做 GPU readback**（readback 仅 5FPS）。
- Mesh Shader 在 2022.3 不可用（文档 404）；降维成 compute + indirect draw。
- 实时复刻 3000spp 光追不可能；**离线烘焙 AO+软阴影+一次反弹 GI，运行时 URP Lit + SH 采样 + SSAO，可还原 ~80% 观感**。
- 三套架构：保守 60–70% / 进取 80–90%（推荐，含 GPU meshing + 编辑期 SDF 圆角 + SH GI；**SVDAG LOD 已被 CEO 否决，不采用**）/ 颠覆逼近离线光追（极重）。
- 推荐轮子：vercidium/meshing(682★ MIT)、artnas/UnityVoxelMeshGPU(59★ Apache)、EmmetOT/IsoMesh(333★ MIT)、xandergos/unity-sparse-voxel-octrees(132★ MIT)、AdamYuan/SparseVoxelOctree(687★ MIT)。GPL 的 VCTGI 只学思想不拷代码。
- 全文报告由后台 agent 产出（2026-12-07），本会话未另存独立文件，散在对话与 `D:\FluxGroup-store\voxel-*.json`、`voxel-readmes/`、`voxel-screenshots/`。

## 五、11 路后台调研（2026-12-07 铺开）

1 ✅ 体素渲染前沿算法（已完成，结论见上）；2 团结 URP 体素底层；3 光追 GI 可行性；4 程序化无限大世界；5 UGC 共创系统架构；6 UGC 创作工具形态；7 多人同步网络权威；8 体素资产格式序列化；9 AI 辅助体素创作；10 团结 UGC 内容分发；11 UGC 合规治理与商业模式。

收到齐后须合并成正式方案落 `cph4/research/`，并更新 DECISIONS（推翻 D21）。

## 六、相关交付件

- 调研件：`cph4/research/R-20261207-voxel-rendering-landscape.md`（GitHub 体素项目榜单，30 行）
- 截图：`D:\FluxGroup-store\voxel-screenshots\`（Veloren/Cubyz/VCT/svraster/VRC）、`D:\FluxGroup-store\ephtracy-shots\`（MagicaVoxel/MagicaCSG/Aerialod 18 张）
- 官网清单：`D:\FluxGroup-store\magica-voxel-spec-notes.md`

## 七、VoxelForge 接入实测（2026-12-07 当晚，已跑通）

- 模块正身：`silicon-earth/engine/Assets/VoxelForge/`（`VoxParser.cs`、`VoxelPathTrace.compute`、`Editor/VoxelForgeBaker.cs`），方向裁决正身 `silicon-earth/DECISIONS.md` D22。
- `.vox` v150 **多模型场景图**是必须的：`frog.vox` 有 18 组 SIZE/XYZI + nTRN/nGRP/nSHP，旧的单模型解析会把最后一个 SIZE(5×6×2) 覆盖全局并把 2122 体素挤进 60 格；正解=按 SIZE/XYZI 出现序建 RawModel，解析 nTRN 的 `_r`/`_t`、nGRP 子节点、nSHP 模型引用，从 root 组合变换后按世界坐标 bbox 重定位。修后 `frog.vox`=14×10×8 / 2122 体素。
- FourCC 常量按小端：`SIZE=0x455A4953`、`XYZI=0x495A5958`、`nTRN=0x4E52546E`（小写 n，原写成大写 N 会全漏）。`switch case` 必须用 `const`，不能用 `static readonly`。
- 团结无头编译：`-nographics` 下 NullGfxDevice 不编译 compute kernel，`FindKernel("Trace")` 必失败；渲染验证必须 `-batchmode -force-d3d11`，且 `Start-Process -WindowStyle Hidden` 避免黑窗。
- WGSL→HLSL 四个坑：`point` 是 HLSL 保留字（改 `hitPoint`）；`select` 不存在（改逐分量三元）；D3D11 编译器不接受 `[loop]` 且会强展开常量循环（全改 `while`，采样改 C# 多次单样本 Dispatch）；动态 vector 分量不能作左值（`cell[axis] += ...`，要构造整向量整体更新）。
- 当前路径追踪是 16spp / 4 bounce / 512²，编辑器烘焙出 PNG；`magicavoxel.vox` 无 RGBA 时走灰阶 fallback 调色板，不再全黑。端到端日志 `D:\FluxGroup-store\voxelforge-bake-12.log`，首图 `Assets/VoxelForge/Baked/frog_GI.png`。
- 本机只有 Tuanjie 2022.3.61t15，工程声明 2022.3.62t19；本轮错误均为明确代码/HLSL 错误，不归因版本不匹配。Burst 的 `Grpc.Net.Common` 警告是无头噪声，与 VoxelForge 无关。

## 八、URP 管线整合（2026-12-07 CEO 令「使用团结引擎的URP管线…要不能出问题」）

- 正身 `silicon-earth/DECISIONS.md` D23；`engine` 原为内置管线（manifest 无 URP、GraphicsSettings fileID 0），已登记 `com.unity.render-pipelines.universal@14.2.0-t1` 并同步 `engine_base_check.py` 白名单；`VoxelForgeURPSetup.Run()` 幂等生成 `Assets/Settings/VoxelForgeURP.asset` + `VoxelForgeRenderer.asset` 并设为默认管线。
- `ugc/tuanjie/FluxStreet` 是 D18 独立实验工程，虽自带 URP 14.2.0-t1，但不与 engine 合并；这次整合落在 engine。
- 渲染链：`.vox` → `VoxParser` → `VoxelMeshBuilder`（暴露面剔除 + 顶点色 + 俯视 GI UV + 简易 AO）→ `Shaders/VoxelLit.shader`（URP UniversalForward、SRP Batcher、主光+SH+固定环境底光）→ `VoxelForgePrefabBuilder` 生成 Mesh/Material/Prefab。GI 是调制项，不替换调色板顶点色，否则俯视 GI 背景会把侧面染黑。
- `IndexFormat` 在 `UnityEngine.Rendering` 命名空间；Editor asmdef 引用 `Unity.RenderPipelines.Universal.Runtime/.Editor`；probe 在 `Assets/Editor`（Assembly-CSharp-Editor）可通过 autoReferenced 调用 `VoxelForge.Editor`。
- 无头验证命令需同时设 `VOXELFORGE_URP_ALL=1`、`VOXELFORGE_BAKE_VOX=<frog.vox>`、`VOXELFORGE_PREVIEW=1`，`-batchmode -force-d3d11`。最终日志 `D:\FluxGroup-store\voxelforge-urp-preview-3.log` 无 `error CS` / `Shader error`，预览 `Assets/VoxelForge/Baked/frog_URP.png` 真实出图。
- 旧坑复现：新增 Editor 脚本后第一轮会报一次 `CS0234 VoxelForgePreviewRenderer`，资源导入后重跑即消失；不要把这种首轮瞬态当作真实引用错误。
- 地基守卫剩余失败与本轮无关：本机 t15 vs 工程 t19 版本钉、旧构建快照 day=765 vs 世界 day=885。
- **不做 LOD**（CEO 原话「不要做LOD，我俯视角你做什么lod」）：俯视角固定距离，LOD 只引入 popping 与多套资产维护成本；性能只靠 chunk/视锥剔除、暴露面网格化、合批/indirect draw。已同步改 master plan 与 D23 第 5 条。

## 九、高质量体素模型生产手册（2026-12-07 CEO 令「先好好研究如何做出来高质量的体素模型」）

- 正本：`cph4/research/R-20261207-voxel-model-quality-playbook.md`。三路只读研究（本地正典 / ephtracy 作品拆解 / 外部工艺与 AI 边界）已合并。
- 核心：剪影一眼可读 → 44 色/6–8 槽 → 三级细节 → 单一主光 → 烘焙 GI/AO → 真实 URP 机位验收；AI 只做概念/三视图/深度/草稿，禁止 mesh 直出成品。
- 硬判据：p10–p90 明度跨度 ≥60、色板 60/30/10、主体占画面 25–35%、silhouette IoU ≥0.95、暗部 >45/255。frog 验证件跨度仅 13、背景单色桶 76%，只是管线验证，不是质量标杆。
- 绝对禁止：LOD/SVDAG、贴图噪声、>44 色、随机贴片、无源补光、双影、发光面乘 AO、单模型 `.vox` 解析。

## 十、MagicaVoxel 示例图细拆 + URP LookDev 落地（2026-12-07）

- 正本：`cph4/research/R-20261207-magica-sample-breakdown.md`；用户三张图的量化指标存 `D:\FluxGroup-store\reference-image-metrics.json`。三张跨度 152–162，中心比两侧亮 40–60 灰阶；冷站台 91% 冷、教堂 75% 暖、湖畔 church 低饱和暖冷对撞。
- URP 产物：`engine/Assets/VoxelForge/Art/` 下 DesktopTheme + NeonNight/CathedralWarm/DawnCool 四个 VolumeProfile 与 DesktopThemeVolume.prefab；`VoxelForgeLookDev.cs` 幂等生成，D24 记录参数。
- 两个必踩坑：①`VolumeProfile.Add<T>()` 后必须 `AssetDatabase.AddObjectToAsset(component, profile)`，否则 YAML 里 components 全是 `fileID: 0`；②`UniversalRendererData.postProcessData` 必须挂 URP 官方 `PostProcessData.asset`，否则相机 `post=True` 也不生效，预览图与无后处理图哈希完全相同。
- 预览相机用 `camera.GetUniversalAdditionalCameraData()` 而不是 `GetComponent<UniversalAdditionalCameraData>()`。最终日志 `D:\FluxGroup-store\voxelforge-lookdev-5.log`，带后处理预览 `Assets/VoxelForge/Baked/frog_URP_LookDev.png` 与无后处理版哈希不同。
- 结论：Volume 只放大素材，救不了 frog。frog 仍不达示例图明度跨度/主体落点，英雄资产必须按质量手册重做。
