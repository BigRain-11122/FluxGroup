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

## 五、分块 + halo 求值（job 39，2026-12-09，提交 `e2c7e5e`）

背景：图原来只在 257²（4m/样本）整场求值，splat 图集却是 2048²（0.5m/px）→ 路面/路缘边界是 4m 糊边。
做法：splat 三通道走 2048² 切 4×4 + 自动 halo，几何仍 257²。

### 分块与整场【逐位】一致的三个必要条件
1. `SiField` 带 `OriginIndexX/Z + GlobalRes + 显式 Cell`；`Sample` **先按全图 clamp 再整数平移**到局部索引。
2. 世界坐标一律 `(gx0 + x) * cell` 计算（与整场的 `x*cell` 走同一条浮点路径）。
3. 块边按图边界截断（块边 = 图边），否则边界块会算出"图外真值"，与整场的 clamp 行为对不上。
只做到"近似相等"的话，哈希闸（TILE-EQ）过不了。

### halo 与全局算子
- `halo = ceil(max采样偏移 / cell) + 2`；Warp 的固定偏移 31.7m 是历史写法，**必须计入**；splat 三通道无邻居采样 → halo=2。
- 侵蚀/河网（D8 汇流）是全局量，**不能分块**：分块模式按 coarse（257² 整场）双线性取样。
- Blur 半径有界，halo ≥ 半径即可分块。

### 两处只有机检能抓的错（都已修）
1. **最后一块必须吃到 `res-1`**：写成 `min(w, res-x0)` 会让全图最后一行一列根本不写回（留着 0），
   生产 2048² 同样漏最后 4 行 4 列（图集边缘黑边）。**接缝判据抓不到**——它只比相邻块重叠带，
   漏写区不在重叠带里；只有「分块 == 整场逐位」能抓（实测 maxDiff=1E+00）。修法：`tx==tiles-1 ? res-x0 : w`。
2. **`EvaluateTile` 的网格边长必须按 `max(w,h)`**：原来 `s = min(res, w+2*halo)`，而网格是 `s×s` 双向共用；
   最后一行块 `h > w`（2048²/4×4 时 515 > 511）时 z 向内部区超出网格 → 写回 `Array.Copy` 源越界
   （`System.ArgumentException: length`）。513² 之所以侥幸不崩，是因为 `res-s < z0` 触发了高位夹紧、网格恰好锚到图尾。
   独立复算 13125 种块配置（res 257–4096 × tiles 1–16 × halo 0–40）：新公式 **0 违例**，旧公式 **160 处越界**。

### 判据组合纪律
分块类验收必须**同时**有「接缝」和「与整场逐位相等」两条，只有接缝会漏掉漏写/错位；
新断言必须配负控（TILE-SEAM-NEG：halo=1 远小于所需 18 时重叠带必须出现差异，实测 maxRatio≈0.29）；
生产接线必须机检（SPLAT-HIRES：逐像素独立重算比对 + 要求与 257² 版本有差异，否则"忘了接线"也会绿）。

### 实测数字（2026-12-09，GATE_EXIT=0，27/27，error CS=0）
TILE-SEAM res=2048 tiles=4x4 halo=2 maxDiff=0 ms=436；TILE-EQ res=513 halo=18 whole==tiled=`0B7F0205F68982E0`
maxDiff=0（wholeMs=362 / tiledMs=90）；TILE-DET par==ser；TILE-SEAM-NEG halo=1 need=18 maxRatio=2.915E-01；
SPLAT-HIRES block=(5,5) px=16384 mismatch=0 diffVsLo=9.306E+05。

### 闸门取证
`Start-Process -Wait -PassThru -NoNewWindow` 读 `$p.ExitCode`（`&` 直调拿不到退出码）。
单实例守卫必须按工程路径过滤：`Get-CimInstance Win32_Process -Filter "Name='Tuanjie.exe'" | Where-Object { $_.CommandLine -match 'silicon-earth' }`
（本机同时跑着别的工程编辑器 + AssetImportWorker + Cowork hub，按进程名判占用会误拦）。
**闸门红先看 `error CS` 的归属**：本轮一次 exit=1 是别的线在飞的未跟踪文件 `Assets/UGC/UgcStreetLayout.cs`
（类名 `Plan` 与静态方法 `Plan` 重名 → CS0102）导致整工程编译失败、`-executeMethod` 根本没执行——与自己的改动无关。
不替别人改在飞文件（临时挪走再还原会覆盖对方新版本）；正确做法是等对方修好再重跑。
