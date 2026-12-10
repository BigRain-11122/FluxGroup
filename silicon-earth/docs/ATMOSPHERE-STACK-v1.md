# 硅基世界 · 大气栈 v1（昼夜 / 四季 / 天气 / 动态光影 / 光追）

> 2026-12-09 · 对象：`engine`（团结 2022.3.62t19 / URP 14.2.0-t1）+ 世界侧 `modules/m-w2-clock`。
> 口径：**基于 URP、整合已有、跟世界结合**。不换 HDRP，不自写第二套天气/天空，不做客户端发明的世界状态。

---

## 一 三层分工（谁是权威，谁只呈现）

| 层 | 是谁 | 负责 | 明确不做 |
|---|---|---|---|
| 世界权威 | `modules/m-w2-clock/weather.py` + `m-f2-service/src/region_view.py` | 按 `day` 复算四季/日出日落/九区天气（纯函数、可复算） | 不读时钟、不随机、不写盘 |
| 客户端口径 | `Assets/SiliconWeather/Runtime/SiWorldAtmosphere.cs` | 读快照 weather → 24h 天光、雾、雪、湿地面、`_SW_*` 全局 | 不抽签天气，不反向写世界 |
| 渲染执行 | **COZY 3.6.23**（天空/云/雾/大气散射）+ **URP 后处理**（ACES/Bloom/白平衡/暗角）+ **团结 TuanjieGI** | 出画面 | 不持有天气口径 |

一句话：**世界说今天下雨，客户端才能下雨**；客户端只决定"这场雨怎么好看"。

## 二 世界侧（已落地）

`weather.py`（纯函数，复用世界既有 xorshift32 语义，不引入新轮子）

- `season_of(day)`：365 天 / 四季 91 天（冬季 92 天，因 365=91×4+1）
- `solar(day)`：赤道 12h 基准 + 季节偏摆 4h（春/秋分 12h，夏至 16h，冬至 8h）
- `region_weather(day, region)`：季节权重表抽签 → clear/cloudy/rain/snow/fog/storm + 强度
  → 摊成 cloud/rain/snow/fog/storm/wind/wetness/snow_cover/temperature 通道
- 九区气候基座：`REGION_CLIMATE`（产能洲热干、能量洲冷、法规洲多雾、边境干热…），结构位推导，不指涉现实地理
- 冬季不出 rain、夏季不出 snow（有测试断言）

**入口**：`python modules/m-w2-clock/weather.py <day> --pretty`
**契约**：`region-view.json` 增加 `weather`（加法；`schema_version` 仍为 1，客户端用 JsonUtility，未知字段容忍）
**测试**：`python -m unittest modules.m-w2-clock.tests.test_weather`（12 项，含确定性/边界/四季约束/CLI UTF-8）

## 三 引擎侧（已接线）

| 文件 | 作用 |
|---|---|
| `Assets/SiliconWeather/Runtime/SiWeatherSnapshot.cs` | 解析 `weather` 块（与 `RegionView` 同一套路径候选），缺块时明确报错不伪造 |
| `Assets/SiliconWeather/Runtime/SiWorldAtmosphere.cs` | 世界天气 → 太阳方位/色温/强度、雾、云、`_SW_SnowCover`/`_SW_Wetness2`/`_SW_Season` |
| `Assets/SiliconWeather/Runtime/SiAtmosphereVolumeDriver.cs` | 小时+天气 → 曝光/饱和/对比/Bloom/暗角/白平衡（只改运行时副本） |
| `Assets/SiliconWeather/Integrations/Cozy/SiCozyDriver.cs` | COZY 时间由世界时钟反向覆盖（不写盘资产）、天气走 manual 模式换档、温度用偏置注入 |
| `Assets/Editor/SiAtmosphereSetup.cs` | 幂等接线：建 `Si_Runtime` 后处理档、开 TuanjieGI、装 COZY、挂组件、存场景 |

历史组件处理：`SiliconAtmosphereHost.driveSunlight=false`、`SiClimateVisualBridge.autoUpdate=false`
——两个宿主同时写 `_SW_*` 会按帧序互相盖，表现为画面抽搐。

## 四 光追路线（URP 内的真实能力，非 HDRP）

团结 URP 自带两级能力，均已确认存在于本工程包缓存：

1. **TuanjieGI**（`com.unity.modules.tuanjiegi`）：实时 GI + 屏幕追踪 + 反射，
   Volume 组件 `Tuanjie Global Illumination`（已加进 `Si_Runtime`）；
   资产开关 `m_EnableTuanjieGI`（Ultra/High/VoxelForge 已开，Low/Medium 保持关）。
2. **UniversalRayTracing**（core 包 `Editor/UniversalRayTracing/` + `DXRClosestHit`）：DXR 加速结构，
   本机 RTX 4070 SUPER 支持。**尚未接线**，见 §六。

第三方候选（MIT，已调研，按收益/成本排序，未引入）：
`jiaozi158/UnityPhysicallyBasedSkyURP`（动态天空反射+环境光）、
`jiaozi158/UnitySSGIURP`（屏幕空间 GI）、
`CristianQiu/Unity-URP-Volumetric-Light`（体积光，有 Steam 发行背书）、
`sinnwrig/URP-Fog-Volumes`（局部雾体）。
引入前提：先跑通体积光与 GI 的 RT 预算，再决定是否替换 COZY 天空。

## 五 复跑命令

```powershell
# 世界侧
python -m unittest modules.m-w2-clock.tests.test_weather
python modules/m-f2-service/src/region_view.py | python -c "import sys,json; d=json.load(sys.stdin); print(d['day'], d['weather']['season'])"

# 引擎侧（无头；先确认没有别的会话占着工程）
& "D:\Tuanjie\Editors\2022.3.62t19\Editor\Tuanjie.exe" -batchmode -nographics -quit `
  -projectPath "D:\FluxGroup\silicon-earth\engine" -logFile "D:\FluxGroup\silicon-earth\engine\Logs\si-atmos-compile.log"
& "D:\Tuanjie\Editors\2022.3.62t19\Editor\Tuanjie.exe" -batchmode `
  -projectPath "D:\FluxGroup\silicon-earth\engine" -executeMethod SiAtmosphereSetup.Run `
  -logFile "D:\FluxGroup\silicon-earth\engine\Logs\si-atmos-setup.log"
```

判据：编译日志零 `error CS`；setup 日志 `VERDICT=PASS`；`Si_Runtime.asset` components ≥ 5 且含 TJGI。

## 五 风格化改造（CEO 令 2026-12-10「团结底层有的可以用，但要风格化改造」）

原则：**引擎能力照用，出画必须是我们的卡通语言**，不许变成物理写实。

| 层 | 反写实的做法 |
|---|---|
| 色调映射 | Tonemapping 固定 **Neutral**（ACES 会洗掉平涂的干净色块） |
| 卡通收口 | 复用并行线已建的 `Hidden/SiliconToon/Post`（亮度色阶量化保色相 + 冷暖分离 + 抬暗部 + 径向色差 + 高度雾），**不另写一套** |
| 昼夜 | 四相位关键帧（黎明/白天/黄昏/夜晚）而不是连续物理曲线；夜晚色阶更少（4 档，更块面）、白天更多（6 档） |
| GI | TuanjieGI 四路权重（直射/天光/自发光/间接）按相位**染色**：白天近中性、黄昏偏橙、夜晚偏冷紫，避免中性灰反弹把卡通染成照片 |
| 雾 | 后处理的雾色直接取天际线色，不另配色卡（防"天是蓝的、雾是灰的"） |
| 天气 | 阴雨叠加压曝光/降饱和/放大 Bloom（湿地面反光），不改相位档本身 |

**档案合并**：原本我另建了 `Si_Runtime.asset`（ACES），与并行线的 `Si_ToonBase`（Neutral）会抢 Tonemapping。
现统一到 **`Si_ToonBase`**：`Si_Runtime` 已删，接线工具改成"只补缺不清空"（往 `Si_ToonBase` 上加 TJGI），
场景全局 Volume 指向它。

**关键实证**：URP 相机的 `renderPostProcessing` **默认 false**——不开它，Volume 里的相位档与卡通收口
在游戏里完全不生效（同一机位开关前后：亮度 0.3884 → 0.3603，且画面出现明显色阶块面）。
接线工具已把 Main Camera 的后处理开关设为 true 并随场景保存。

## 五点五 实测记录（2026-12-10 凌晨）

| 项 | 结果 | 证据 |
|---|---|---|
| 世界侧测试 | **12/12 PASS**，rc=0 | `python -m unittest modules.m-w2-clock.tests.test_weather` |
| 快照导出 | rc=0，`weather` 存在，9 区，`weather.regions` 是数组 | `region_view.py` 直跑 |
| 无头编译 | **0 error CS** | `Logs/si-atmos-compile.log` |
| 接线工具 | **VERDICT=PASS**（volume 6 组件含 TJGI；`SetTuanjieGIEnabled(true) -> enableTuanjieGI=True`；Ultra/High/VoxelForge 开、Low/Medium 关；场景已存） | `Logs/si-atmos-setup.log` |
| 离屏取证 | day=885 summer，7 张图 PASS（含亮度标准差判据） | `subsidiaries/cph4/tools/closure-reports/atmosphere-20261210/` + `report.json` |

实测亮度（1600×900，同机位）：06:00 0.354 / 09:00 0.387 / 12:00 0.388 / 18:00 0.361 / 00:00 0.266；
雨天取样（R03，世界当天本来是雨）标准差 0.041 明显低于晴天 0.117 —— 雾把街区压掉了。

**本轮踩到的两个坑（写下来免得复发）**

1. **相机取景方向写反**：`pos = center - dir*d` 把相机放到地面以下，拍出来整屏天空色。
   正法 `pos = center + dir*d` 再 `LookAt(center)`。
2. **截图为空却判 PASS＝假绿**：只判"字节数>20k 且平均亮度>0.01"，整屏纯色也通过。
   现在加**亮度标准差 > 0.02** 做负控——没有它，上面那 6 张空图会全部判绿。

另：并行会话的 `SiToonPostContract.cs` 有 CS0165 把工程编红，我只补了 `out var tm` 的先声明
（语义不变），否则本线无法编译验证。

## 六 未验证（不许当已完成）

1. **画面**：本轮只做到编译绿 + 场景接线 + 资产落盘，**没有出图**——批处理 Play 只有 ~0.07fps（12-04 判例），
   需要窗口编辑器或 CEO 肉眼确认 06:00/12:00/18:00/00:00 四时点与雨天。
2. **COZY 天气档映射**：雪走"低温 + 降水档 + CZY_SnowAmount"，未实测雪粒子是否为雪而非雨。
3. **TuanjieGI 视觉与预算**：开关已置位，但 GI 效果、帧时间、显存占用全部未测。
4. **世界侧耦合到居民行为**（O2 判据）：weather 尚未接入 `m-p1-resident` 的 intent 分布，属下一步。
5. 九区气候基座是设计值，未做气候学复核。
