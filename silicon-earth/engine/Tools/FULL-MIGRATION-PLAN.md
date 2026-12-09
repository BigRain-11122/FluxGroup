# 硅基世界 · 全资产移植与贯通计划（2026-12-08）

> 用户令：列好计划，移植好所有功能，互相贯通，闭环测试完毕，版权正规化，完全属于我的。
> 原则：复用优先（用户已下载资产），不自造轮子；每阶段闭环 3 次才进下一阶段。

## 0. 资产盘点（实测）

| 资产 | 版本 | 文件数 | 源位置 | 目标位置 |
|---|---|---:|---|---|
| Stylized Water 2 | 1.7.1（2026-05） | 491 | `_Reference/StylizedWater2` | `ThirdParty/Water/StylizedWater2` |
| COZY Weather | 3.6.23 | 1852 | `_Reference/COZY` | `ThirdParty/VFX/COZY` |
| MK Toon | 3.4.2B | 134 | `_Reference/MK-Toon` | 已有 `ThirdParty/Shader/MISC-060`（比对基线） |
| POLYGON 48 包 | AD-001~048 | 137744 | `_Reference/POLYGON` | 保持 `_Reference`（L1 许可红线，见 §5） |
| GUI 包 | — | 50911 | `ThirdParty/GUI` | 保持 |

## 1. 阶段计划

### Phase A · 版权正规化（先做，未过不移植）
1. 为 Stylized Water 2、COZY 建立 `THIRD-PARTY-NOTICES.md`：名称、版本、作者、来源、许可类型、资产商店 EULA 声明、使用范围。
2. 确认自研 `SiliconToon` 的 `NOTICE.md` 仍 PASS（`check_ip_originality.py`）。
3. 明确 POLYGON 48 包为 L1 许可红线：仅原型/参考，不进交付链（用户下载但来源是淘宝转售，无商业授权）。
4. 闭环判据：NOTICE 文件落盘、每条有来源与许可、自研版权闸 PASS → 3 次一致。

### Phase B · 资产移植（复制，不删源）
1. 复制 `_Reference/StylizedWater2` → `ThirdParty/Water/StylizedWater2`。
2. 复制 `_Reference/COZY` → `ThirdParty/VFX/COZY`。
3. 保留 `.meta` 与 GUID：复制后不重导入、不改 GUID；若 Unity 报重复 GUID，先删 `_Reference` 副本。
4. 闭环判据：目标目录文件数一致、无重复 GUID 报错、Unity 编译无 error CS → 3 次一致。

### Phase C · 兼容性核验
1. 在团结 2022.3.62t19 / URP 14.2.0-t1 下编译 Stylized Water 2 1.7.1（ShaderConfigurator + watershader 生成）。
2. 核验 COZY 3.6.23 的 meta GUID 断链数 = 0（用 Unity API `GetMonoBehavioursWithMissingScriptCount`）。
3. 核验 SW2 的 COZY 雾集成枚举可用。
4. 闭环判据：ShaderUtil 真验 0 error、断链 0、集成枚举存在 → 3 次一致。

### Phase D · 功能贯通
1. **水体**：SW2 水面材质接入；用 `StylizedWaterDataProvider` 给其他系统提供波浪/深度数据。
2. **天气**：COZY `CozySystem` 为主控；SW2 `ShaderConfigurator.Fog.Assets.COZY` 启用雾集成。
3. **卡通桥**：`SiliconWeatherSystem` 改为从 COZY 读时间/天气权重，写 `_SW_*` 给 SiliconToon；不再自造粒子/云/雨涟漪。
4. **相机**：`TopDownCameraRig` 挂 Main Camera；`UIScaleAdapter` 挂 Canvas。
5. **场景**：建一个 `SiliconEarth_Main.unity`，放 COZY 系统 + 水面 + 卡通地面 + 相机 + UI。
6. 闭环判据：场景启动无报错、四时刻水面与卡通材质同步变化、天气切换水面雾同步 → 3 次一致。

### Phase E · 闭环测试
1. 按 `CLOSURE-PLAN-20261208.md` 逐 Phase 跑：静态 3 + 编辑器 3 + 运行时 3 + 场景 3。
2. 每轮落盘 JSON 回执；失败即归零重跑。
3. 闭环判据：所有 Phase 的 `closed=true`。

### Phase F · 最终整理
1. 归档自研重复件：`SiliconToon_Water.shader`、`SiliconWaterCore.hlsl`、`SiliconWeatherDirector.cs`、`SiliconWeatherParticles.cs`、Sky 噪声云、Water 雨滴涟漪 → `_Archive/self-research-20261208/`。
2. 更新 `README.md` / `REPO-MAP.md`：说明哪些是自研、哪些是第三方、版权正规化状态。
3. 闭环判据：目录干净、文档一致、3 次核对无误。

## 2. 关闭的自研件（不再维护）

- `Assets/SiliconToon/Shaders/SiliconToon_Water.shader` + `Includes/SiliconWaterCore.hlsl`
- `Assets/SiliconWeather/Runtime/SiliconWeatherDirector.cs` + `SiliconWeatherParticles.cs`
- Sky `_SiCloudCover` 噪声云、Water 雨滴涟漪
- 理由：用户下载资产已覆盖这些能力，且 SW2 原生集成 COZY，复用优先。

## 3. 版权红线

1. SW2 / COZY / MK Toon：Asset Store EULA，商业资产，用户已拥有；可用于其项目，但源码/Shader 文本不拷入自研代码库当原创。
2. POLYGON 48 包：L1 许可红线（淘宝转售无商业授权），仅原型/参考，不进交付链。
3. GitHub MIT/BSD 轮子：只借鉴思路与署名，不复制代码。
4. 自研 SiliconToon：保持 NOTICE 与版权闸 PASS。

## 4. 当前状态

- Phase A 未开始（本件刚立）。
- 未复制/未删/未改任何资产，等确认后按序执行。
