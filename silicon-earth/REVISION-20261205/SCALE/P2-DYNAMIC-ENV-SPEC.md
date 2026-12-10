# P2 动态环境规格 v1（2026-12-06）

> 席位：P1 动态环境席。**只研究、不改代码**。
> 用户硬条件：美术管线打磨好、技术流程确定、表现通过才准下一步；**必须实现实时阴影、24 小时、天气变化、四季变化**。
> 结论先行：四项能力都能在**不改定版相机、不碰 cameraDigest、不烘全场景 GI** 的前提下落到现有 URP2D 贴片链上；但当前工程只有 3 个离散预设、投影器写死旧 60°/yaw0 机位常数、8 通道资产仍是 60/0 遗留、没有任何天气/四季组件或机检表现门。**当前不得进入下一步**，按第 5 节门跑通后才放行。

## 0.1 2026-12-06 11:10 修复记录（覆盖本报告的历史状态）

- `FluxShadowProjector.shader` 已移除写死的 `cos60°=0.866`：改为在世界 XZ 计算 `shearWorld = −sunXZ · h/sin(el)`，再用 `TransformWorldToObjectDir(..., false)` 变回 sprite 对象空间；pitch/yaw 不再进入 shader。静态扫描 `cos60|0.866|60°` 零命中。
- `UGC-ASSET-FRAMEWORK-v1.md` 的旧机位口径已按 D24 勘误为 55°/25°/ortho13，并绑定 `cameraDigest sha256:db601ffa…`。
- 本报告下文 E3 / G-E1 / 缺件清单中的 `STRUCTURAL_FAIL` 为**报告时历史状态**：投影器常数这一项已清除；G-E1 仍为 **NOT_RUN**，必须跑 64 张截图矩阵与角度标定后才可判 PASS。其余缺件（24h 时钟、天气/四季、深度遮挡、定版资产、Profiler）不变，仍不得宣称表现通过。

## 0 证据基线（本报告只引用这些件）

| 编号 | 件 | 关键事实 |
|---|---|---|
| E1 | `FluxGroup/subsidiaries/cph4/skills/city-3d-lighting/SKILL.md` | 真实时钟驱动；**禁全城烘焙 GI**（与动态太阳冲突）；只烘 AO / 动态体接 Probes；`colorTemperature` 需开 `useColorTemperature`；WebGL 每物体 9 灯硬帽、每相机按 16 保守；雾距必须本机位标定，禁抄官方值；bloom 默认 Threshold 0.9、Intensity 0 须显式开、Scatter 0.7 |
| E2 | `silicon-earth/world/ugc/tuanjie/FluxStreet/Assets/Flux/Scripts/FluxTimeOfDay.cs` | 仅 `Dawn/Dusk/Night` 三预设；一个预设同时写 Light2D、`Flux/SpriteRelight` 的 `_SunDir/_SunColor/_AmbientColor/_EmissiveColor`、`Flux/ShadowProjector` 的 `_SunAzimuth/_SunElevation/_ShadowLength/_ShadowColor.a`、Volume 的 ColorAdjustments/Bloom/Vignette；`SunDirection(az,el) = (sin az·cos el, sin el, cos az·cos el)`，az 0=北(+Z)/90=东(+X)/180=南(−Z)/270=西(−X) |
| E3 | 同目录 `Shaders/FluxShadowProjector.shader` | mask A 通道沿太阳方向斜切贴地；`LightMode=Universal2D`、`Transparent`、`ZWrite Off`；参数 `_BaseY/_SpriteSize/_Squash/_Softness/_FadeWithHeight/_ShadowLength`；**顶点里写死 `z × cos(60°)=0.866`** |
| E4 | 同目录 `Shaders/FluxSpriteRelight.shader` | 三个 pass（Universal2D / NormalsRendering / UniversalForward）；法线 RG 重建、AO 乘色、emissive 在光照后加色；太阳项 = ambient + sunColor×NdotL |
| E5 | `silicon-earth/world/ugc/tuanjie/scripts/build-street.cs` | 建场脚本用 pitch **60°/yaw 0**、orthoSize **7.4**、PPU96、3 个贴片；按 D18/D19/D24 属旧口径，只是参考件，不是参数源 |
| E6 | `silicon-earth/world/ugc/UGC-DYNAMIC-LIGHT-WEATHER-v1.md` | 24h/阴影/四季/天气的做法与落地顺序；albedo **绝不能烘影子**；雪靠朝向图盖白；雾靠深度图；雨靠 material 通道限定湿区 |
| E7 | `silicon-earth/CONTRACTS/art-world-v1.json`、`DECISIONS.md` D18/D23/D24 | 定版 euler(55,25,0)、orthoSize13、distance44、46.2222×26 m、1u=1m、整数毫米、96 px/m、worldRotations 0/90/180/270、`requiresCameraDigest`；digest `sha256:db601ffa9609f16031dbc9393c0bb3f3b8493ab8107e484e87063e7b4336053a`；60°/yaw0 机位与 PPU192 已废止；D22/D25：世界数据单写者，禁止造 day-1 |
| E8 | `silicon-earth/world/ugc/style.json` | 48–64 色角色、全局像素色 96–256、单件 16–96；`minIoU=0.90`、`maxBakedLightContrast=0.30`(p95)、`alphaFeatherMaxPx=2`、`maxAssetBytes=4194304`；albedo 不带光 |
| E9 | `silicon-earth/docs/WORLD-CLASS-BARS-v1.md` §4/§5 | 60fps 预算**必须有 Profiler 实测**，不靠估算；未测写 NOT_ASSESSED；albedo 不带光、cameraDigest 一致 |
| E10 | `silicon-earth/world/ugc/tuanjie/FluxStreet/Assets/Scenes/FluxStreet.unity` | `TimeOfDay` 节点已挂 3 预设（scene 中 `preset: 2` = night）；只有 1 个 `Global Light`、2 个 Point Light；无天气/季节组件 |
| E11 | Unity 官方手册（已核对） | Global Light 2D **没有 Shadows 属性**（`2DLightProperties.html`）；ShadowCaster2D 的 Casting Option 为 Self Shadow / Cast Shadow / Cast and Self Shadow / None，默认 Cast Shadow；Target Sorting Layers 默认 Everything；Trim Edge 默认 0.2、Alpha Cutoff 默认 0.1（`ShadowCaster2D.html`）；必须先在 2D 灯上开 Shadows 才生效（`2DShadows.html`）；Composite Shadow Caster 2D 可合并多个投影体 |

---

## 1 24 小时时间轴与太阳/月亮数据模型

### 1.1 时钟来源与边界

- **唯一表现时钟**：`hourLocal ∈ [0,24)`，Asia/Shanghai 墙钟小时；测试台可用 `testRig` 覆盖值，覆盖值必须写进截图 sidecar。
- **世界日**：只读 `modules/m-w2-clock/data/time.json` 的 `day`。**环境时钟不得写入** `time.json/events.jsonl/state.json/memory.json`（D2/D22/D25）。当前世界无 hour 字段，禁止把 day573 硬映射成某个钟点冒充世界时间。
- 时钟是**渲染层状态**，不是世界事件；天气/季节同样默认渲染层参数。世界契约出现正式 season/weather 字段后，用只读适配器绑定，不反写世界。

### 1.2 关键帧结构（提案，需实现方固化成 JSON 契约）

```
FluxEnvKeyframe {
  hour: number,                      // 0..24
  season: "spring|summer|autumn|winter",
  weather: "clear|rain|fog|snow",
  sun:   { azimuthDeg, elevationDeg, cctK, gain, visible },
  moon:  { azimuthDeg, elevationDeg, cctK, gain, visible },
  ambient: { rgb:[r,g,b], gain },
  light2D: { globalColor, globalIntensity, lampIntensity, signIntensity },
  emissiveGain: number,
  shadow: { alphaGain, lengthGain },
  post: { colorFilter, saturation, contrast, bloomIntensity, bloomThreshold, vignette }
}
```

- `visible` 由几何算，不手工填；`direction` **派生不存储**：`SunDirection(az,el)` 沿用 E2 公式，输出归一化世界向量（朝向天体）。
- 插值：相邻关键帧线性插值；角度**先转单位向量再 slerp**，避免 359°→0° 翻转；CCT 经固定函数 `F(cctK) → 线性 RGB` 得到 `_SunColor/_AmbientColor`，禁止逐帧手调 RGB。
- 月亮与太阳**互斥可见**：`moon.azimuth = (sun.azimuth + 180) mod 360`，`moon.elevation = −sun.elevation`（满月对冲模型）；月相不在本轮范围，标 NOT_IN_SCOPE。
- 全场景**只有一个 Global Light2D**（E10）；日月是写入同一盏灯的两组关键帧，禁止叠两盏 Global 造成双份环境光。

### 1.3 几何模型（确定性公式）

基准日照段 `[sunrise, sunset]`，`sunAz = (hour × 15°) mod 360`，
`sunEl = seasonMaxEl × sin(π·(hour − sunrise)/(sunset − sunrise))`（段内），段外取同式的负值延长。
`hour=6/12/18` 分别得到 `az=90/180/270`、`el=0/maxEl/0`；`hour=0` 得 `az=0, el=−maxEl`（太阳在地平线下，月亮天顶）。

季节profile **[设计初值·待截图标定，非性能数字]**：

| season | sunrise | sunset | maxEl |
|---|---|---|---|
| spring | 6 | 18 | 70 |
| summer | 5 | 19 | 80 |
| autumn | 6 | 18 | 60 |
| winter | 7 | 17 | 45 |

### 1.4 日光关键帧 **[设计初值；以 spring profile 为基准；6/18/0h 取自 E10 场景预设，12h 与过渡帧待标定]**

| hour | 天体 | az/el(°) | cctK | gain | 锚点来源 |
|---|---|---|---|---|---|
| 0 | moon | 0 / 70 | 7000 | 0.18 | E10 `night`（globalIntensity 0.35、lamp 3、sign 2.2、emissive 3.2） |
| 5 | moon→sun 过渡 | 75 / −5 → 255 / +5 | 4200 | 0.20 | 待标定 |
| 6 | sun | 90 / 0 | 3500 | 0.45 | E10 `dawn`（sunColor 1/0.95/0.82、global 0.9） |
| 7 | sun | 105 / 18 | 4300 | 0.70 | 待标定 |
| 12 | sun | 180 / 70 | 5600 | 1.00 | 新关键帧，待标定 |
| 17 | sun | 255 / 18 | 4000 | 0.60 | 待标定 |
| 18 | sun | 270 / 0 | 2800 | 0.45 | E10 `dusk`（sunColor 1.6/0.72/0.32、global 0.75） |
| 19 | moon | 285 / −5 → 105 / +5 | 7000 | 0.18 | 待标定 |
| 24 | moon | 0 / 70 | 7000 | 0.18 | 同 0h，保证闭环 |

- 天气/季节只通过 `shadow.alphaGain`、`emissiveGain`、`ambient`、post 的**乘子**作用，不改写上述天体几何。
- E1 的 9 灯/16 灯帽继续适用：本轮不新增点光灯（保持 E10 的 1 Global + 2 Point）。

---

## 2 实时阴影实现路径与投影参数

### 2.1 三条路径的裁决

| 路径 | 裁决 | 依据 |
|---|---|---|
| Global Light2D + ShadowCaster2D | **禁止用作太阳/月亮阴影**。官方文档明确 Shadows 属性在 `Light Type=Global` 时不可用 | E11 |
| Local Light2D（Point/Spot/Freeform）+ ShadowCaster2D | **仅用于夜间路灯/招牌的局部投影**；灯的 Shadows 必须显式开启；Casting Source 用 Shape Editor 从 D21 的 `solid` 数据盒取轮廓，**禁止用 sprite alpha 自动生成**（D21 对碰撞的同条纪律）；Casting Option=`Cast Shadow`（关 Self Shadow，避免自影），Target Sorting Layers 显式列出；Trim Edge/Alpha Cutoff 用官方默认 0.2/0.1 起标 | E11、D21 |
| `Flux/ShadowProjector` 贴地斜切投影 | **太阳/月亮地面投影的唯一生产者**。已有 shader 可用，但需修掉写死的 60°/yaw0 屏幕常数（E3）；mask A 来自 `.mask.png`；四顶点线性斜切，不细分 | E3、E6 |

**全场景烘焙 GI 明令禁止**：不开 Progressive/Enlighten Lightmap、不写 `lightmaps` 数据、不把阴影/AO 烘进 albedo；AO 只走独立 `_AOMap` 通道（E4/E8），2D 贴片链没有 Light Probe  bake 需求。E1 的“只烘 AO”在 2D 分支即等于“只产 AO 通道”。

### 2.2 投影参数（写入现有材质字段，不新开 shader）

| 参数 | 取值/公式 | 备注 |
|---|---|---|
| `_SunAzimuth/_SunElevation` | 取 1.2 的 `sun`（或夜间 `moon`）关键帧插值结果 | 投影方向 = 光源水平方向的反向 |
| 世界剪切向量 | `shearWorld = −sunXZ · h / max(sin(el), 0.05)`，`sunXZ = (sin az, cos az)·cos el` | E3 现有公式；`sinEl` 下限 0.05 保留 |
| **屏幕常数必须移除** | 现行 `z × cos(60°)=0.866` 是旧机位残留；改为在**世界 XZ 算完 shearWorld 后，用 sprite 的 transform 逆矩阵变到对象空间**，再由定版相机矩阵做正常投影 | 这样时间/天气数据不携带任何 pitch/yaw；相机参数只从 `art-world-v1.json` 读 |
| `_ShadowLength` | `clamp(lengthGain · h/tan(el), 0, 1)`；shader Range 上限 1，低太阳角必须显式夹断并记录夹断帧 | E3 现材质 0.2；E10 dawn 0.25 / dusk 0.32 / night 0.2 |
| `_BaseY` | `(heightPx/2 − originPx.y) / pxPerM`；以 `shop-repair…gb.json` 为例 `(576 − 900.815)/96 = −3.383`，与现材质一致 | 由 G-buffer 自动派生，禁手填 |
| `_SpriteSize` | `sprite.rect.size / PPU`；1152px / 96 = 12 → (12,12) | 与现材质一致 |
| `_ShadowColor.a` | `preset.shadowAlpha × weather.alphaGain × seasonGain`，再乘 mask A 与 fade | E10 alpha 0.45/0.6/0.2 |
| `_Squash/_Softness/_FadeWithHeight` | 0.25 / 0.003 / 0.5 起标 | 现材质值；可调但需进截图门 |
| sortingOrder | 地面 < 投影 < 贴片 | E3 用法约定；`ZWrite Off` 保持 |
| 前后遮挡 | 影子落到其它贴片上时按 `.depth.png` 比较，只暗化“比投影体更远”的像素 | E6；当前**缺件**，见 §6 |

### 2.3 双阴影的单一生产者规则

- 同一光源只允许一个生产者：太阳/月亮 → 投影器；路灯/招牌 → ShadowCaster2D。
- 同一 renderer 上**不得挂两个** `Flux/ShadowProjector` 材质实例。
- 夜间保留月亮投影（低 alpha），但**不得**再给 Global Light 开阴影（它也没有该属性）；路灯影子只在路灯光圈内出现。
- 机检：遍历场景组件清单，断言 `Global Light.shadows=false`、Point Light `shadows=true`、caster `Casting Option=Cast Shadow`、projector 每 renderer 恰好 1 个；再做 projector-only / caster-only / both 三组 A/B 截图，合成影子不得等于两者直接相加。

---

## 3 天气（四态）与四季：切换规则、材质响应、性能注意

### 3.1 状态机

`envState = { hourLocal, season ∈ {spring,summer,autumn,winter}, weather ∈ {clear,rain,fog,snow} }`。
切换为**显式赋值 + 固定时长交叉淡入**（时长为设计初值，测试台可锁为 0 保证截图确定）；禁止随机逐帧抖动。天气/季节只改渲染参数与可见层，不改 albedo 文件、不改世界数据。

### 3.2 天气四态

| weather | 影子 | 材质/通道响应 | 表现层 |
|---|---|---|---|
| clear | `alphaGain=1.0` | 无覆盖 | 仅日月与 emissive 按 §1 |
| rain | `alphaGain=0.45` **[初值]** | `.material.png` 标识的地面/屋顶变暗并出现受控高光（卡通 PBR，镜面克制，遵 E8）；积水范围由 material 通道限定 | 屏幕空间雨粒子；湿区不得改 albedo |
| fog | `alphaGain=0.55` **[初值]** | `.depth.png` 驱动的远处淡出；密度**必须在定版机位标定**，E1 的 0.0015/0.0006 是别的机位/管线的值，禁止照抄；标定前密度 NOT_ASSESSED | 晨雾/雨雾共用一套，仅浓度不同 |
| snow | `alphaGain=0.65` **[初值]** | 法线图朝上面（`n.y` 超过阈值）盖白，随季节进度加厚；地面换雪地贴图；水面换结冰材质 | 雪粒子落在朝上像素，与积雪衔接 |

### 3.3 四季

| season | 植被 | 地表 | 光/色 |
|---|---|---|---|
| spring | 落叶树花形态；常青树单独标记不换 | 嫩绿调（shader 乘子，非改 albedo） | 用 §1.3 profile |
| summer | 夏绿形态 | 深绿调 | 同上 |
| autumn | 秋黄形态 + 落叶贴花层 | 枯黄调 | 同上 |
| winter | 枯枝形态 | 雪面 + 结冰水面；朝上面积雪由法线驱动 | 同上；`emissiveGain` 夜间可上调（初值） |

- 植被 3–4 形态是**换图/换 Prefab**，不是给同一张 albedo 上色；换图后仍须过 E8 的 IoU/alpha/色板门。
- 色相变化一律在光照后乘子或材质变体上做；**基色 albedo 的 SHA256 在四个季节、四种天气下必须不变**（第 5 节 G-E3）。

### 3.4 性能注意（不写未测数字）

- 成本来源：`FluxSpriteRelight` 每像素已采样 normal/AO/emissive，天气再引入 material/depth 采样、粒子 overdraw、影子贴图；**没有 Profiler 实测前一律 NOT_ASSESSED**（E9）。
- 灯数硬约束沿用 E1：每物体 ≤9 灯（1 Global + 8 Additional），WebGL 每相机按 16 保守；本轮不新增点光灯。
- 粒子用对象池与屏幕外剔除；雾只走一张深度比较，不叠加多层全屏 pass；雪的积覆盖白在 shader 内按法线一次性算出，不做逐帧几何增长。
-  Bloom 参数按 E1 官方默认起标（Threshold 0.9、Scatter 0.7、Max Iterations 6、Intensity 显式开），排查序：关 High Quality Filtering → Downscale=Quarter → 降 Max Iterations。禁止把“看起来快”写成实测。

---

## 4 与定版相机/机位/cameraDigest 无关的约束

1. **相机参数与 digest 不进环境数据**：`art-world-v1.json` 的 euler(55,25,0)/ortho13/distance44/46.2222×26 m 与 `sha256:db601ffa…` 全部不动；环境工作不写相机组件、不改 `cameraDigest`、不新增默认缩放档（D18/D23/D24）。
2. **环境量全部是世界空间量**：太阳/月亮方向、剪切、影子落点、雪盖法线判定、雾深度都基于世界 XZ/Y 与资产通道；相机只负责最终投影。任何把 pitch/yaw 写进 shader 常数或环境表的做法判 FAIL（当前 E3 的 0.866 即 FAIL 项）。
3. **四朝向不变性**：世界朝向只许 0/90/180/270；同一资产旋转后，影子世界方向与色温结果必须一致（不允许跟 sprite 局部轴转）。
4. **单位与坐标**：1 单位=1 米，世界坐标整数毫米；影子位移先在米空间算，再量化，不引入浮点米存储（E7）。
5. **资产门与相机无关**：albedo 不带光、`minIoU≥0.90`、baked p95 ≤0.30、alpha 羽化 ≤2px、单件 ≤4,194,304 B、48–64 色角色、全局像素色 ≤256（E8）；这些在任何时间/天气/季节都必须成立。
6. **旧件不是参数源**：`build-street.cs` 的 60°/ortho7.4 与所有 `pitchDeg:60/yawDeg:0` 的 gb.json（如 `shop-repair-p60-x96.gb.json`）按 D19/D24 属遗留参考，禁止据此反推环境参数；交付预览必须回定版机位（D23）。
7. **数据层隔离**：环境时钟/天气/季节是渲染层状态，禁止写世界事件、时间文件或记忆；禁止用 `scaffold + engine.py 1` 造 day-1 世界来喂环境演示（D22/D25）。

---

## 5 可机检表现门（未跑通前不放行下一步）

> 所有证据落在 `REVISION-20261205/SCALE/evidence/env/<gate>/`，sidecar JSON 记录 hour/season/weather/cameraDigest/资产 digest/测试台版本。**截图矩阵必须在定版机位拍摄**。

| 门 | 机检方式 | 通过条件 | 当前状态 |
|---|---|---|---|
| **G-E0 截图矩阵** | 4 时刻(0/6/12/18) × 4 天气(clear/rain/fog/snow) × 4 季节 = **64 张**，命名 `E-<hh>-<weather>-<season>.png` | 64 张齐全、非空、sidecar 的 cameraDigest = `sha256:db601ffa…`；同一组内 albedo SHA256 不变 | **NOT_RUN**（无天气/季节组件、无 55/25 定版资产） |
| **G-E1 阴影方向一致** | ①组件/材质参数导出：az/el → `shearWorld` 角度；②固定测试柱，逆投影求影子质心位移；③6/12/18 三组对比；冬季 18h 已进月照段，按当前可见天体判 | ①影子角与 `−lightXZ` 的夹角误差在**标定后阈值**内；②基准 spring 的 6/12/18 方向符号分别对应西/北/东；③符号错误直接 FAIL | **CODE-FIXED / G-E1 NOT_RUN**：E3 已改为世界空间剪切；待截图矩阵与角度标定（见 §0.1） |
| **G-E2 无双阴影** | 组件清单断言 + projector-only / caster-only / both 三张 A/B 图；另扫场景是否含 lightmap/GI bake | Global Light `shadows=false`；每 renderer 恰好 1 个 projector；caster 均为 `Cast Shadow`；both 图影子 ≠ 两者线性相加；场景无 baked GI 数据 | **NOT_ASSESSED**（无脚本）；结构性条件可立即机检 |
| **G-E3 色板稳定** | 对 64 张图跑 `art_world_check.py`/`node tools/asset-check.mjs` 既有多通道门；另量化截图色簇并核对 albedo digest | 48–64 色角色、全局像素色 ≤256、IoU≥0.90、baked p95 ≤0.30、alpha 羽化 ≤2px、单件 ≤4,194,304 B；各组 albedo 哈希相同 | **PARTIAL**：资产门已有，环境切换后的稳定性 NOT_ASSESSED |
| **G-E4 性能** | Profiler/Memory 报告（WORLD-CLASS-BARS §5） | 实测后填写帧时间与显存；未测不得写数字 | **NOT_ASSESSED**（禁止估算） |
| **G-E5 时钟确定性** | 同参数跑两次，比对全部 sidecar 与关键帧导出 | 两次逐字节一致；日月互斥可见；小时回环 0≡24；灯数 ≤9/16 | **NOT_ASSESSED**（无 24h 时钟） |

**放行规则**：G-E0/G-E1/G-E2/G-E3 全部 PASS 且无 S1 遗留，才允许进入下一阶段；G-E4 在 Profiler 实测前始终保持 NOT_ASSESSED，不得以文字描述改写为通过。

---

## 6 团结实施步骤与缺件

### 6.1 实施步骤（按依赖，逐步留证）

1. **固化环境契约**：把 §1.2/§1.3/§1.4 写成只读 JSON，登记版本与 digest；字段与相机解耦。证据：契约文件 + digest。
2. **接时钟**：新增表现层时钟适配器（Asia/Shanghai 墙钟或 testRig 覆盖），只读世界 `day`；禁止写世界数据。证据：两次运行字节一致的时钟导出。
3. **扩展 `FluxTimeOfDay`**：三预设降为测试快捷入口；主路径按关键帧采样并插值，写入**现有** shader 属性与 Volume 字段（E2），不新增渲染管线。证据：0/6/12/18 四帧参数导出。
4. **修投影器**：移除 E3 的 `0.866`，改为世界空间剪切经 sprite 逆变换；`_BaseY` 由 gb.json 派生；维持 sortingOrder 与 `ZWrite Off`。证据：G-E1 通过。
5. **局部灯阴影**：给 Point Light 开 Shadows，按 D21 数据盒配 ShadowCaster2D（`Cast Shadow`、显式 Target Sorting Layers）；Global 不开阴影。证据：G-E2 通过。
6. **天气与四季层**：按 §3 加粒子/雾/湿面/积雪/植被换图；全部通过材质参数或图集切换，albedo 不变。证据：G-E0 + G-E3。
7. **前后遮挡**：接入 `.depth.png` 比较，影子不覆盖前景贴片（E6）；当前缺件，必须在 G-E2 前完成。
8. **机检接入**：把 G-E0…G-E5 接进既有 `verify-pin.mjs` / `art_world_check.py` 的证据链；样本需变异测试（改一处 az 必须被 G-E1 拦下）。
9. **实测性能**：Profiler/Memory 出报告后才更新 G-E4；此前停留 NOT_ASSESSED。

### 6.2 缺件清单（当前仓库实查）

| 缺件 | 位置/证据 | 影响 |
|---|---|---|
| 24h 关键帧表与钟点派生 | E2 仅 3 预设；E10 `preset:2` | 无法跑 0/6/12/18 全矩阵 |
| 月亮独立字段 | E2 只有 `sun*`；E10 night 用 sun 槽塞冷色 | 日月无法互斥插值 |
| 投影器相机常数 | 11:10 已移除，见 §0.1 | 代码层已清；G-E1 仍待截图矩阵与角度标定 |
| 天气/四季组件与配置 | E10 场景只有 1 Global + 2 Point + Volume + TimeOfDay | 四态切换无处落地 |
| 深度遮挡 | E6 要求；仓库无对应运行时实现 | 影子会盖到前景 |
| 定版机位资产与建场脚本 | E5 60°/ortho7.4；gb.json `pitchDeg:60,yawDeg:0`；D24 §5 明示 16 套件 60/0 遗留按 D22 deferred | 截图矩阵无法在 55/25/ortho13 下用正式资产拍 |
| 环境表现门脚本与证据目录 | `REVISION-20261205/SCALE/evidence/env/` 不存在 | 表现“通过”无判定依据 |
| 世界契约的 season/weather 字段 | 当前 world schema 无 | 只能做渲染层参数，禁止伪造世界天气事件 |
| Profiler/Memory 报告 | E9 要求，未见 | 性能全部 NOT_ASSESSED |

### 6.3 参考来源

- E1–E10 为本仓件，路径见 §0；E11 为 Unity 官方手册，链接见下。
- Unity 官方文档（已核对）：`https://docs.unity3d.com/6000.0/Documentation/Manual/urp/2DLightProperties.html`（Global Light 无 Shadows 属性）、`https://docs.unity3d.com/6000.0/Documentation/Manual/urp/ShadowCaster2D.html`（Casting Option/Target Sorting Layers/Trim Edge/Alpha Cutoff）、`https://docs.unity3d.com/6000.0/Documentation/Manual/urp/2DShadows.html`（启用步骤与 Composite Shadow Caster 2D）。
- 所有标注 **[设计初值]** 的数值是待截图/Profiler 标定的参数，不是已验证结论；所有 **NOT_ASSESSED** 项不得在报告外改写成通过。
