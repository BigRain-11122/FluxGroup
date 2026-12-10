# PC / 4K 画质预设矩阵（2026-12-08）

> 数据来源：Steam 硬件调查官方页（2026-11 快照，抓取时间 2026-12-08）。
> 目标：4K 级最高档 + 常见显示器比例 + 俯视角；按机器配置分档。

## 1. 调研数据（Steam 2026-11）

### 主显示器分辨率
| 分辨率 | 占比 |
|---|---:|
| 1920×1080 | 49.92% |
| 2560×1440 | 22.25% |
| 2560×1600 | 5.37% |
| 3840×2160（4K） | 5.11% |
| 3440×1440（21:9） | 3.27% |
| 1920×1200 | 3.05% |
| 1366×768 | 2.15% |
| 5120×1440（32:9） | 0.42% |
| 其他 | 3.29% |

### 比例汇总
| 比例 | 估算占比 | 适配策略 |
|---|---:|---|
| 16:9 | ≈80% | 基准 |
| 16:10 | ≈10% | 纵向多 11%，UI 安全区 |
| 21:9 | ≈4% | 横向多 33%，俯视保纵向、多看到两侧 |
| 32:9 | ≈0.4% | 横向多 78%，限制最大横向 FOV，UI 居中 |

### 显卡分布（Top）
RTX 5070 3.68%、RTX 3060 3.57%、RTX 4060 Laptop 3.41%、RTX 4060 3.25%、RTX 3050 3.07%、RTX 5060 3.01%、RTX 5060 Ti 2.58%、GTX 1650 2.29%、RTX 4060 Ti 2.09%、RTX 3060 Ti 2.00%、RTX 3070 1.88%、RTX 4070 1.60%、Iris Xe 1.72%、RX 9070 XT 1.57%、RTX 2060 1.52%。

内存：16GB 41.39%、32GB 37.38%。

## 2. 预设矩阵

| 档位 | 目标机器 | 目标分辨率 | RenderScale | MSAA | 主光阴影 | 阴影距离 | 级联 | 额外光/物件 | 软阴影 | HDR | 后处理 |
|---|---|---|---:|---:|---:|---:|---:|---:|---|---|---|
| Low | GTX 1650 / Iris Xe / 核显 | 1080p | 0.8 | 关 | 1024 | 45m | 2 | 4 | 关 | 开 | Bloom + ToneMap + Color |
| Medium | RTX 3050 / 2060 / GTX 1660 | 1080p | 1.0 | 2x | 2048 | 80m | 3 | 6 | 开 | 开 | + Vignette |
| High | RTX 3060 / 4060 / 3060 Ti | 原生（1080p/1440p） | 1.0 | 2x | 2048 | 120m | 4 | 8 | 开 | 开 | 全开（含 DoF） |
| Ultra | RTX 4070 / 5070 / 4060 Ti+ | 原生（最高 4K） | 1.0 | 关 | 2048 | 150m | 4 | 8 | 开 | 开 | 全开 + 高质量 Bloom |
| Steam Deck | 1280×800 | 0.8 | 关 | 1024 | 40m | 2 | 4 | 关 | 开 | 精简 |

说明：
1. 4K 档 MSAA 关闭或最多 2x：4K 像素量是 1080p 的 4 倍，4x MSAA 带宽成本过高；优先 renderScale 0.67–0.75 + FSR，不切显示分辨率。
2. 1080p 档可以用 4x MSAA（High/Medium 按上表）。
3. 阴影距离按档位，4 级联只在高档启用。
4. HDR 全档开启（成本低，Bloom/调色质量收益大）。

## 3. 俯视角相机

沿用 City3D 判据（lowpoly-city-3d 技能 §三）：

| 档 | 俯角 | 高度 | 用途 |
|---|---:|---:|---|
| L0 总览 | 50° | 320m | 全城 |
| L1 区景 | 55° | 110m | 街区 |
| L2 实体 | 60° | 24m | 角色/交互 |

- FOV 45°（透视俯视），默认锁北向。
- 正交备选：仅用于 2D 拼贴场景，3D 城市用透视。
- 超宽屏：保纵向（垂直 FOV 不变，多看到两侧）；32:9 限制最大水平 FOV，避免看到地图边缘。

## 4. UI 适配

- CanvasScaler：ScaleWithScreenSize，参考 1920×1080。
- aspect > 2.1（21:9/32:9）：matchWidthOrHeight = 1（保高度）。
- aspect < 1.6（16:10 纵向/窄屏）：matchWidthOrHeight = 0（保宽度）。
- 其余：0.5。
- 4K：图标/九宫格用 2x 资源；字体用 SDF，避免 4K 发虚。
- 安全区：Screen.safeArea 适配。

## 5. 落地件

1. Assets/Editor/PCQualityPresetBuilder.cs：菜单 subsidiaries/cph4/tools/PC Quality/Build Presets，复制 4 个 URP asset 变体并绑定 QualitySettings。
2. Assets/Scripts/Quality/PCQualityAutoSelect.cs：按显存/GPU 自动选档，玩家可用 PlayerPrefs 覆盖。
3. Assets/Scripts/CameraRig/TopDownCameraRig.cs：俯视三档 + 超宽适配。
4. Assets/Scripts/UI/UIScaleAdapter.cs：4K/比例 UI 适配。

## 6. 验证清单

1. 重开团结工程后，菜单执行一次 Build Presets。
2. Quality 窗口确认 6 档分别绑定 PC_Low / PC_Medium / PC_High / PC_Ultra。
3. 1080p、1440p、4K、21:9、32:9 各截一张，确认构图不裁切、UI 不溢出。
4. 用 SystemInfo.graphicsDeviceName 打印实际选档结果。

## 7. 已完成落地（2026-12-08）

1. QualitySettings 六档全部绑定同一 URP 管线（guid c7269aa6e4e109840a78b97d2924c676），不再有档位无管线。
2. 运行时方案：PCQualityAutoSelect 在 BeforeSceneLoad 按 GPU 型号优先、显存兜底选四档，应用运行时能改的 URP 参数（MSAA、RenderScale、阴影距离、级联、HDR 调色）；主光阴影分辨率、额外光上限、软阴影开关走分档 URP asset。
3. 自动选档规则：GPU 型号表优先（3060/4060=High、3050/2060=Medium、1650/核显=Low、4070Ti/5070+=Ultra）；Steam Deck=Vangogh/设备名→Medium；4K 屏且非旗舰卡降一档；显存仅兜底。
4. 玩家覆盖：PlayerPrefs["pc_quality_override"]（0=Low,1=Medium,2=High,3=Ultra）；PCQualityMenu 提供 F1-F4 调试切换（仅 Development Build）。
5. 俯视相机与 UI 适配脚本已写入：TopDownCameraRig（三档 + 超宽 FOV 限制）、UIScaleAdapter（16:9/16:10/21:9/32:9）。

## 8. 接线（重开工程后）

1. Main Camera 挂 TopDownCameraRig，按场景设 framing = Overview / District / Entity。
2. Canvas 挂 UIScaleAdapter（需已有 CanvasScaler）。
3. 任意常驻 GameObject 挂 PCQualityMenu（可选，仅调试）。
4. 进 Play 看控制台 [PCQuality] 行，确认 GPU/VRAM/Screen/Tier。
5. 4K、1440p、1080p、21:9、32:9 各截一张，确认构图与 UI。
