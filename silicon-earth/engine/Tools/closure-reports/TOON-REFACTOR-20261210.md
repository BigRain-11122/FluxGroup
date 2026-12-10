# 卡通渲染全面改造交付（2026-12-10）

> 用户令：「去全面改造我的卡通渲染」。本轮是**真改代码**，不是调研报告。
> 上轮教训：NPR v2 五函数只定义在 Core、零调用，却报"已落地"＝假绿。本轮每一处都以"真接线 + 静态闸断言真调用 + 负控打红"三重验证。

## 一、改造清单（全部真接线，默认关闭零回归）

| 函数 | 上轮状态 | 本轮接线位置 | 默认 | 验证 |
|---|---|---|---|---|
| `SiliconToonRampLUT` | 死函数 0 调用 | Core `SiliconToonPBR` + `SiliconToonLighting` 的 ramp 调用点（2 处） | `_SiRampOn=0` 回退程序化三段色 | 闸 realcall=2 |
| `SiliconToonMatcap` | 死函数 0 调用 | Core `SiliconToonPBR` return 前，按 metallic 权重叠加 | `_SiMatcapStrength=0` | 闸 realcall=1 |
| `SiliconToonDither` | 死函数 0 调用 | Core 新增 `SiliconToonAlphaClip` helper → 4 支不透明 shader 的 `_ALPHATEST_ON` | `_SiDitherOn=0` 硬裁切 | 闸 helper=1 + 4 支 alphaClip |
| `SiliconToonAnisoSpec` | 死函数 0 调用 | Character Frag，沿 `tangentWS` 拉丝高光 | `_SiAnisoStrength=0` | 闸 realcall=1 |
| `SiliconToonTriplanarUV` | 死函数 0 调用 | Ground 世界投影路径，按法线主轴选投影面（陡坡不再拉伸） | `_SiUseWorldUV=0` 走原 uv | 闸 realcall=1 |
| `SiliconSeasonTint` 天气断链 | 读 `_SiSeasonTint` 但无 C# 写 | 改读宿主已写的 `_SW_Season` 四季权重，标量 lerp 映射（无数组，兼容 target 2.5） | 两者都未接线→原色 | 闸 `_SW_Season` 声明 |
| `SiToonExtensionDriver` | 只驱动 rim/ramp/matcap | 补 Aniso（power/strength）+ Dither（on）全局量写入 | 全部默认 0/关 | 闸 driver.writes 5 项 + zero.regress |

## 二、关键技术决策（避坑）

1. **前置声明而非移动函数体**：v2 五函数定义在 `SiliconToonPBR` 之后，HLSL 要求先声明后调用。加 3 条 prototype（RampLUT/Matcap/AnisoSpec），签名与实现逐字一致，闸校验。
2. **递归防护**：第一版误把 `SiliconToonRampColor` 改成调 `RampLUT`，而 `RampLUT` 内部又调 `RampColor`＝无限递归。已修正为"RampColor 保持纯基线，调用点改用 RampLUT"，闸 `no.recursion` 断言 RampColor 函数体不得含 RampLUT。
3. **零 CBUFFER 改动**：所有新参数走全局 uniform（`Shader.SetGlobal*`），不碰 `UnityPerMaterial`，跨 pass 一致性闸保持全绿（6 支 shader × 3~4 pass）。
4. **季节映射用标量 lerp 链**：不用 `const half3 SEASON[4]` 数组初始化（target 2.5 老编译器可能不支持），改标量 lerp，降编译风险。
5. **fog 断链本轮不改**：`_SW_FogColor` 有 5 处 C# 写但零 shader 采样，桥接需改运行时 C#（无法编译验证），风险>收益，**如实登记为已知缺口**，不假装修好。

## 三、验证证据

### 静态闸 v3：`engine/Tools/verify_toon_static.py` — 43 项全 PASS
```
PASS wire.rampLUT.realcall calls=2
PASS wire.matcap.realcall calls=1
PASS wire.dither.helper calls=1  + wire.alphaClip ×4
PASS wire.aniso.realcall calls=1
PASS wire.triplanar.realcall calls=1
PASS wire.rim ×3
PASS no.recursion RampColor is pure baseline
PASS cbuffer.identical ×6 / pass.shadow ×6 / outline.pixel ×3
PASS zero.regress ramp/matcap/aniso/dither default off
SUMMARY fails=0 VERDICT=PASS
```

### 负控（证明闸能被打红，非自欺）
```
故意把 RampLUT 调用改回 RampColor → FAIL wire.rampLUT.realcall calls=0 / SUMMARY FAIL
恢复 → SUMMARY PASS
```

## 四、未验证（诚实列出，不得当绿）

| 项 | 原因 | 复验 |
|---|---|---|
| 真 HLSL 编译 `hasError=false` | 编辑器被并行 water 线占用（11 Tuanjie + 38 ShaderCompiler + 2 ILPP），CANON 禁开第二实例 | 编辑器空闲跑 `SiToonVerifyAll.Run`（9 支） |
| C# 真编译 | 同上 | 同上，`CS_ERRORS=0` |
| 像素级效果（ramp/matcap/aniso/dither 视觉差异） | 需真场景 + 驱动打开开关 + 定妆图 | 场景生成后 `SiToonPostProof` 对照 |
| `_SW_FogColor` 桥接 | 本轮主动不改（见 §2.5） | 后续单独议题，需改运行时 C# + 编译 |

## 五、下一步

1. 编辑器绿窗口 → `SiToonVerifyAll.Run` + `SiToonPostContract.Run` 真编译闸。
2. 真编译绿后 → `SiToonExtensionDriver` 逐个打开开关（ramp/matcap/aniso/dither）出像素对照，验 visual 差异。
3. 独立议题：`_SW_FogColor` → 后处理 `_SiFogColor` 桥接；变体闸预算对齐（Ground 23048 vs taxonomy ≤768）。

## 六、交付地址

- 改造交付全文：`D:\FluxGroup\silicon-earth\engine\Tools\closure-reports\TOON-REFACTOR-20261210.md`
- Core 库：`D:\FluxGroup\silicon-earth\engine\Assets\SiliconToon\Shaders\Includes\SiliconToonCore.hlsl`
- 静态闸 v3：`D:\FluxGroup\silicon-earth\engine\Tools\verify_toon_static.py`
- 驱动：`D:\FluxGroup\silicon-earth\engine\Assets\SiliconToon\Runtime\SiToonExtensionDriver.cs`
