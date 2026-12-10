# 硅基世界 PC 性能基线（2026-12-08）

> 依据：Steam 硬件调查 2026-11 官方页（抓取 2026-12-08）。
> 原则：以 Steam 最常见配置为基准，而不是以最高配为基准。

## 0. 结论

基准机 = 1920×1080（原生）+ RTX 3060 / RTX 4060 + 16GB + 6–8 核 CPU。
默认画质档 = **High**（QualitySettings 索引 3），不是 Ultra。
Ultra 是为 4K 像素量准备的档位，默认不占位；1080p 也能选（性能更宽裕）。

## 1. Steam 2026-11 最常见配置

### 分辨率
| 分辨率 | 占比 |
|---|---:|
| 1920×1080 | 49.92% |
| 2560×1440 | 22.25% |
| 2560×1600 | 5.37% |
| 3840×2160 | 5.11% |
| 3440×1440 | 3.27% |

### 显卡（Top 型号）
| GPU | 占比 | 归档 |
|---|---:|---|
| RTX 5070 | 3.68% | Ultra |
| RTX 3060 | 3.57% | High |
| RTX 4060 Laptop | 3.41% | High |
| RTX 4060 | 3.25% | High |
| RTX 3050 | 3.07% | Medium |
| RTX 5060 | 3.01% | High |
| RTX 5060 Ti | 2.58% | High |
| GTX 1650 | 2.29% | Low |
| RTX 4060 Ti | 2.09% | High |
| RTX 3060 Ti | 2.00% | High |
| RTX 3070 | 1.88% | High |
| RTX 4070 | 1.60% | High |
| Iris Xe | 1.72% | Low |
| RX 9070 XT | 1.57% | Ultra |
| RTX 2060 | 1.52% | Medium |

### 内存 / CPU
- 16GB 41.39%，32GB 37.38%。
- 6 核 27.13%，8 核 29.00%。

## 2. 性能目标矩阵

| 档 | 分辨率 | 帧率目标 | GPU 代表 | 1% low 下限 |
|---|---|---|---|---:|
| Low | 1080p | 30–60 | GTX 1650 / Iris Xe | ≥25 |
| Medium | 1080p | 60 | RTX 3050 / 2060 / GTX 1660 | ≥50 |
| High（默认） | 原生（1080p/1440p） | 60 | RTX 3060 / 4060 / 3060 Ti | ≥50 |
| Ultra | 原生（最高 4K） | 60 | RTX 4070 Ti / 4080 / 5070 | ≥50 |

Steam Deck：1280×800 / 30–40fps / Medium 档 / 1% low ≥25。

## 3. 帧时间预算

- 60fps = 16.67ms；1% low ≥50fps = 单帧 ≤20ms。
- 30fps = 33.3ms。

| 场景 | CPU 主线程 | GPU | 余量 |
|---|---:|---:|---:|
| 1080p High | ≤8ms | ≤13ms | ≥3ms |
| 1440p High | ≤8ms | ≤14ms | ≥2ms |
| 4K Ultra | ≤8ms | ≤15ms | ≥1.5ms |
| 1080p Low（30fps） | ≤16ms | ≤28ms | ≥5ms |

## 4. 内存 / 显存预算

- 16GB 系统：游戏进程 ≤6GB。
- 8GB 显存：RenderTexture + 纹理 ≤5.5GB。
- 12GB 显存：≤8GB。
- 纹理流送预算：512MB–1GB；当前 QualitySettings 六档 streamingMipmapsActive 全为 0，需开启后才成立。

## 5. Draw call / 三角形（初始预算，待实测校准）

| 场景规模 | Draw calls | 三角形 |
|---|---:|---:|
| 小城（512m，首期） | ≤2500 | ≤2.5M |
| 中城（1km） | ≤3500 | ≤3.5M |
| 大城（2km+） | ≤5000 | ≤5M |

注：DC 与输出分辨率无关；分辨率只影响像素/带宽成本。4K 的真正瓶颈是 GB/s，带宽预算需单列并实测。

注：以上为俯视城市的初始预算，必须用实机 Profiler 校准；不以未实测数字充当结论。

## 6. QA 验收判据

1. 固定机位跑 60 秒，FrameTimingManager 记录：平均 ≥60fps，1% low ≥50fps，>33ms 卡顿 ≤3 次。
2. GC：每帧 0B，无 >5ms 的 GC spike。
3. 30 分钟 soak：内存/显存不持续增长。
4. 1080p / 1440p / 4K / 21:9 / 32:9 各一张构图截图，UI 不溢出。

## 7. 分档落地与限制（团结 URP 14.2-t1 实测）

1. 默认 URP 资产 = High 档：主光阴影 4096、阴影距离 120m、软阴影开、额外光 8/物件、MSAA 4x。
2. 运行时可直接改：MSAA、RenderScale、阴影距离、级联数、HDR、调色模式。
3. 资产级只读（运行时改不了）：主光阴影分辨率、额外光/物件上限、软阴影开关。
   这三项必须用 Editor 菜单 subsidiaries/cph4/tools/PC Quality/Build Presets 生成 Low/Medium/Ultra 资产变体并绑定 QualitySettings。
4. 自动选档：按 GPU 型号表优先、显存兜底；RTX 3060/4060 → High；4K 屏且非旗舰卡降一档。
5. 玩家覆盖：PlayerPrefs["pc_quality_override"]（0=Low,1=Medium,2=High,3=Ultra）；F1–F4 调试切换。
