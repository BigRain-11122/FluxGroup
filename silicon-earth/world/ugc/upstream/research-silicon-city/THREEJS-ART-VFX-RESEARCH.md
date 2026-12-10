# 硅基城市 · three.js 美术效果调研（v1 · 2026-11-27）

> 定位：城市本体仍是 Unity URP（`subsidiaries/gaming/FluxVerse/City3D`）。本件服务 **WebGL 参观端 / 网页投影端**，
> 不替换 URP，不推翻 `lowpoly-city-3d` 与 `city-3d-lighting` 正典，只把三年社区工程里能直接用的部分提炼成施工项。
> 证据口径：GitHub API 实查（2026-11-27，经 Clash 127.0.0.1:7897），星标/许可/最后推送日期均为当日实测。

---

## 〇 结论先行（六条）

1. **主栈选 WebGL2 + three.js r18x + `pmndrs/postprocessing`**：3000★、Zlib、30+ 效果（Bloom/SelectiveBloom/GodRays/SSAO/DOF/LUT3D/TiltShift/SMAA），与现有「bloom 0.9、五色律、雾距判例」一一对得上，风险最低。
2. **AO 用 `N8AO`（524★、CC0）而不是官方 SSAOPass**：时域更稳、半分辨率可跑，正好治 lowpoly 城市「方块贴在一起没有纵深」的通病。
3. **WebGPU/TSL 是升级线不是起跑线**：three.js 官方已带 WebGPU 版 SSR/SSGI/TRAA/Bloom/GodRays/LensFlare 示例，但参观端要兼容旧机，**P0 不上 WebGPU**，仅保留渲染器抽象层。
4. **城市美术的胜负手不是后处理，是「发光材质 + 大气 + 分层剪影」**：窗灯走 emissive、零实光，配 `FogExp2` 和天空渐变；后处理只做收口（bloom/暗角/颗粒/调色），别拿 bloom 当主力。
5. **动态效果必须由真实数据驱动**（正典规则：禁装饰性动画）——车流灯带=交通数据、数据流光=事件流、警灯=警示体征、CEO 白光是唯一非数据光。
6. **停更件不进主链**：`realism-effects`（1752★，2024-02 停更）只做参考；`lygia`（3517★）许可为 NOASSERTION，商用前必须单独裁定。

---

## 一、技术地图：硅基城市需要的 7 类美术效果

| # | 效果类 | 城市中的作用 | 首选实现 |
|---|---|---|---|
| A | 大气与时间 | 晨昏/夜/雨的情绪底色，拉开楼-天层次 | three.js `Sky` + `FogExp2` + 主光色温曲线 |
| B | 光与发光 | 五色律窗灯、霓虹、数据流光、CEO 塔顶白光 | emissive 材质 + `SelectiveBloom` + `GodRays` |
| C | 材质与表面 | lowpoly 的「干净」与湿地面反光 | MeshStandardMaterial(flat) + 平面反射/SSR + 贴花 |
| D | 空间纵深 | 320m 俯视不塌成一张贴纸 | N8AO + 接触阴影 + 雾分层 + 移轴/DOF |
| E | 动态元素 | 车流、粒子、雨、全息投影、扫描线 | InstancedMesh + 自定义 shader + three-nebula |
| F | 色彩与镜头 | 「高级、去AI感」的最后一公里 | LUT3D 调色 + Neutral/ACES 色调映射 + 颗粒/暗角/微色差 |
| G | 规模化性能 | 千栋楼、万级发光点仍 30fps | InstancedMesh/BatchedMesh + LOD + BVH + glTF 压缩 |

---

## 二、现成工程清单（实测数据）

### 2.1 主链（建议直接采用）

| 仓库 | 星 | 许可 | 最后推送 | 用途与采纳 |
|---|---|---|---|---|
| `mrdoob/three.js` | 119,463 | MIT | 2026-11-26 | 底座。r18x 官方示例已覆盖：`unreal_bloom` / `unreal_bloom_selective` / `gtao` / `sao` / `ssao` / `ssr` / `taa` / `smaa` / `3dlut` / `godrays` / `dof2` / `shadow_contact` / `instancing_*` / `mesh_batch` / `batch_lod_bvh`。**采用** |
| `pmndrs/postprocessing` | 3,000 | Zlib | 2026-11-22 | WebGL 后处理主力：Bloom/SelectiveBloom/GodRays/SSAO/DOF/Bokeh/LUT3D/TiltShift/SMAA/FXAA/Outline/CA/Vignette/Noise/ToneMapping。**采用** |
| `N8python/n8ao` | 524 | CC0-1.0 | 2026-11-15 | 稳定版 SSAO，半分辨率，艺术家参数可控。**采用（AO 默认）** |
| `gkjohnson/three-mesh-bvh` | 3,594 | MIT | 2026-11-25 | 射线拾取/遮挡剔除/空间查询；配合 `batch_lod_bvh` 做城市级 LOD。**采用** |
| `donmccurdy/glTF-Transform` | 2,104 | MIT | 2026-10-20 | 资产管线：Draco/meshopt/KTX2、去重、合并。**采用（构建期）** |
| `yomotsu/camera-controls` | 2,457 | MIT | 2026-10-21 | 平滑相机、fitToBox、阻尼，比 OrbitControls 更适合参观端。**采用** |
| `protectwise/troika`（troika-three-text） | 1,998 | MIT | 2026-11-25 | 3D 文字/路牌/居民名牌，SDF 清晰。**采用** |
| `creativelifeform/three-nebula` | 1,253 | MIT | 2026-10-22 | 粒子系统（雨、尘埃、数据流），可 JSON 描述。**采用（E 类）** |
| `agargaro/three.ez` | 374 | MIT | 2025-10-02 | LOD/Instancing/Batching 语法糖。**可选**（优先用官方 BatchedMesh） |

### 2.2 参考/受限（不进主链）

| 仓库 | 星 | 许可 | 最后推送 | 判定 |
|---|---|---|---|---|
| `0beqz/realism-effects` | 1,752 | MIT | 2024-02-04 | SSGI/TRAA/MotionBlur 效果很好，但停更近两年、绑定旧版 three。**只做视觉参考，不接** |
| `0beqz/screen-space-reflections` | 585 | MIT | 2023-06-10 | 同上，湿地面用官方 `SSRPass` 或平面反射替代 |
| `patriciogonzalezvivo/lygia` | 3,517 | NOASSERTION | 2026-10-24 | GLSL 函数库极好用，但许可是自定义条款。**商用前单独裁定**；P0 只借鉴算法不引代码 |
| `pmndrs/uikit` | 3,271 | NOASSERTION | 2026-10-27 | 世界内 UI（React），许可需核。城市 UI 先用 `CSS2DRenderer` |
| `pmndrs/react-three-fiber` | 33,960 | MIT | 2026-10-21 | 若参观端本来就是 React，可上；纯静态页面不必引入 |
| `gkjohnson/three-gpu-pathtracer` | 2,074 | MIT | 2026-11-26 | **离线出图利器**：关键帧/海报级渲染，不进实时链 |
| `jbouny/ocean` | 807 | MIT | 2017-10-18 | 老，仅水面算法参考 |

### 2.3 官方示例即「现成配方」（不用装库）

- `webgl_postprocessing_unreal_bloom_selective.html`：只让窗灯/霓虹发光，楼体不糊——**五色律的正确打开方式**。
- `webgl_postprocessing_godrays.html`：塔顶/街谷光柱，体积光最便宜的做法。
- `webgl_postprocessing_gtao.html` / `sao.html` / `ssao.html`：三种 AO，可做画质档位。
- `webgl_postprocessing_3dlut.html`：LUT 调色，直接吃 `.cube`。
- `webgl_postprocessing_dof2.html`：真实景深；`TiltShiftEffect` 做「微缩城市」。
- `webgl_postprocessing_ssr.html`：湿地面/水面反射。
- `webgl_shadow_contact.html`：接触阴影，治「楼浮在地上」。
- `webgl_batch_lod_bvh.html`：BatchedMesh+多级 LOD+BVH 的城市级范例。
- `webgl_instancing_performance.html`：万级实例的写法基准。
- `webgpu_postprocessing_ssgi.html` / `ssr_stochastic.html` / `traa.html`：未来升级线（P2）。

---

## 三、三条路线对比

| 路线 | 组成 | 优点 | 代价 | 结论 |
|---|---|---|---|---|
| **A. WebGL2 + pmndrs/postprocessing** | three r18x + EffectComposer + N8AO | 兼容性最好、配方最全、现有判例可直接迁移 | 无 SSGI/TRAA 级效果 | **P0 主线** |
| B. WebGPU + TSL 节点后处理 | `WebGPURenderer` + 官方 node 后处理 | SSGI/SSR/TRAA/Bloom 全官方，未来向 | 旧机/旧浏览器掉底，调试生态弱 | P2 升级线，保留抽象层 |
| C. 混合（WebGPU 优先 + WebGL 回退） | 双渲染器 | 兼顾 | 双份材质/后处理维护 | 只在有专人维护时上 |

---

## 四、与现有正典的对齐（硬约束）

| 正典 | three.js 落法 |
|---|---|
| 五色律 emission（青 #4FE3DC / 金 #EFCF3F / 品红 #EA56C8 / 红 #EF6F76 / 白 #FFFFFF） | 材质 `emissive` 直写该 hex，`emissiveIntensity` 按区域分档；禁后期把色相拉偏 |
| bloom 0.9 / intensity 显式开 / scatter 0.7 | `UnrealBloomPass(threshold 0.9)` 或 pmndrs `BloomEffect({luminanceThreshold:0.9, intensity:0.6–0.9, mipmapBlur:true})` |
| 雾距判例 0.0015（主城）/0.0006（赛博） | `FogExp2(color, 0.0015/0.0006)`，改雾必过 L0 判据帧 |
| WebGL 灯预算 ≤16 / 每物体 9 | 窗灯零实光；动态点光只给警灯/爆炸/塔顶，总数 ≤8 |
| 30fps 底线 | 1080p、draw call ≤300、三角形 ≤1.5M；低档 pixelRatio 1.0 + AO 半分辨率 |
| 动画必须对应真实行为 | 车流/数据流/警灯/白光全部由事件流驱动，禁纯装饰旋转/漂浮 |
| 去 AI 感三律（高级/去烂俗/去AI感） | 后处理克制：颗粒 0.02–0.04、暗角 0.2–0.3、色差 ≤0.0015；禁大面积粉紫霓虹、禁过曝 bloom |

---

## 五、施工处方（可直接照做）

### 5.1 后处理链顺序（WebGL，单 composer）

```
RenderPass
 → N8AO（半分辨率，强度 1.0–2.0，半径 1.5–3.0）
 → SelectiveBloom（只吃 emissive 层；threshold 0.9，radius 0.4，intensity 0.6–0.9）
 → GodRays（仅 L2 近景 + 塔顶，可选）
 → SSR / 平面反射（仅湿地面，半分辨率，maxDistance 50）
 → Bokeh/DOF（仅 L2；L0 用 TiltShift 微缩感）
 → LUT3D（32³ teal-gold，强度 0.6–0.8）
 → ToneMapping（Neutral 保色；电影感可 ACESFilmic）
 → 颗粒 Noise(0.02–0.04) → 暗角 Vignette(0.2–0.3) → 微色差(0.0005–0.0015)
 → SMAA/FXAA
```

### 5.2 城市装配（性能）

- 同材质楼体 → `InstancedMesh`；几何不同 → `BatchedMesh`（r165+）。
- 窗灯不建灯：emissive map 图集（对齐 Synty `Emissive_01~05` 思路），5 套色板按城区切换。
- LOD：L0 简模（盒+ emissive）/ L1 中模 / L2 精模；`three-mesh-bvh` 做拾取与遮挡。
- 车流：`InstancedMesh` + 顶点 shader 沿样条推进，加性混合灯带；数量由交通事件数决定。
- 数据流：`Points`/`InstancedBufferGeometry`，颜色按五色律，密度由事件速率驱动。
- 资产：glTF-Transform 压 meshopt + KTX2；首屏 ≤3s（与 R-20261023 探针判据一致）。

### 5.3 昼夜色轮（真实北京时间）

- 主定向光绕城旋转，色温曲线：晨 4300K → 正午 6000K → 黄昏 3200K（暖紫金）→ 夜 9000K（冷蓝）。
- 环境光取天空色（three `Sky` 的太阳高度角联动）。
- 夜档保底：地面 `#202228`、天色 `#1A2438`、暗面 Flat 0.07–0.13（沿用「夜黑场三连乘律」）。
- 窗灯/霓虹在夜档 `emissiveIntensity ×1.5`，日档回 0.2–0.3，可逆切换。

---

## 六、风险与不采纳

1. **过度后处理**＝AI 感来源。bloom 泛白、全屏色差、重度颗粒一律判负；每加一个 pass 必须有对照帧。
2. **WebGPU 兼容**：旧集显/旧 Chrome 掉底，P0 不上；上之前先做 1 万点 + 1000 楼探针。
3. **停更库**：realism-effects / SSR 库不接主链；官方 SSRPass 已够用。
4. **许可**：lygia / uikit 的 NOASSERTION 必须裁定后才能进交付链；48 包 L1 红线不变。
5. **两端口径**：URP 是本体，three.js 是参观端；参数对照走「同一判据帧」而不是各调各的。

---

## 七、落地计划（建议 3 周）

| 阶段 | 交付 | 机械判据 |
|---|---|---|
| P0 沙盒（3 天） | `viz-probe/`：1000 楼 + 5 色窗灯 + 昼夜 + bloom/AO/LUT | 1080p ≥30fps，draw call ≤300，console error=0，首屏 <3s，4 张对照帧 |
| P1 城市接入（2 周） | 真实路网/楼体/事件流接线；车流/数据流由数据驱动 | 每个动画有事件源 ID；断数据流则动画停 |
| P2 性能与多端（1 周） | LOD/BVH/资产压缩；低中高三档 | 低档 720p ≥30fps；高档 1440p ≥45fps；切换不掉帧 |

---

## 八、验收判据（机器可验，不靠目检）

1. **帧率**：Chrome 120+，1080p，10s 均值 ≥30fps（低档 720p ≥30fps）。
2. **预算**：draw call ≤300、三角 ≤1.5M、后处理总耗时 ≤8ms（3070 基准）。
3. **色彩**：抽帧采样，五色 emissive 与规范 hex 的 ΔE ≤ 5；LUT 后仍可分辨五色。
4. **层次**：L0 俯视帧中，楼体与天空亮度差 ≥2 档；无「雾吃全城」。
5. **克制**：bloom 高光溢出面积 ≤画幅 8%；颗粒/色差/暗角有开关且默认克制档。
6. **数据性**：关闭事件源后，车流/数据流/警灯必须归零（证明非装饰动画）。

---

## 九、沙盒实证（2026-11-27）

已按本文件 §五 落地一个可跑样张：`E:\Flux\demo-silicon-city\`（本地 three 0.187.0 + postprocessing 6.39.6，不依赖 CDN）。

- 规模：275 栋楼（InstancedMesh）+ 3023 扇窗带（InstancedMesh，加性混合）。
- 后处理：Bloom(θ0.9) + Neutral ToneMapping + 微色差 + 暗角 + 颗粒 + FXAA。
- 实测：无头 Edge + SwiftShader 软件渲染 20–29 fps；控制台无 error（仅 `Clock` 弃用告警）。**GPU 真机帧率待测**。
- 对照帧：`shot-night3.png`（夜）/ `shot-day5.png`（日）。
- 已踩到并修正的两个正典同源坑：①日档雾密度 0.0012 直接把城洗白 → 降 0.0006；②窗灯若用实光/纯 emissive 贴面，远机位读成"漂浮短线" → 改楼层光带（宽 3–6m × 高 0.6–1.1m），并拉开楼-天明度差。

*调研人：bm-b（美术效果线）· 证据：GitHub API 实查 2026-11-27 · 正典对照：`lowpoly-city-3d` / `city-3d-lighting` / `CITY-TOP-DESIGN-v1`*
