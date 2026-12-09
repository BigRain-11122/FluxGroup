# 硅基世界：地形并行底座 + 程序化天空（2026-12-09 判例）

## 一、假并行（最贵的坑）
现象：代码写成 `SiParallel.For(0, vside=33, ...)`、`For(0, SplatRes=128, ...)`，
看着是并行的，实际全部走串行分支 —— 因为关卡阈值 `MinItemsToParallelize=256` 按**行数**判定，33/128 都 < 256。
判据：32 逻辑核时 CPU 占用长期只有 1 核在跑、提速比≈1.0。
正法：二维遍历用 `SiParallel.For2D(width,height)`，阈值按 `width*height` 判（顶点 33×33=1089、splat 128×128=16384 才真并行）。

实测（本机 32 逻辑核，maxDeg=16）：
- 25 块地形纯计算：串行 817ms → 并行 67ms = **12.19×**（首测 10.33×）。
- 确定性闸：并行输出哈希 == 串行输出哈希 == `01585ECB92AD2391`，两次独立进程一致。
- 3×3 块落盘 9/9，wall 10.6s（绝大部分是 AssetDatabase 导入，不是计算）。

## 二、分层纪律（写死）
1. 纯数据计算层（可并行）：SiWorldGen / SiHeightField / SiTerrainBlockData。零 Unity 资产 API。
2. 主线程提交层：Mesh / Texture2D / Material / GameObject / AssetDatabase / Physics。
3. 帧预算层：运行时生成的提交分帧摊薄。
铁律：方向只有 1→2→3；跨层回跳会同时坏确定性与主线程安全。

## 三、程序化天空（CEO 硬令）
CEO 原话：「我的天空是程序化物理风格化的天空 不走什么SKY map！」
- 禁：skybox 贴图、cubemap、任何 `Sample/Texture2D/sampler/_MainTex`。证据：该着色器采样命中数 = 0。
- 允许且必须：方向与时钟驱动的三段渐变（天顶/地平线/地面）+ 程序化日盘与光晕 + 方向 hash 星点 + 三层 value-noise 云；只吃全局标量/颜色。
- 载体：`SiliconToon/Sky` 是**穹顶**着色器（用模型空间方向 `normalize(positionOS)`），需要一个球壳承载；壳上不贴图。URP 的 Skybox pass 不接受我们的 LightMode，所以不能只挂 RenderSettings.skybox。

### 天空三个实锚坑
1. **探针用 SolidColor 清屏 → 自研天空从未参与渲染**：所有截图天空都是纯色填充，24h 天空等于白做。判据：图里没有渐变/星点/日盘就是没接上。
2. **太阳方向符号**：天空要的是"指向太阳"的方向，而 `light.forward` 是光线传播方向（向下）；直接传会让日盘永远在地平线下。必须传 `-light.forward`。
3. **夜间三重压暗**：太阳 0.10 × 环境光 0.08 × CPU 调色 0.26 ≈ 全黑。正法：太阳 0.22、`_SW_AmbientMin` 0.20（对齐运行时 `Lerp(0.22,0.06,daylight)` 的夜底）、调色 0.55，再加 0.018 黑位抬升。
   附带纪律：**出图探针不得比游戏更暗或更亮**，否则图是假证据。

## 四、坐标与文件
- `Assets/Scripts/World/SiParallel.cs`（并行底座）、`SiTerrainBlockData.cs`（纯数据+FNV 哈希）、`SiWorldGen.cs`（确定性种子/高度场）
- `Assets/Editor/SiTerrainBlockGenerator.cs`（提交层 + `DeterminismCheck` 自检）
- `Assets/Editor/SiFullDistrictShot.cs`（17 张全景探针：天空穹顶、昼夜、天气）
- 架构基线文档：`Tools/closure-reports/MULTITHREAD-ARCH-20261209.md`
- 提交：`ee884f84a`（多线程底座+9 块）、`19f6f3c27`（SiWorldGen）、`4d8e254ff`（天空+夜景）
