# 硅基世界 · PC Steam 最终版（2026-12-08）

> 目标：PC Steam 首发；基准 = Steam 2026-11 最常见配置（1080p / RTX 3060·4060 / 16GB / 6–8 核）。
> 原则：默认原生分辨率 + High；档位与分辨率解耦；Ultra 为 4K 像素量准备，不硬绑 4K。

## 1. 最终四档矩阵

| 档 | 目标机器 | 分辨率 | MSAA | 主光阴影 | 阴影距离 | 级联 | 额外光 | 软阴影 | HDR |
|---|---|---|---:|---:|---:|---:|---:|---|---|
| Low | GTX 1650 / Iris Xe / 核显 | 1080p | 关 | 1024 | 45m | 2 | 4 | 关 | 开 |
| Medium | RTX 3050 / 2060 / GTX 1660 | 1080p | 2x | 2048 | 80m | 3 | 6 | 开 | 开 |
| High（默认） | RTX 3060 / 4060 / 3060 Ti | 原生（1080p/1440p） | 2x | 2048 | 120m | 4 | 8 | 开 | 开 |
| Ultra | RTX 4070 Ti / 4080 / 5070+ | 原生（最高 4K） | 关 | 2048 | 150m | 4 | 8 | 开 | 开 |

Steam Deck：1280×800 / 30–40fps / Medium / 1% low ≥25；优先 renderScale 1.0 或 FSR 0.85。

## 2. 已落地文件

1. ProjectSettings：ColorSpace=Linear、defaultIsNativeResolution=1、1920×1080、FullScreenWindow。
2. QualitySettings：m_CurrentQuality=3、Standalone=3；六档全部绑定 URP 管线。
3. URP asset（VoxelForgeURP）：MSAA=2、主光阴影=2048、阴影距离=120、HDR=开、ColorGrading=HDR。
4. Assets/Scripts/Quality/PCQualityAutoSelect.cs：型号优先分档、四档参数、无自动切分辨率。
5. Assets/Scripts/Quality/PCQualityMenu.cs：F1–F4 调试切换（仅 Development Build）。
6. Assets/Scripts/CameraRig/TopDownCameraRig.cs：三档俯视、默认保纵向、clampHorizontal 可选。
7. Assets/Scripts/UI/UIScaleAdapter.cs：4K/16:10/21:9/32:9 UI 适配。
8. Assets/Editor/PCQualityPresetBuilder.cs：生成 PC_Low/Medium/High/Ultra 四个 URP 变体并绑定六档。
9. Assets/Editor/PCProjectSettingsApplier.cs：菜单应用 Linear/原生/后台/可调窗口；AutoKey v2 会在下次编辑器重载自动应用非 ColorSpace 项。
10. 文档：subsidiaries/cph4/tools/performance-baseline-20261208.md、subsidiaries/cph4/tools/pc-quality-presets-20261208.md、subsidiaries/cph4/tools/silicon-world-style-gap-20261208.md。
11. 技能：steam-ship、pc-performance-baseline；ship-ops 已加指针。

## 3. 一键应用（重开/切窗口后）

1. 菜单 `subsidiaries/cph4/tools/PC Quality/Apply Project Settings`：写 Linear + 1920×1080 原生 + runInBackground + resizable + FullScreenWindow。
2. 菜单 `subsidiaries/cph4/tools/PC Quality/Build Presets`：复制 4 个 URP 变体并绑定六档；不跑这步，Low/Medium 仍付 4096/8 灯/软阴影。
3. 进 Play 看控制台 `[PCQuality] GPU=... VRAM=... Screen=... Tier=...`。

## 4. 验收判据

1. 1080p / 1440p / 4K / 21:9 / 32:9 各一张构图截图，UI 不溢出。
2. 60fps 档：平均 ≥60、1% low ≥50、>33ms 卡顿 ≤3 次；GC 每帧 0B。
3. 30 分钟 soak：内存/显存不持续增长。
4. 切档不闪退、不丢设置；PlayerPrefs 覆盖生效。

## 5. 已完成（1/3/4）

1. 显示设置页 + 首启检测：Assets/Scripts/Settings/DisplaySettings.cs（F10/Esc 打开，分辨率/模式/VSync/帧率上限/15s 回滚/首启推荐）。
2. DX11 定型 + 正式产品名：PCProjectSettingsApplier 设 Direct3D11、FluxGroup/SiliconEarth。
3. AI 披露与商店配置：subsidiaries/cph4/docs/STEAM-AI-DISCLOSURE.md、subsidiaries/cph4/docs/STEAM-STORE-CONFIG.md。
4. 阴影按相机档：TopDownCameraRig 的 shadowDistanceByFraming = 250/150/60m；L0 远景用烘焙 AO 补（overviewBakedAO 提示）。

## 6. 仍待办

1. Steamworks 集成（App ID 到手后）。
2. 商店最低/推荐配置需实机实测反推（GTX 1650/3060 帧率）。
3. 运行时改 URP 参数首次切档可能卡 1–2 帧；只在启动/设置确认时切。

## 6. 回读证据

- ProjectSettings：m_ActiveColorSpace=1、defaultIsNativeResolution=1、1920×1080。
- QualitySettings：m_CurrentQuality=3、Standalone=3。
- URP asset：m_MSAA=2、m_MainLightShadowmapResolution=2048、m_ShadowDistance=120、m_ColorGradingMode=1。
- 脚本：无 CS1xxx（Roslyn /nostdlib 语法检查）。
