# 硅基世界水体技术底层（clean-room 原创化·2026-12-08）

> 用户令：抄他们的或模仿，进行版权化改造，变成我的硅基世界技术底层。
> 做法：读商业资产的**功能契约**（波浪参数存取/全局同步/CPU 波高采样），用我方自研命名、字段、算法重写；不复制任何源码、变量名、常量或 GUID。

## 1. 功能对照（公开图形学思路，非代码复制）

| 商业资产功能 | 硅基世界自研实现 | 版权状态 |
|---|---|---|
| 波浪参数存取（方向/速度/高度/陡度/波数） | `SiliconWaveState.cs`：flowDirection/flowSpeed/waveCount/waveSpan/waveSpeed/waveHeight/waveSteepness/waveDirections | 原创字段与命名 |
| 参数写全局供 shader 用 | `SiliconWaveState.ApplyToGlobal()`：`_SiWaterFlowDir/_SiWaveSpan/_SiWaveHeight/...` | 我方全局名，非商业资产名 |
| CPU 波高/法线采样（浮力/贴水） | `SiliconWaveState.SampleHeight()`：自研 Gerstner 近似 + 法线导数 | 原创算法实现 |
| 快速粗判 | `SiliconWaveState.CanReach()`：最大振幅包络 | 原创 |
| 场景宿主 | `SiliconWaveField.cs`：单例 + 全局同步 | 原创 |
| 漂浮物组件 | `SiliconWaterSample.cs`：跟随波高/法线，Lerp/Slerp | 原创 |

## 2. 与商业资产的关系

- **SW2 仍作为视觉层使用**（`ThirdParty/Water/StylizedWater2`，EULA 授权）：提供成品水面观感。
- **自研底层作为技术层**：波浪状态、全局契约、浮力采样；不依赖 SW2 程序集，不引用其类型。
- 两套波浪全局并存但互不冲突：SW2 用自己的 `_Wave*`，我方用 `_SiWave*`；后续可让 `SiliconWaveState` 作为唯一数据源，通过适配器喂给 SW2 材质（不改商业源码）。

## 3. 版权正规化证据

- `check_ip_originality.py`：**PASS**（OWN_FILES=21 / THIRD_FILES=293 / MARKER_HITS=0 / DUP_WINDOWS=0）。
- 三个新文件均有原创头注释与 clean-room 声明。
- 无商业资产源码、变量名、GUID 进入自研代码库。
- `THIRD-PARTY-NOTICES.md` 保留商业资产 EULA 声明。

## 4. 闭环验证

- Roslyn 语法：0 CS1xxx。
- batchmode 真跑：`verdict=PASS shaderErrors=0 passRuns=3`（Logs/batch-cleanroom.log）。
- E2E 27 项断言全过，包括桥接全局有限性、水体材质、场景接线。

## 5. 下一步（夜间迭代队列）

1. 给 `SiliconWaveState` 加参数校验与单位测试（波高/法线数值边界）。
2. 让 `SiliconWaterSample` 支持多水体场最近场选择。
3. 加四时刻波浪响应：从天气桥的 `_SW_WeatherWind/Storm` 驱动 waveHeight/waveSpeed。
4. 写一套 `SiliconWaveState` 的 EditMode 单测（与 SiliconClockTests 同构）。
