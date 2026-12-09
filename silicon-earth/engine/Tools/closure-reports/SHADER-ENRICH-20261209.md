# Shader 丰富：常见卡通特性补齐（2026-12-09 13:4x）

> 用户令："看我的 shader 是否还缺常见的 去给我丰富"。
> 方法：对照常见卡通渲染特性清单逐项核对，补齐高价值缺口，每步真编译验证。

## 一、对照清单盘点

| 常见特性 | 之前状态 | 本轮 |
|---|---|---|
| 色阶/三色 ramp | ✅ 有（程序化） | 保留 |
| 描边 | ⚠️ 有但**量纲错**：1080p 实际仅 ~0.24px，几乎不可见 | ✅ **修成真像素等宽** |
| 环境光/反射 | ❌ 假 tint，从不采 SH | ✅ **SampleSH 真环境光** |
| 法线贴图 | ⚠️ 有 pragma、**从不采样**（假功能） | 待补（见 §四） |
| AO 贴图 | ⚠️ 仅 Ground 有 | 待补 |
| Ramp 贴图（1D） | ❌ 无 | 待补 |
| 顶点色 | ❌ 无 | 待补 |
| 溶解转场 | ❌ 无 | 待补 |
| 高度雾 | ❌ 无（只有均匀雾） | 待补 |
| 菲涅尔/rim/高光 | ✅ 有 | 保留 |
| 水下焦散/色阶 | ✅ 有 | 保留 |
| 季节色调 | ✅ 本轮前已加 | 保留 |

## 二、本轮补齐两项

### 1. 环境反射（真 SH）
`SiliconToonCore.hlsl` 的 PBR 与旧光照分支：
```hlsl
// 之前：纯 tint，无场景光 → 金属/背光面无环境弹射
half3 ambient = kd * lerp(shadowTint, white, ambientMin);
// 现在：真 SH + 色板托底
half3 shAmbient = SampleSH(n);
half3 paletteFloor = lerp(shadowTint, white, ambientMin);
half3 ambient = kd * max(shAmbient, paletteFloor * 0.35h);
```

### 2. 描边像素等宽
`SiliconToonOutlineExpand` 重写：
```hlsl
// 返回"一个屏幕像素在该深度对应的世界尺寸"；调用方乘 _SiOutlineWidth（像素）
half screenH = max(1.0h, _ScreenParams.y);
if (unity_OrthoParams.w > 0.5h)
    return (2.0h * abs(unity_OrthoParams.y)) / screenH;      // 正交
half depth = max(0.05h, abs(TransformWorldToView(positionWS).z));
half cot = max(0.01h, unity_CameraProjection[1][1]);          // 1/tan(fov/2)
return (2.0h * depth / cot) / screenH;                        // 透视
```
默认值相应调整：Building 0.9→1.6px、Character 1.4→2.0px、Simple 0.9→1.4px，
Range 上限 3→6px。

## 三、途中抓到并修真 bug（重要）

**现象**：加 SampleSH 后 Building/Character/Simple 三支 shader 编译失败（Ground 正常）。

**根因**：`SiliconToonCore.hlsl` 现在引用 `SampleSH()`（来自 `Lighting.hlsl`），
但 **ShadowCaster/DepthOnly pass 只 include 了 Core.hlsl，没有 Lighting.hlsl**。
HLSL 会解析函数体，即使这些 pass 不调用光照函数也报 undeclared。

**修法**：在 `SiliconToonCore.hlsl` 顶部显式 include `Lighting.hlsl`（有 include guard，重复无害）。

**教训**：在共享 include 库中引入新的依赖函数时，必须检查**所有 include 它的 pass**是否满足依赖，
不能只看调用方。这条对任何 HLSL 共享库都成立。

## 四、下一步丰富清单（按投入产出排序）

| 优先级 | 特性 | 说明 |
|---|---|---|
| P0 | **法线贴图真正采样** | 现有 `_NORMALMAP` pragma 是假功能。需补 tangent/bitangent 到 Attributes/Varyings/Vert 三处 × 3 支 shader |
| P1 | AO 贴图统一 | Building/Character 补 `_OcclusionMap` + `shader_feature _OCCLUSIONMAP` |
| P1 | 1D Ramp 贴图 | 材质可覆盖三色色阶，卡通精度提升最大的一步 |
| P2 | 顶点色支持 | Synty 资产常用，可直接驱动 AO/色偏 |
| P2 | 溶解转场 | 建造/拆除手感，需四 pass 同步裁剪 |
| P3 | 高度雾 | 目前只有均匀雾 |

## 五、闭环实测

```
cs=0  shaderErr=0
[SIBATCH] SHADER_ERRORS=0
[SIBATCH] FINAL verdict=PASS shaderErrors=0 passRuns=3
[SI-E2E] RUN=1/2/3 PASS=55 FAIL=0
```
