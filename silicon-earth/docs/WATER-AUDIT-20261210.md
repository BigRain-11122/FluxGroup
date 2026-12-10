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

## 七、对拍过程中的六个实测发现（2026-12-10 追加）

1. **对标默认不开平面反射**：\`StylizedWater2_Desktop.mat\` 的 \`_PlanarReflectionsEnabled: 0\`。
   我此前死磕的整条平面反射路线，参考图根本没用——已按「抄」关掉。
2. **白斑不是泡沫也不是冠泡**：泡沫宽度压到 0.02 仍在 → 根因是**低频程序化法线**把天空反射切块。
   法线频率 0.35/0.9 → 1.6/4.0，单层强度 0.9 → 0.32。
3. **冠泡逻辑本身是错的**：原实现用「波峰遮罩」限制高光，小振幅下切出成片白斑；对标没有这个做法，已改纯法线 Blinn。
4. **地平线权重不能自己拍**：我把 \`_HorizonColor.a=0.15\` 改成 0.42，整片海被刷成灰青；已回 0.15。
5. **透光不能直接抄 1.0**：对标 \`_TranslucencyStrength=1\` 会乘曲率遮罩，我方无遮罩 → 整片发白；取 0.22 等效。
6. **场景带颜色分级（关键）**：水面强制输出纯 \`(0,0,1)\` 蓝，渲出来是**紫蓝** → demo 的 Volume 在染色。
   之前「怎么调都灰白」有一部分是在和这套 grade 打架；步骤③取色必须在 grade 之后比对。

## 八、下一步（步骤②收尾）

1. 关后处理做一次裸渲染对拍，先确认材质颜色本身对；再开 grade 复核。
2. 泡沫按对标结构重做：\`smoothstep(foamMask, foamMask+1, foamTex)\` + 自研烘图、双 UV 滚动、斜坡拉伸。
3. 复读 \`ForwardPass\` 雾/边缘衰减段（\`_EdgeFade 18.7\`），补水面边缘淡出。
4. 以上「像」了才进步骤③。

## 九、夜班进度（20 分钟节拍，自动追加）

| 时间 | 任务 | 结果 | 下一步 |
|---|---|---|---|
| 20:57 | W1 白水根因 | **已定位并修复**：不是材质绑定，是泡沫公式——深海 shore→0 时 smoothstep(0,0.35,noise) 仍对半屏出白，整片被泡沫盖住。改为 foamGate=saturate(shore*2) 只在浅水出沫 | 观察岸线泡沫是否过强 |
| 21:05 | W2 首轮量化 | 裸渲染均值 SW2=57,125,166 vs 自研=85,126,150（Δ +28R / +1G / −16B）；红偏高来自 horizon 色带权重 0.15 | 下调 horizon 权重、压红提蓝，目标单通道 ≤10 |
| 21:10 | 附：渲染器普查 | SI 场景 345 个渲染器，只有 1 个用 SiliconToon/WaterSimple（obj=StylizedWater2, layer 4），**无白色覆盖层** | — || 21:20 | W2 二轮 | horizon 权重 0.08→0.05、色 (0.42,0.74,0.98)、base 补蓝 → SW2=57,125,166 vs 自研=68,118,163，Δ 10/−7/−3，全部 ≤10 **达标** | 进 W3（深度 pass） |
| 21:45 | W3 深度 pass | **实测结论：水面不应写深度纹理**。探针 sceneEye≈98.8m > surfaceEye≈83.1m，说明深度纹理里是水面后的海底、深度差=水厚（泡沫/折射需要的正是它）。补的 DepthOnly 在 URP 透明队列下不进深度预通道，画面 Δ 未变（仍 10/−7/−3） | 进 W4 |
| 21:58 | W4 泡沫结构 | 按 SW2 Foam.hlsl 重写：主/次双 UV 独立滚动 + 斜坡项 + smoothstep(foamMask, +1, tex)；实测全图近白像素 **0/12825**（无成片白斑），岸线泡沫可见；均值 Δ 仍 10/−7/−3 | 进 W5 边缘淡出 |
| 22:40 | W5 边缘淡出 | 已实现：按网格 UV 到边界距离淡出 alpha（改用 UV 而非世界尺寸，避免依赖 mesh bounds）。验证受阻：compare 机位在水面内部，画面看不到水面网格边界，无法判定「边缘无直线切口」 | 下轮加一个能拍到水面外缘的机位再验收 |
| 22:52 | W5 二次尝试 | 加了「边缘机位」（相机拉到水面外侧俯拍）。执行时 ShotEdge 内抛异常（log 指向 SiWaterCompare.cs:253 附近），边缘图未产出 → 仍未验收 | 下轮先修 ShotEdge（相机/材质引用），再判边缘 |
| 23:15 | W5 工具侧根因 | **worktree 的 git checkout --detach 在工程写脏后静默失败**（被 ProjectSettings/ShaderGraphSettings.asset 卡住），三轮都停在旧提交 2d150c4 上跑 → 全部「没效果」。改用 reset --hard 后正确落到目标提交 | 已入操作规范 |
| 23:18 | W5 验证仍受阻 | 落到 53e444b 后编译失败，错误来自其它线已提交文件：SiWorldAtmosphere.cs(SiWeatherFxBus/SiWeatherFrame 缺失)、SiStreetCornerBuilder.cs(CS1503)。按纪律不动别人代码，W5 验收暂停 | 等主树编译恢复后重跑边缘机位 |
