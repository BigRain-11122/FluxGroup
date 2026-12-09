# 俯视角游戏相机参数调研 v1

> 日期：2026-12-01
> 目的：为地块工坊的相机定参，要求"魔兽/星际那种感觉"。
> 证据等级：★★★ 源码/官方数据 · ★★ 官方文档 · ★ 社区共识/推断

---

## 一、结论（先看这个）

| 游戏 | 俯角 (Pitch) | 垂直 FOV | 投影 | 距离 | 证据 |
|---|---|---|---|---|---|
| **星际争霸 2** | **56°** | **27.8°** | 透视 | 34（初始） | ★★★ CameraData.xml |
| **魔兽争霸 3** | **56°** | 50°（编辑器） | 透视 | — | ★★★ HiveWE 源码 |
| **Dota 2** | ~56-60° | 可调 | 透视 | 可调 | ★★ 编辑器可设 |
| **英雄联盟** | ~56° | 窄（估 30-35°） | 透视 | — | ★ 推断（Dota→LoL 传承） |
| **王者荣耀** | ~55-60° | 较广 | 透视 | — | ★ 推断 |
| **红警 2 / OpenRA** | 26.57°（等距 2:1） | — | **正交** | 缩放 1x~2x | ★★★ OpenRA 源码 |
| **红警 3** | ~45-50° | — | 透视 | — | ★ 推断 |

**两条硬结论：**

1. **欧美 3A 工作室 RTS 的俯角是 56°**，War3 和 SC2 完全一致（不是凭感觉，是两份源码）。
2. **FOV 很窄（27.8°）**，不是常见的 50-60°。窄 FOV + 中距离 = 物体大、透视压缩明显、视野紧凑。这是"星际感"的真正来源。

---

## 二、星际争霸 2（★★★ 官方游戏数据）

来源：`SC2Mapster/SC2GameData` → `mods/core.stormmod/base.stormdata/GameData/CameraData.xml`

```
<CCamera default="1">
  <FieldOfViewMin  value="6.800000" />
  <FieldOfViewMax  value="120.000000" />
  <FieldOfViewIncrement value="1.875000" />
  <DistanceMin value="0.001000" />
  <DistanceMax value="400.000000" />
  <PitchMin value="270.000000" />
  <PitchMax value="90.000000" />
  <PitchIncrement value="5.000000" />
  <YawLeft  value="-45.000000" />
  <YawRight value="45.000000" />
  <YawMax value="360.000000" />
  <ParamInitial index="FieldOfView" value="27.799999" />
  <ParamInitial index="Distance" value="34.000000" />
  <ParamInitial index="Pitch" value="56.000000" />
  <ParamInitial index="Yaw" value="180.000000" />
</CCamera>
```

爬升/拉近档位（越近俯角越低）：

| Distance | Pitch |
|---|---|
| 34（初始） | 56° |
| 30 | 52° |
| 26 | 48° |
| 22 | 44° |
| 18 | 40° |
| 44 | 56° |
| 54 | 56° |

**要点**：拉近时相机压低（40°），拉远时保持 56°；FOV 固定在 27.8° 左右。

---

## 三、魔兽争霸 3（★★★ 开源实现源码）

来源：`stijnherfst/HiveWE` → `src/base/camera.ixx`

```cpp
float fov = 50.f;                 // 编辑器相机
float vertical_angle = -0.977f;   // ≈ -56°  （弧度量）
glm::mat4 projection = glm::perspective(glm::radians(fov), aspect_ratio, ...);
```

地图相机格式（`war3map.w3c`，`src/base/game_cameras.ixx`）：

```cpp
f32 angle_of_attack;   // 俯角
f32 distance;
f32 fov;
f32 far_z, near_z;
f32 local_pitch, local_yaw, local_roll;
```

War3 地图里 `angle_of_attack` 默认 304°，按 360−304 = **56°** 俯角解读，与 SC2 一致。

**注意**：`fov = 50` 是 **HiveWE 编辑器**相机，不是游戏内相机。游戏内更接近 SC2 的窄 FOV。

---

## 四、红警系列（★★★ 开源实现源码）

来源：`OpenRA/OpenRA` → `OpenRA.Game/WorldViewportSizes.cs`

```csharp
public readonly float DefaultScale = 1.0f;
public readonly float MaxZoomScale = 2.0f;
public readonly int MaxZoomWindowHeight = 240;
public readonly Size MinEffectiveResolution = new Size(1024, 720);
```

**结论**：红警 2 是 **2D 等距（菱形 2:1，俯角 26.57°）+ 正交投影**，靠缩放（1x~2x）而不是真实相机角度。建筑有垂直拉伸制造"高度感"，但地表没有透视。

这解释了为什么红警看起来"平"——它本来就是 2.5D 平面拼贴。

---

## 五、LoL / 王者荣耀（★ 推断，无公开数值）

这两个是闭源 3D 客户端，没有像 SC2 那样的公开数据文件。

可推断的链条：
- **Dota 1 是 War3 地图** → 沿用 War3 相机（56°）
- **Dota 2 / LoL 团队大量来自 War3 mod 社区** → 相机观感一脉相承
- 社区长期共识：LoL 俯角约 55-56°，FOV 比 SC2 略宽（视野更大，适合 16:9 与团战观察）

**王者荣耀**：手机横屏，为了在小屏上看到更多战场，通常 FOV 更广、俯角 55-60°。

**这些是推断，不是实测。**如果需要精确值，只能逆向客户端渲染参数。

---

## 六、对本项目（地块工坊）的映射

原来的错误：用了 HiveWE 编辑器相机的 **FOV 50°**，物体显得小、透视散、画面空。

按 SC2 真参数调整为：

| 参数 | 原值 | 新值 | 依据 |
|---|---|---|---|
| pitch | 56° | **56°** | SC2 / War3 一致 |
| fov（垂直） | 50° | **30°** | SC2 27.8°，略放宽便于编辑 |
| 投影 | 透视 | 透视 | SC2/War3 均为 perspective |
| 缩放 | dist 线性 | dist 线性 | 对应 SC2 Distance 档位 |

**视觉预期**：物体更大、视野更紧凑、透视压缩更明显，接近 RTS 观感。

---

## 七、可调区间（给后续做"镜头预设"用）

| 预设 | pitch | fov | 用途 |
|---|---|---|---|
| 星际/魔兽 | 56° | 28-30° | 主视角，RTS 感 |
| 拉近作战 | 44-48° | 28-30° | 看细节（SC2 近档） |
| 战术俯瞰 | 62-70° | 28-32° | 看路网结构 |
| 红警式等距 | 26.57° | 正交 | 怀旧 2D 风格 |

---

## 八、对照图与定格（M38 · 2026-12-03）

文字参数只到"建议值"，定视角要看得见。M38 用同一批 8 件体素模型（`tools/voxel-models.mjs`）、
同一 yaw、同一单格，只改 pitch 各出一张 sheet：

| 图 | pitch | 深度压缩 sin | 高度压缩 cos | 观感 |
|---|---|---|---|---|
| `assets/voxel/camera/sheet-56.png` | 56° | 0.829 | 0.559 | 地面铺得开、立面还立得住——RTS 主视角 |
| `assets/voxel/camera/sheet-40.png` | 40° | 0.643 | 0.766 | 立面更高、地面被压窄，近档看细节合适，铺图会挤 |

**定格结论**：主视角 56° 不变（与表 §七 一致），40° 只作近档/特写。依据与数据留在
`work/loop/PROCESS-LEDGER.md` R46；重出图 `node tools/camera-sheet.mjs`。

