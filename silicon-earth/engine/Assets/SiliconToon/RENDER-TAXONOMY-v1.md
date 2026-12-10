# 硅基世界渲染体系 · 域细分正典 v1（2026-12-10）

> 目标：**不做大而全**。一支 shader 只服务一个渲染域；域内只按预算档分叉（≤3 档）；物类差异一律走材质参数。
> 现状基线：11 支 shader / 9 个材质 / 1 个 3D Renderer / 354 个材质资产 / 0 个 2D 资产。

## 0 三条铁律（先定死，再谈细分）

1. **域内 pass 集合固定**：一个域的所有变体必须有同一组 pass（Forward/Shadow/Depth/Outline）。
   pass 随物类增减 = 深度/阴影/合批全断（当前 Foliage/Simple/Terrain 就缺 Shadow+Depth）。
2. **物类差异不进 shader**：建筑/道具/角色的差别只有 metallic、rim、风摆、描边宽度 ——
   这些是**材质参数**，不是 shader 分支。三支 32 属性同构 shader 是反模式。
3. **变体预算是硬门**：每支构建后 ≤ 768 变体；shader_feature 优先，multi_compile 只保留 URP 必需项。
   现状 Ground 23048 理论变体 = 预警红线，由构建期 stripper 兜底（见 §4）。

## 1 九个渲染域（唯一权威划分）

| 域 | 覆盖 | 目标 shader | pass 契约 | 变体上限 | 现状 |
|---|---|---|---|---|---|
| **D1 3D 不透明** | 建筑/道具/角色/招牌 | `Surface_T3`（PBR-stylized）/ `Surface_T2`（Lite）/ `Surface_T1`（Flat） | Forward + Shadow + Depth + Outline | 768 ×3 | Ground/Building/Character/Simple 四支同构（32–33 属性） |
| **D2 植被** | 树/草/灌木/花 | `Foliage`（风摆 + 踩踏 + 双面 + 描边） | Forward + Shadow + Depth | 256 | 仅 1 pass（**不投影、不进深度**） |
| **D3 地形** | 街区地表/大世界地形 | `Terrain`（splat 图集 + 4 层混合 + 质量档） | Forward + Shadow + Depth | 512 | 52 属性、仅 1 pass（**不投影**） |
| **D4 水体** | 河/湖/海/积水/水下 | `Water`（Gerstner 4 波 + 深度泡沫 + 色阶菲涅尔 + 平面反射 + 水下雾） | Forward + DepthOnly | 256 | 两支重复（Water 9.9KB + WaterSurface 18.6KB） |
| **D5 天空** | 天空盒/日月/星空/云 | `Sky`（渐变 + 日月 + 星 + 云 + 天气 tint） | Forward | 32 | 8 属性，无星/云变体 |
| **D6 粒子** | 雨/雪/雾/火花/烟 | `Particle`（Unlit + 软粒子 + 顶点色 + 溶解 + 扰动） | Forward（3 混合状态） | 64 | 19 属性，无软粒子/溶解 |
| **D7 2D** | Sprite / Tilemap / UI 特效 | `Sprite`（2D 光照可选 + 描边 + 调色）/ `SpriteUnlit` | Forward（Renderer2D） | 64 ×2 | **完全空白** |
| **D8 后处理** | 全屏卡通收口 | `Hidden/SiliconToon/Post` | 1 pass | 8 | 已建（色阶/冷暖/雾/色差/暗角/颗粒） |
| **D9 贴花** | 雨湿/脚印/焦痕 | 复用 URP Decal + 粒子 | — | — | 未接 |

**为什么不是 11 支**：现在 11 支里有 4 支（Ground/Building/Character/Simple）属性同构、2 支水体重复；
收敛到 9 域 10 支后，**关键词与变体预算才能被真正管住**，且每支只背自己域的成本。

## 2 每域的能力档（域内分叉，最多 3 档）

| 档 | 用途 | 保留 | 砍掉 | 指令预算 |
|---|---|---|---|---|
| **T3 PBR-stylized** | 主角/建筑/招牌（近景） | metallic/roughness + 色阶 GGX + 菲涅尔 + 法线 + AO + 发光 + 描边 | 视差/清漆 | ≤128 ALU |
| **T2 Lite** | 中型道具/远景建筑 | 色阶 Lambert + 法线 + 发光 | metallic/GGX/菲涅尔 | ≤80 |
| **T1 Flat** | 小物件/杂项 | 色阶 + 三色板 + 描边 | 法线/金属/AO | ≤40 |

关键：**三档共享同一套三色调色板与色阶函数**（`SiliconToonCore`），所以 Low 与 Ultra 看起来是一家人。

## 3 keyword 预算（每域硬上限）

| 域 | 允许的 shader_feature | 允许的 multi_compile（URP 必需） |
|---|---|---|
| D1 T3 | `_NORMALMAP` `_OCCLUSIONMAP` `_EMISSION` `_ALPHATEST_ON` `_RECEIVE_SHADOWS_OFF` | 主光阴影 4 / 附加灯 3 / 附加阴影 2 / 软阴影 5 / 雾 2 / 实例 2 |
| D1 T2 | `_NORMALMAP` `_EMISSION` `_ALPHATEST_ON` | 同上（去掉附加阴影） |
| D1 T1 | `_ALPHATEST_ON` `_EMISSION` | 主光阴影 4 / 雾 2 / 实例 2 |
| D2 植被 | `_DOUBLE_SIDED` `_WIND` `_INTERACT` | 主光阴影 4 / 附加灯 3 / 雾 2 / 实例 2 |
| D3 地形 | `_SPLAT_4` `_SPLAT_8` `_HEIGHT_BLEND` | 主光阴影 4 / 雾 2 / 实例 2 / 质量 2 |
| D4 水体 | `_PLANAR_REFLECTION` `_UNDERWATER` `_FOAM` | 主光阴影 4 / 附加灯 3 / 雾 2 / 实例 2 |
| D5 天空 | `_STARS` `_CLOUDS` `_MOON` | — |
| D6 粒子 | `_SOFT_PARTICLE` `_DISTORTION` `_VERTEX_COLOR` `_ALPHAPREMULTIPLY` | 雾 2 |
| D7 2D | `_OUTLINE` `_PIXEL_SNAP` `_LIT_2D` `_GLOW` | — |

纪律：**质量档只做 2 档（Low/High）**，不做 4 档 —— 4 档质量 × 每档 keyword 组合是变体爆炸主因。
四档画质（Low/Medium/High/Ultra）通过 URP asset 的 MSAA/阴影距离/后处理开关实现，**不动 shader 变体**。

## 4 变体治理（现状 → 目标）

| shader | 现状理论变体 | 目标 | 手段 |
|---|---|---|---|
| Ground | 23048 | <512 | 拆 T1/T2/T3；软阴影 5 档 → 2 档；去掉 `_ADDITIONAL_LIGHTS_VERTEX` / `_MAIN_LIGHT_SHADOWS_SCREEN` |
| Character | 5784 | <768 | 同上 + 蒙皮 keyword 只留 1 个 |
| Building | 1928 | <768 | 同上 |
| Simple | 482 | <256 | 只留主光阴影 + 雾 |
| 其余 | <64 | 不变 | — |

构建期 stripper 需扩到 6 条（现有 3 条）：
`_SHADOWS_SOFT_LOW/MEDIUM/HIGH`、`_ADDITIONAL_LIGHTS_VERTEX`、`_MAIN_LIGHT_SHADOWS_SCREEN`、
`_ADDITIONAL_LIGHT_SHADOWS`（T1/T2 不用）、`_RECEIVE_SHADOWS_OFF`（T3 不用）、`_LIGHT_LAYERS`。

## 5 性能预算（1440p60 = 16.6ms 总账）

| 域 | GPU 预算 | 内容 |
|---|---|---|
| D1 不透明 | 4–6 ms | SRP Batcher 命中，draw call ≤2500 |
| 阴影 | 2–3 ms | 2048 / 3 级联 / 距离 80m |
| D3 地形 | 1–1.5 ms | splat 4 层 + 单一图集材质（已合批到 2 draw call） |
| D4 水体 | 0.5–1 ms | Gerstner 4 波；平面反射 512 或关 |
| D5 天空 | ≤0.2 ms | 全屏 1 次 |
| D6 粒子 | 1–2 ms | 软粒子 + 单 buffer 合批 |
| D7 2D | ≤0.3 ms | 图集 + 无光照路径 |
| D8 后处理 | ≤0.5 ms | 单 pass 全屏（已实测 MAD 5.0–5.4 生效） |
| 余量 | 3–5 ms | 留给 UI / 物理 / GC |

预算冲突时的降级顺序（不可倒置）：先关**非必要后处理 pass** → 再降**植被密度/距离** → 再降**阴影距离/级联** → 最后才降 **renderScale**。

## 6 迁移路线（不破坏现有资产）

- **阶段 A（进行中）**：
  1. [x] 补 pass 契约：`Foliage` / `Simple` 已加 ShadowCaster + DepthOnly（**Terrain 待做**，它可能有顶点位移需同步）；
     契约闸新增 `pass.shadow:*` 5 条断言，缺 pass 即 FAIL。
  2. [ ] 合并双水体：`SiliconWaterSurface` 并入 `Water`，用 `_UNDERWATER` keyword 区分。
  3. [x] 从 0 建 2D 域：`SiliconToon/Sprite` 已落（SDF 描边 + 调色 + 发光 + 像素吸附 + alpha clip，16 变体）；
     `SpriteUnlit` 与独立 Renderer2D 资产待接（2D 光照必须先有 Renderer2D）。
  4. [ ] 变体上限收紧 + stripper 扩到 6 条。
- **阶段 B**：新建 `Surface_T1/T2/T3`，用 `SiToonMaterialMigrator` 按材质分批迁移（每批出 JSON 快照，可 rollback），旧 4 支标 `[Obsolete]`。
- **阶段 C（发布前）**：删除旧 shader 与非自研比对基线；跑一次全量 build 出变体实测。

## 7 每域验收判据（缺一不交付）

1. 编译：`ShaderUtil.ShaderHasError == false`（不信 batchmode 日志零 error）。
2. 契约：CBUFFER 跨 pass 逐字一致；pass 集合符合 §0 铁律 1；变体 ≤ §4 预算。
3. 视觉：同机位 off/on 对照 + 四相位（晨/昼/暮/夜）MAD 与亮度带内。
4. 性能：真机 1440p60 采样（headless 不计时，标 UNKNOWN 不编数）。
5. 2D 域额外：**必须独立 URP 2D Renderer asset**（3D 的 Universal Renderer 无法渲染 Sprite 光照，两者不能共用同一 asset）。

## 8 已知缺口（本轮盘点实测）

| 缺口 | 影响 | 优先级 |
|---|---|---|
| 2D 域为空（0 材质 / 无 Renderer2D） | 2D/Tilemap/UI 特效无法走卡通管线 | **P0 已建 shader；Renderer2D 待接** |
| Foliage / Simple / Terrain 无 Shadow+Depth pass | 不投影、软粒子/SSAO/雨湿失效 | P0 |
| 双水体重复 | 变体与维护双倍成本 | P1 |
| Ground 23048 变体 | 构建时间与显存 | P1 |
| target 2.5（GLES2 遗留） | 指令上限过低，限制 T3 表达 | P2 |
| 无 2D 光照 / Sprite 描边 | 2D 美术无法与 3D 统一 | P2 |

