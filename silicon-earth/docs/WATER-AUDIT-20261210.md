# 自研水体审计与 SW2 移植对照（2026-12-10）

> 触发：CEO「有个这么完整的对标资产包，移植都能干成这样？」
> 结论先说：**差距不在调色，在 4 项结构性缺失**——环境反射、SSR/平面反射的正确形态、
> 波浪距离衰减、贴图化泡沫。我此前在缺这些的前提下反复改颜色，方向就是错的。

## 一、SW2 的真实实现（读其源码得到，非猜测）

| 能力 | 实现位置 | 做法 |
|---|---|---|
| 环境反射 | \`Shaders/Libraries/Reflections.hlsl\` | \`GlossyEnvironmentReflection()\` 采样天空盒/反射探针——**水色亮度的主来源** |
| SSR | 同上 \`RaymarchSSR\` | 视图空间射线步进 + 深度比较，12 步、步长 0.75、厚度 1.0 |
| 平面反射 | 同上 + \`_PlanarReflection\` | 采样**屏幕 UV**，并与 **alpha 通道**做 lerp（RT 自带有效区遮罩） |
| 波浪 | \`Waves.hlsl\` | 5 段 Gerstner 打包成 float4 向量运算；**按相机距离 fade**；法线强度参数 \`_WaveNormalStr\` |
| 泡沫 | \`Foam.hlsl\` | **贴图**双 UV 滚动 + 斜坡泡沫（垂直拉伸）+ gamma 校正 |
| 色散/位移 | \`Displacement.hlsl\` | 位移量乘 mask 与距离 |
| 形态 | \`WaterMesh.cs / WaterGrid.cs\` | 专用水网格与网格跟随 |

## 二、自研现状逐项对照

| 能力 | 自研状态 | 证据 | 判定 |
|---|---|---|---|
| 环境反射 | **无** | \`SiliconWaterSurface.shader\` 全文件无 \`GlossyEnvironmentReflection\`/\`SampleReflectionProbes\` | **P0 缺失**（SW2 亮度主因） |
| 平面反射 | 有，但形态错 | \`SiPlanarReflection.cs\`：独立 RT + VP 重投影；无 alpha 遮罩 | **P0 错设**：SW2 是"屏幕 UV + alpha 遮罩"，我做成"独立相机 + VP 重投影"，两套混用必错位 |
| SSR | 无 | — | P1 缺失（可后置） |
| 波浪距离衰减 | 本轮新增 | 新增 \`waveFade\`（25→90m） | 已补 |
| 波浪法线强度参数 | 无独立参数 | 法线由 Gerstner 解析式直接给 | P2 |
| 泡沫 | 程序化噪声 | \`SurfNoise\` 双层 | P1：缺双 UV 滚动贴图与斜坡泡沫；本轮补了顺流平移 |
| 深/浅色阶 | 有 | \`SiWaterDepthColor\` 两段 smoothstep | 可用 |
| 折射 | 有 | 法线偏移 + 前景软拒绝 | 可用（本轮去掉正交禁用） |
| SSS / 冠泡 / 逆光 | 有 | 手写近似 | 可用 |
| 水下联动 | **水面未消费** | \`_SiUnderwater*\` 仅 \`SiliconToon_Terrain.shader\` 用 | 本轮已补水面 tint（P1 收口） |
| 两个水面 shader 并存 | \`SiliconToon/Water\` + \`WaterSurface\` | 旧 shader 仍被 7 个 Editor 工具引用 | P1 维护风险 |
| 死参数 | \`_SiSurfRoughness\`/\`_SiSurfFoamBands\` 声明未用 | 出现次数=2（仅 Properties+CBUFFER） | 本轮已删 |

## 三、P0/P1/P2 清单

**P0（不改就对不上 SW2）**
1. 补环境反射：\`reflect(-V,N)\` → \`GlossyEnvironmentReflection\`，按 fres 与距离混合（本轮已加代码，观感待验）。
2. 平面反射二选一：要么按 SW2 的"屏幕 UV + alpha 遮罩"重做 RendererFeature，要么彻底关掉只留环境反射。**不能像现在这样混用**。

**P1**
3. 泡沫贴图化：烘一张 512² 噪声/泡沫图（自研生成，不用 SW2 的图），双 UV 滚动 + 斜坡拉伸。
4. 统一两个水面 shader：\`SiliconToon/Water\` 降级为"工具/回归用"，注释标注，或合并。
5. 波法线强度参数化，供美术压/放波纹。
6. 透明队列排序：\`ZWrite Off\` + 多水面层时按距离排序不稳定，需 \`Queue\` 分级。

**P2**
7. 性能：细节法线每像素 2 次梯度 ≈ 10 次 value-noise（40 次 sin），移动端应换小噪声贴图。
8. \`SiPlanarReflection\` 的 \`textureSize\` 改动不生效（Setup 只在 OnEnable）。
9. 折射 UV 的 \`_CameraOpaqueTexture\` 平台翻转未处理。
10. 水面 alpha 未随深度变化（浅水应更透明）。

## 四、本轮已改（可回滚，逐条有据）

1. 掠射菲涅尔 \`fres*0.75\` → \`fres*0.30\`（灰白主因）。
2. 细节法线系数 \`0.25\` → \`0.9\`（大水面无波纹）。
3. 反射改常驻路径（去 keyword）；镜面相机补 \`aspect\`/\`ResetProjectionMatrix\`。
4. 倒影自排除改为「排除自身层 ∩ 具名层」（原来写死 4/5）。
5. 泡沫顺流平移（原来钉死）。
6. 水面消费 \`_SiUnderwater*\`（水下抬头不再天空蓝）。
7. 删死参数 \`_SiSurfRoughness\`/\`_SiSurfFoamBands\`。
8. 新增波浪距离衰减 \`waveFade\`。
9. **勘正一次自己的错误**：把 \`surfaceLinear\` 改成 \`LinearEyeDepth(clip.zw)\` 是错的（depthDiff 归零、泡沫铺满整片水），已撤回并留注释。

## 五、复现

\`\`\`
# 对拍（复制 SW2 示例 → 换自研材质 → 同机位各一张）
Tuanjie.exe -batchmode -executeMethod SiWaterCompare.Run -projectPath silicon-earth/engine -logFile Logs\water-compare.log -quit
# 自建湖景 + 5 机位
Tuanjie.exe -batchmode -executeMethod SiWaterShowcaseBuilder.Run ...
Tuanjie.exe -batchmode -executeMethod SiWaterShowcaseShots.Run ...
\`\`\`
产物：\`Assets/SiliconToon/Showcase/Water/compare_sw2.png\`、\`compare_si.png\`、\`compare_refl.png\`

## 六、下一步顺序（不再跳步）

1. 平面反射按 SW2 形态重做（屏幕 UV + alpha 遮罩），或先关掉——**先把环境反射这一项验到肉眼可见**。
2. 泡沫贴图化（自研烘图）。
3. 统一 shader，删旧路径。
4. 逐张 compare 图验收，直到自研版在"天光反射 / 近岸过渡 / 波峰高光"三项不输。
