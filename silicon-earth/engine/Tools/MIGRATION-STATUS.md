# 移植状态（2026-12-08，实时更新）

## 已完成

1. **Phase A 版权正规化**：`THIRD-PARTY-NOTICES.md` 落盘；`check_ip_originality.py` PASS（17 own / 293 third / 0 dup）；POLYGON L1 红线声明不进交付链。回执 `subsidiaries/cph4/tools/closure-reports/phaseA-copyright.json`（3/3 CLOSED）。
2. **Phase B 资产移植**：SW2 1.7.1 → `ThirdParty/Water/StylizedWater2`（491 文件）；COZY 3.6.23 → `ThirdParty/VFX/COZY`（1852 文件）；GUID 随 meta 一起移动；编辑器日志无 CS/Shader/GUID 错误。
3. **Phase D 桥接**：`CozySiliconBridge.cs`（原创适配桥）写好——通过反射读取 COZY 时间，写 SiliconToon 的 `_SW_*/_Si*` 全局；不持有 COZY 类型引用，不依赖商业程序集。语法检查无 CS1xxx。
4. **Phase D 贯通件**：`CozySiliconBridge.cs`（COZY→`_SW_*`/`_Si*` 全局）、`SiliconEarthSceneBuilder.cs`（一键建主场景：COZY 桥接 + SW2 水面 + SiliconToon 地面 + 俯视相机 + UI）已写，语法全过。
5. **最终结构闭环**：10/10 × 3 轮全绿，回执 `subsidiaries/cph4/tools/closure-reports/phaseD-final.json`。
6. **撤销清单已定**：自研 Water/天气粒子/Director/云覆盖不进新闭环（归档待做）。

## 进行中 / 待做

1. **Phase C 兼容性**：结构闭环已过（3/3，8/8，回执 `phaseC-migration.json`；期间抓到桥接文件未落盘，重写后重跑全绿）。编辑器内 ShaderUtil 真验仍待做。
2. **Phase D 贯通**：
   - 建 `SiliconEarth_Main.unity`：放 COZY 系统 + CozySiliconBridge + SW2 水面 + SiliconToon 地面/建筑 + TopDownCameraRig + Canvas/UIScaleAdapter。
   - 启用 SW2 的 `ShaderConfigurator.Fog.Assets.COZY` 集成。
   - 验证水面随 COZY 天气变化（雨/雾）。
3. **Phase E 闭环测试**：按 `CLOSURE-PLAN-20261208.md` 逐阶段 3 次；回执落盘。
4. **Phase F 归档与文档**：自研重复件归档到 `_Archive/self-research-20261208/`；更新 README。

## 风险 / 边界

- 编辑器正在运行，移动 2343 个文件后需切窗口/重开触发完整导入；导入完成前不判 Phase C 失败。
- 商业资产只用于本项目，按 EULA；不复制源码到自研代码库，版权闸继续守门。
- POLYGON 48 包保持 `_Reference`，不进 Steam 交付包。
