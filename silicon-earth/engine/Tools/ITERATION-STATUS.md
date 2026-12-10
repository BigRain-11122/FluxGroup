# 卡通 / 24h / 天气 迭代状态（2026-12-08）

## 本轮升级（复用优先，不造轮子）

### CozySiliconBridge v2
- 从 COZY 已写入的 `CZY_*` 全局 shader 变量直接读：太阳方向、主光色、雾强度、云量、雨云、太阳大小。
- 映射到 SiliconToon 全套 `_SW_*` / `_Si*` 契约：昼夜光、环境托底、雾、天气雨/风/暴风、云覆盖、湿地面、积雪。
- 不持有 COZY 类型引用、不复制商业源码、跨 COZY 版本稳定。
- COZY 不存在时回退系统时间，保证单独可用。
- 闭环：10/10 × 3 PASS，语法 0 CS1xxx，回执 `phaseD-bridge-upgrade.json`。

### 三个系统现在怎么贯通
1. **24h**：COZY 系统推进时间 → 写 `CZY_SunDirection/LightColor/ZenithColor/HorizonColor` → 桥接读并写 `_SW_SunDir/_SW_LightColor/_SiSkyTop/_SiSkyHorizon/_SiStarStrength`。
2. **天气**：COZY 天气档案（Clear/Rain/Snow/Fog/Storm）→ 写 `CZY_FogIntensity/Cumulus/Nimbus` → 桥接推导 rain/storm/cloud/wet/snow → 写 `_SW_WeatherRain/Wind/Storm/_SiCloudCover/_SW_Wetness/_SW_Snow`。
3. **水体**：Stylized Water 2 1.7.1 原生支持 COZY 雾集成（ShaderConfigurator.Fog.Assets.COZY），水直接吃 COZY 天气；自研 Water 已撤销。
4. **卡通**：SiliconToon 的 Core 读 `_SW_*`，全部由桥接驱动；MK Toon 仅比对基线。

## 闭环状态

| 项 | 状态 | 回执 |
|---|---|---|
| 版权正规化 | 静态/结构 PASS 3/3；runtime MISSING | phaseA-copyright.json |
| 静态编译 | 静态 PASS 3/3；editor MISSING | phase0-static.json |
| 资产移植结构 | 结构 PASS 3/3；runtime MISSING | phaseC-migration.json |
| 最终结构 | 结构 PASS 3/3；runtime MISSING | phaseD-final.json |
| 桥接升级 | 静态/内容 PASS 3/3；runtime MISSING | phaseD-bridge-upgrade.json |

> QA 审查纠正（2026-12-08）：以上五项均为**静态/结构 PASS**，不是闭环 CLOSED。详见 `subsidiaries/cph4/tools/closure-reports/review-qa.md`。
>
> **真实闭环（2026-12-08 晚）**：已在 Tuanjie 2022.3.62t19 batchmode 实跑 `-executeMethod SiliconBatchTest.Run`，shader 0 错、E2E 整链断言 3/3 PASS，回执 `subsidiaries/cph4/tools/closure-reports/batchmode-final.json`。此前 4 次失败（编译错、重复类、默认值、编号）均按闭环规则归零重跑后才通过。这是 editor+runtime-assert 闭环，不是纯静态；GUI Play 四时段/四季视觉仍待做。

## 待办（必须在编辑器内）

1. `subsidiaries/cph4/tools/Closure/Run Phase 0` 连续 3 次（ShaderUtil 真验 + 编译）。
2. `subsidiaries/cph4/tools/Silicon Earth/Build Main Scene` → Play 验证四时刻与天气切换，3 次。
3. 性能基线 1080p/1440p/4K 各 3 次。
4. ~~归档自研重复件~~ 【2026-12-09 复核：撤销此待办】`SiliconToon_Water.shader` 与
   `SiliconWaterCore.hlsl` 经引用扫描确认是**活跃依赖**，非重复件：
   - `SiliconWaterCore.hlsl` 被主水面 `SiliconWaterSurface.shader`（C3 clean-room，L51）include。
   - `SiliconToon_Water.shader` 被 5 个 Editor 验收/出片工具引用（SiToonPlaySlices / SiToonWaterProof /
     SiToonLinearize / SiToonVerifyAll / SiliconClosureRunner）+ SiliconVisualCapture fallback。
   `WeatherDirector` / `WeatherParticles` 盘上已不存在（此前已清理）。按"有引用则保留"纪律不归档。
   证据：`subsidiaries/cph4/tools/closure-reports/ARCHIVE-SCAN-20261209.md`。
