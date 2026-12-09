# three.js 生态整合清单（v1 · 2026-11-30）

> 目的：为「硅基未来世界」选一套**可长期维护、许可干净、能离线跑**的 three.js 技术栈，并以 voxel 美术管线为落点逐项验证。
> 口径：GitHub API 实查；星数/许可/最后推送为 2026-11-30 当日值。已接项见文末「vendor 清单」。

---

## 一、分层栈

### 1. 渲染与后处理

| 组件 | 仓库 | 星 | 许可 | 最后推送 | 状态 |
|---|---|---|---|---|---|
| 底座 | `mrdoob/three.js` r187 | 119k | MIT | 2026-11-26 | ✅ 已用 |
| 后处理链 | `pmndrs/postprocessing` | 3.0k | Zlib | 2026-11-22 | ✅ 已用（Bloom/Tone/CA/Vignette/Noise/FXAA/LUT3D） |
| 环境光遮蔽 | `N8python/n8ao` | 524 | CC0 | 2026-11-15 | ✅ 已接（halfRes/Medium） |
| 射线拾取 | `gkjohnson/three-mesh-bvh` | 3.6k | MIT | 2026-11-25 | 候选（P1：点击爆破预筛） |
| 离线出图 | `gkjohnson/three-gpu-pathtracer` | 2.1k | MIT | 2026-11-26 | 候选（海报/关键帧） |
| SSR | `0beqz/screen-space-reflections` | 585 | MIT | **2023-06** | ❌ 停更，改用官方 SSRPass |

### 2. 天空 / 大气

| 组件 | 仓库 | 星 | 许可 | 最后推送 | 状态 |
|---|---|---|---|---|---|
| 物理天空 | three.js `Sky.js`（官方 examples） | — | MIT | r187 | ⚠️ 已 vendor，默认关闭：在本项目曝光/色调链下过曝成白场 |
| 体积云 | `FarazzShaikh/three-volumetric-clouds` | 124 | **无许可** | 2024-09 | ❌ 许可不明，不接 |
| 体积云+地形+水 | `ZyFou/ProceduralTerrains` | 747 | MIT | 2026-11-24 | 候选（P2：域生成/云层） |
| 自研渐变穹顶 + 星野 + 行星背板 | 本项目 | — | — | — | ✅ 当前默认 |

### 3. 材质 / 着色

| 组件 | 仓库 | 星 | 许可 | 最后推送 | 状态 |
|---|---|---|---|---|---|
| 标准材质扩展 | `FarazzShaikh/THREE-CustomShaderMaterial` | 1,374 | MIT | 2025-10 | ✅ 已用（patchMap） |
| GLSL 噪声 | `FarazzShaikh/glNoise` | 255 | MIT | 2025-06 | ✅ 已用（gln_simplex） |
| GLSL 函数库 | `patriciogonzalezvivo/lygia` | 3.5k | **NOASSERTION** | 2026-10 | ⚠️ 商用前单独裁定，暂不引代码 |
| 环境反射 | three.js `PMREMGenerator` + 程序化渐变 | — | MIT | r187 | ✅ 已用 |

### 4. 地形 / 城镇 / 植被 / 水

| 组件 | 仓库 | 星 | 许可 | 最后推送 | 状态 |
|---|---|---|---|---|---|
| 噪声 | `jwagner/simplex-noise.js` | 1,854 | MIT | 2024-07 | ✅ 已用（地形高度场） |
| 地形引擎 | `IceCreamYou/THREE.Terrain` | 931 | MIT | 2026-11-19 | 候选（更复杂侵蚀/高度图） |
| 城镇街道网 | `hxtnv/citygen` | 12 | MIT | **2026-11-29** | 候选（P1：多街区街道网） |
| 建筑生成 | `uilianks/kiln` | 89 | MIT | 2026-11-11 | 候选（资产即代码 → GLB） |
| 实例化草 | `Steve245270533/three-stylized` | 69 | MIT | 2026-08 | 候选（P1） |
| 程序化树 | `dgreenheck/ez-tree` | 1,800 | MIT | 2026-07 | 候选（高精度树，再体素化） |
| 水面 | three.js `Water.js`（官方 examples） | — | MIT | r187 | ✅ 已接（水塘）；亮天空下反射偏白，需调参 |
| 平水面 SSR | `m2-md/screen-space-reflections-water-plane` | 0 | MIT | 2026-09 | 参考（P2） |

### 5. 体素对照与工具

| 组件 | 仓库 | 星 | 许可 | 最后推送 | 状态 |
|---|---|---|---|---|---|
| 引擎同构参考 | `winchxyz/vesper-street` | 11 | MIT | 2026-09 | ✅ 架构对照（顶点 AO + 按类合并） |
| 规模化引擎 | `voxelize/voxelize` | 701 | MIT | 2026-11-30 | 参考（Rust 服 + WASM 网格化） |
| 角色/群体 | `mike007jd/voxel-musou` | 178 | MIT | 2026-10-18 | 参考 |
| 资产即代码 | `uilianks/kiln` | 89 | MIT | 2026-11-11 | 参考 |
| 体素编辑器 | `JannisX11/blockbench` | 6,274 | GPL-3.0 | 2026-11-30 | 仅工具（产物不受 GPL） |
| 浏览器雕刻 | `shahriar-ahmed-seam/voxelith` | 1 | MIT | 2026-07 | 候选（美术手改） |

### 6. 物理 / 特效 / 动画

| 组件 | 仓库 | 星 | 许可 | 最后推送 | 状态 |
|---|---|---|---|---|---|
| 真物理 | `dimforge/rapier` | 6,153 | Apache-2.0 | 2026-11-01 | 候选（结构破坏/载具） |
| 轻物理 | `pmndrs/cannon-es` | 2,095 | MIT | **2024-01** | ❌ 停更 |
| 粒子 | `creativelifeform/three-nebula` | 1,256 | MIT | 2026-10-22 | 候选（雨/尘组合） |
| 相机 | `yomotsu/camera-controls` | 2.5k | MIT | 2026-10-21 | 候选（参观端控制） |
| 文字 | `protectwise/troika` | 2.0k | MIT | 2026-11-25 | 候选（路牌/居民名牌） |
| 资产管线 | `donmccurdy/glTF-Transform` | 2.1k | MIT | 2026-10-20 | 候选（构建期压缩） |
| 批量/LOD | `agargaro/three.ez` | 374 | MIT | 2025-10 | 候选（语法糖；官方 BatchedMesh 优先） |

---

## 二、已接清单（vendor）

```
vendor/three.module.js + three.core.js   r187  MIT
vendor/postprocessing.js                6.39.6 Zlib
vendor/pass.js                          随 r187 MIT
vendor/n8ao.js                          CC0
vendor/csm.js                           THREE-CustomShaderMaterial 6.4.0 MIT
vendor/glNoise.js                       gl-noise 1.6.1 MIT
vendor/simplex-noise.js                 4.0.3 MIT
vendor/Sky.js                           r187 MIT（默认关闭，可开关）
vendor/Water.js + waternormals.jpg      r187 MIT
```

许可全文与来源：`THIRD-PARTY-NOTICES.md`。

---

## 三、实验记录（避免重复踩坑）

1. **官方 Sky 过曝**：`Sky.js` 输出 HDR 天空，在本项目的 Neutral tonemap + exposure≈1 下整片压白，地面相对发黑；已 vendor 但默认关闭（`USE_SKY=false`）。要用需配套调 exposure/tonemap 与雾色。
2. **N8AO 强度**：intensity 1.8 / radius 2.4 会把整镇压暗（叠加了顶点 AO）；1.0 / 1.8 才是可用的量级。
3. **发光的 AO 坑**：emissive 若乘顶点 AO，凹窗里的灯会被压灭；必须让发光面不吃 AO，并按颜色做 HDR 增益。
4. **Bloom 阈值与五色律**：阈值 0.85 下，红/品红原始亮度不足，必须逐色增益，否则只有青/金/白发光。
5. **水下反射**：官方 Water 在明亮天空下接近镜面白；需要更低 `waterColor` 亮度 + 更大 `distortionScale`，或用岸边遮挡反射边界。
6. **文件写入**：中文源码的批量替换禁止用 PowerShell `Get-Content/Set-Content`（GBK 误读会吞换行、把代码并进注释）；只走编辑工具或 Node 显式 UTF-8。

---

## 四、接入优先级（按美术收益/风险）

| 优先级 | 项 | 收益 | 成本 |
|---|---|---|---|
| P1 | `citygen` 街道网 + 多街区 | 小镇密度/真实度 | 中（API 需读） |
| P1 | `three-stylized` 实例化草 | 地表密度与风感 | 中 |
| P1 | BatchedMesh 按材质类合批 | ×10 资产仍 ≤300 draw | 中 |
| P1 | 静态域烘焙 GLB（kiln/glTF-Transform） | 首屏与内存 | 中 |
| P2 | `ez-tree` 树 → 体素化变体 | 树形丰富度 | 低 |
| P2 | `rapier` 真物理 | 结构破坏/载具 | 高 |
| P2 | `troika` 路牌/名牌 | 世界可信度 | 低 |
| P3 | `three-gpu-pathtracer` 海报 | 宣传物料 | 低（离线） |
