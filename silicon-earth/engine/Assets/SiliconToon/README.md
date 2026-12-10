# SiliconToon — 硅基世界自研卡通渲染 Shader 套件

> 2026-12-08 立项。用户令：参考第三方卡通 shader 的思路，**写一套自己的、比它更好的、基于团结最新版 URP 管线特性和框架**的硅基世界全套卡通 shader。

## 定位（为什么不是照搬 MK Toon）

- 第三方方案（MK Toon 3.4.2B）是**通用第三人称卡通**：面向角色、全 PBR 分支、参数面广。
- 硅基世界美术基准（`engine/ART-DIRECTION.md`）要求的是**固定正交俯视、清楚的大轮廓、材质分区、墙/地面各自面投影、发光独立、无硬烘焙日光**。
- 所以自研不是复制参数，而是**为俯视角卡通城市/地形定制**：更少的无关分支、更强的轮廓与色块控制、SRP Batcher 友好、与 POLYGON 资产和顶点色材质参数直接对接。

## 技术地基（实证，不凭记忆）

- 引擎：团结 2022.3.62t19 / URP 14.2.0-t1（`ProjectVersion.txt` + `packages-lock.json`）。
- 参照框架：`Library/PackageCache/com.unity.render-pipelines.universal@14.2.0-t1/Shaders/` 官方 `Lit.shader`/`SimpleLit.shader`/`ComplexLit.shader`/`TerrainLit.shader` 与 127 个 HLSL 库。
- 团结 HLSL 避坑：体素线曾踩 `h/f` 后缀 `unexpected token`，但 COZY 22 shader 的 865 处 `1.0f` 在 62t19 实测不报错——**以本机无头编译为准，不预设立面假设**。
- 不依赖旧的 `VoxelForge/VoxelLit.shader`（用户判定过时）；本套件独立实现。

## 版权口径

- 本套件为硅基世界原创实现；参考的是**公开技术思路与 URP 官方框架**，不复制任何第三方 shader 代码文本。
- 授权事实与商用化清单见 `subsidiaries/cph4/tools/silicon-toon-IP.md`。
- 第三方资产（POLYGON / MK Toon / COZY）仅作原型验证与测试素材，不进交付链。

## 目录

- `Shaders/`：对外 shader（SiliconToon/*）
- `Shaders/Includes/`：共用 HLSL（色阶/ramp/轮廓/面投影）
- `Editor/`：材质批转换与验证工具
- `Tests/`：EditMode 契约测试

## 设计规格与验收

- 设计规格：`subsidiaries/cph4/tools/silicon-toon-spec.md`
- URP 技术骨架：`subsidiaries/cph4/tools/silicon-toon-urp-skeleton.md`
- 场景/材质盘点：`subsidiaries/cph4/tools/silicon-toon-scene-audit.md`
- 验收：无头编译 `CS_ERRORS=0` / `SHADER_ERRORS=0`，测试场景材质抽查命中 SiliconToon shader。
