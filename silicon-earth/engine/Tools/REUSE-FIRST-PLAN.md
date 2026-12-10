# 复用优先计划（2026-12-08）

> 用户令：不要自己瞎搞，我下载的能抄就抄。本件撤销“自研水/天气”的重复造轮子路线。

## 0. 本地现成资产（盘点实证）

| 资产 | 版本 | 规模 | 位置 | 能力 |
|---|---|---|---|---|
| Stylized Water 2 | **1.7.1**（2026-05，最新 2.x） | 491 文件 | `Assets/_External/Reference/_Reference/StylizedWater2` | 波浪、泡沫、焦散、折射、浮力、河流、水下、反射、交互涟漪、12 预设、5 个 demo 场景、完整 Runtime/Editor |
| COZY Weather | **3.6.23** | 1852 文件 | `Assets/_External/Reference/_Reference/COZY` | 24h 昼夜、天气状态机、云/雨/雪/雾/风、季节 demo、完整 Runtime/Editor/Profile |
| MK Toon | 3.4.2B | — | `Assets/_External/Reference/_Reference/MK-Toon/MKToon` + `Assets/_External/Vendor/ThirdParty/Shader/MISC-060` | 15 URP shader，卡通渲染 |
| POLYGON 48 包 | AD-001~048 | — | `Assets/_External/Reference/_Reference/POLYGON` | 城市/角色/植被模型 |

## 1. 决策（复用优先）

1. **水体**：直接用 Stylized Water 2 1.7.1，弃用自研 `SiliconToon/Water` 路线。
   - 用户下载且本地有完整包；1.7.1 明确支持 2022.3+（CHANGELOG 有 2022.3/Unity6 修复）。
   - 自带浮力/河流/水下/反射，是自研水无法短期追平的。
2. **天气/四季**：COZY 3.6.23 为主；自研 `SiliconWeather` 保留为“桥”，只负责把 COZY 状态映射到 `_SW_*` 给 SiliconToon 卡通 shader 用，不再自己造粒子/云。
3. **卡通渲染**：MK Toon 已有，但用户先前明令“自研一套自己的、比他更好的”，所以保留自研 `SiliconToon`，MK Toon 留作比对基线，不进交付链。
4. **自研新增撤销**：`SiliconWeatherDirector.cs`、`SiliconWeatherParticles.cs`、Sky 的 `_SiCloudCover` 噪声云、Water 的雨滴涟漪——这些都是重复造轮子，标记为“不用/待归档”，不进新闭环。

## 2. 落地步骤（复用版）

### Step 1 · 环境核验（先做，不写代码）
1. 确认 Stylized Water 2 1.7.1 在团结 2022.3.62t19 / URP 14.2.0-t1 下能否导入编译。
   - 读 `ShaderConfigurator.cs` / `WaterShaderImporter.cs` 看版本门控。
   - 跑一个无头导入，看 `ShaderUtil.ShaderHasError` + Editor.log。
2. 确认 COZY 3.6.23 现有工程里已修复的 meta GUID 断链仍在（记忆：133 个 .cs.meta 修复、0 断链）。
   - 但注意：`ThirdParty/VFX` 当前是空目录，COZY 只剩 `_Reference` 副本；需确认是否要重新导入正式位。

### Step 2 · 水体接入
1. 在 `_Demo/StylizedWaterDemo.unity` 或 `RiverDemo.unity` 里取现成 water material/prefab。
2. 验证 4 个时刻（0/6/12/18）水面表现。
3. 若编译通过，删除/归档自研 `SiliconToon_Water.shader` + `SiliconWaterCore.hlsl`。

### Step 3 · 天气接入
1. 用 COZY 的 `CozySystem` + Weather Profile，不用自研状态机做主控。
2. 保留 `SiliconWeatherSystem` 作为“COZY → `_SW_*`”适配桥：读 COZY 的时间/天气权重，写 `_SW_LightColor/_SW_AmbientMin/_SiSkyTop` 等。
3. 归档自研 Director/Particles/云覆盖。

### Step 4 · 闭环验证（按 CLOSURE-PLAN）
- Phase 0：复用资产导入编译闭环（静态 3 + 编辑器 3）。
- Phase 1：COZY 24h + 水面四时刻闭环 ×3。
- Phase 2：COZY 天气切换 + 水面响应闭环 ×3。

## 3. 版权与法务

1. Stylized Water 2 / COZY / MK Toon 均为 Asset Store 商业资产，头部注明 “Copyright protected under Unity Asset Store EULA”。
2. 用户已下载/拥有 → 按 Asset Store 单实体许可，可用于其项目；但必须：
   - 不把源码/Shader 文本拷入自研代码库当“原创”（版权闸仍有效）。
   - 发布时按平台要求做 AI 披露与第三方署名；不把商业资产源码外传。
   - 若后续商业化，确认授权覆盖目标平台（Steam PC 属常规覆盖）。
3. 自研 `SiliconToon` 的 NOTICE 保留，继续作为原创卡通体系。

## 4. 当前状态

- 计划已立，Step 1 开始前不做任何新建/修改。
- 等用户确认：是否按本计划把水体/天气切换到下载资产？
