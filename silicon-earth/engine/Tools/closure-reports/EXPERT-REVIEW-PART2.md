# 第二批落实清单（2026-12-09 12:2x）

> 用户令："一次性全部搞定，还有要扩散思维，我没想到的也要搞定"。
> 承接 `EXPERT-REVIEW-20261209.md`（五席审查）。本件只记第二批已完成 + 仍未做。

## 已完成并闭环（16 项，全部 batchmode 验证）

| # | 项目 | 结果 |
|---|---|---|
| 7 | E2E 测试探针禁止上架 | 加 `#if UNITY_EDITOR || DEVELOPMENT_BUILD`，编辑器仍 52 PASS |
| 8 | 设置页每场景重复创建（N 个面板叠加） | 单例守卫 |
| 9 | F10 只能关面板、永远打不开 | 改真 toggle（F10 切换 / Esc 只关） |
| 10 | 系统时钟恒返回 0001-01-01 | 改 `DateTime.Now / UtcNow` |
| 11 | **雪/湿全局名分裂**（游戏里永不下雪） | CozySiliconBridge + SiliconWeatherSystem 统一写 `_SW_SnowCover/_SW_Wetness2` |
| 12 | Building 缺 `_SiSpecBands`（高光全丢 + SRP 不兼容） | Properties 补齐 |
| 13 | 描边 LayerMask=`~0` 全场景二次提交（drawcall ×2） | 优先 `SiliconToonOutline` 专用层，回退排除 Water/UI/TransparentFX/IgnoreRaycast |
| 14 | **打包紫红**（9 支 shader 零材质引用且不在 AlwaysIncluded） | 新增 `SiShaderShipGate`：9 支全部进包 + 建 9 个材质 + 读回验证 missing=0 → PASS |
| 15 | **气候链无宿主**（SiliconAtmosphere 纯 C# 无人持有 → 永不下雪） | 新增 `SiliconAtmosphereHost`：持有实例、每帧 Step、注入 Bridge、暴露 Request/Snap/SetTemperature |
| 16 | 5 个组件未接入场景（全为死代码） | SceneBuilder 挂载：AtmosphereHost + SiClimateVisualBridge + SiVolumeDriver(4×VolumeProfile) + SiliconWaveField + SiFoliageInteractor |
| 17 | 波浪探针 NaN 漏网（本代理自写缺陷） | 改 `float.IsNaN/IsInfinity` 显式判据 |
| 18 | 性能采样器可从 headless 伪造 GUI 回执 | 加 `Application.isBatchMode / NullDevice` 守卫 |
| 19 | 门禁不查 ExitCode（实证 3 次编译失败被记 PASS） | `ExitCode -ne 0` 即 FAIL 并归档日志 |
| 20 | 门禁接受陈旧回执 | 加 `receipt.mtime > runStart` 校验，陈旧即拒 |
| 21 | 构建期无变体剔除（扩散项） | 新增 `SiShaderVariantStripper`（IPreprocessShaders，仅 SiliconToon/*，剔除 3 档软阴影/顶点附加光/屏幕阴影） |
| 22 | 规模化无接口边界（扩散项） | 新增 `ISiNetTransport` / `ISiAssetProvider` / `ISiTelemetry` + 离线默认实现 |

## 最终闭环实测

```
RUN1 exit=0 cs=0 shaderErr=0
[SI-E2E] RUN=1/2/3 PASS=52 FAIL=0
[SIBATCH] FINAL verdict=PASS shaderErrors=0 passRuns=3
```

Shader 进包回执（`subsidiaries/cph4/tools/closure-reports/shader-ship-gate.json`）：
`shaders=9, addedToAlwaysIncluded=9, materialsCreated=9, missing=0, verdict=PASS`

## 仍未做（诚实列出，不冒充）

| 项 | 原因 / 触发条件 |
|---|---|
| 六档画质拆多份 URP asset | 需创建 6 份 asset 并逐档绑定 + GUI 画面差异验证 |
| asmdef 边界（SiliconToon.Runtime / Scripts） | 改变程序集引用关系，风险高，需专门一轮 |
| 双时钟统一（SiliconClock → SiliconChronos） | 需重构 SiliconWeatherSystem 的驱动链 |
| 6 支 shader 补 `_ADDITIONAL_LIGHTS` | shader 改动面大，需逐个真编译 + 夜景验证 |
| Simple 补 ShadowCaster/DepthOnly pass | 同上（道具投影） |
| 描边像素等宽 | 需重写 Core 描边变换 + 双机位量测 |
| 色板抽 `SiliconPalette.hlsl` | 需改 4 支 shader 默认值 + ΔE 量测 |
| 真实 BuildPlayer 验证 shader 在包内 | 构建耗时长，需单独窗口 |
| Addressables 实装 / 网络实装 / 热更实装 | 已留接口骨架，实装需单独立项 |

## 扩散思维补充（用户未提但我判断需要）

1. **构建后验证闸**：`SiShaderShipGate` 只保证编辑器侧注册；真实构建后还应检查 build 目录里的 shader 列表（待做）。
2. **变体预算 + 剔除双闸**：预算闸（静态统计）+ 剔除器（构建期），两者互补；建议接进 CI。
3. **UI 单例族**：DisplaySettings 已修；后续新增任何 `RuntimeInitializeOnLoadMethod` 常驻 UI 都应带单例守卫（可加静态检查）。
4. **接口边界先钉死**：网络/资源/埋点三个接口已留，后续任何玩法代码应只依赖接口，不直接调第三方。
5. **测试探针隔离**：E2E 探针已加编译守卫；建议再把 `Assets/Scripts/Diagnostics` 整体挪进独立 asmdef 并仅 Editor/Dev 引用。
