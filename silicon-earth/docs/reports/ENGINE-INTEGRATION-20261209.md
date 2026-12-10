# 引擎三闸集成回执 · 2026-12-09 深夜

> 执行：集成席（公司生产力机，2022.3.62t19 无头）
> 工程：`silicon-earth/engine`　基线：main（本地领先 origin 16 提交，在飞未提交 97 件）
> 一句话：**编译绿、测试 94/99，5 条红全部落在天气切片，与基线无关。**

---

## 一、闸一：无头编译（`-batchmode -quit -nographics`）

- 退出码 0，`error CS` = **0**
- 在飞 94 件（SiliconToon 后期、SiliconWeather 大气、UGC 街道、地形/水面）全部在场编译通过

## 二、闸二：EditMode 测试（`-runTests -testPlatform EditMode`）

| 口径 | 数字 |
|---|---|
| 总用例 | 99 |
| 通过 | 94 |
| 失败 | 5 |
| 退出码 | 2（红） |

失败 5 条，全在同一模块 `SiliconEarth.Weather.Tests`：

| 用例 | 期望 | 实际 |
|---|---|---|
| `SiliconAtmosphereTests.TransitionIsMonotonic` | ≥0.999 或 0 | 0.0112304688 |
| `SiliconChronosTests.DayLengthVariesWithLatitudeAndSeason` | >12.0 | 12.0 |
| `SiliconChronosTests.TickCrossesMidnightAndAdvancesDay` | 1 | 0 |
| `SiWeatherSnapshotTests.HostFallsBackWithoutInventingWeather` | "cloudy" | "clear" |
| `SiWeatherSnapshotTests.SnapshotWithoutWeatherIsRejected` | null | SiWeatherDay 实例 |

## 三、归因（在飞归属，不是基线缺陷）

全部指向天气切片未提交件：

```
?? silicon-earth/engine/Assets/SiliconWeather/Runtime/SiWeatherSnapshot.cs
?? silicon-earth/engine/Assets/SiliconWeather/Runtime/SiWorldAtmosphere.cs
?? silicon-earth/engine/Assets/SiliconWeather/Runtime/SiAtmosphereVolumeDriver.cs
?? silicon-earth/engine/Assets/SiliconWeather/Tests/EditMode/SiWeatherSnapshotTests.cs
 M silicon-earth/engine/Assets/SiliconWeather/SiliconEarth.Weather.Runtime.asmdef
?? silicon-earth/docs/ATMOSPHERE-STACK-v1.md
?? silicon-earth/engine/Assets/Editor/SiAtmosphereSetup.cs
```

判定：**天气切片退回，不进基线**；其余 94 条与编译结果准予并入。集成席不代改他人在飞文件（R6）。

## 四、顺带修掉的一类假红（今天最贵的问题）

首轮测试 exit=2 时报：

```
error CS2001: Source file '.../_Reference/COZY/.../EditorUtilities.cs' could not be found
error CS0006: Metadata file 'Library/PackageCache/cn.tuanjie.codely.bridge@1.0.96/...dll' could not be found
```

两条都是**陈旧 Bee DAG 缓存**：`Assets/_External/Reference/_Reference/COZY` 目录早已不存在，包清单已升到 `codely.bridge 1.0.97`，而 `Library/Bee/artifacts/1900b0aE.dag/*.rsp` 仍按旧快照抓文件。

处置：删除 `Library/Bee`（可再生缓存，不动源码）→ 重编 → `error CS` = 0，5 条失败退回真实断言失败。

**纪律（写进判据）**：测试闸红先看 `error CS`。编译报"源文件/元数据找不到"且路径指向已删目录或旧版本包 → 先清 `Library/Bee` 重跑，再谈代码问题。否则会把缓存假红当成别人的 bug 去修。

## 五、下一步（等天气写者收口后执行）

1. 天气写者把 5 条断言改绿（或改断言并给出依据，不许为过闸放宽判据）。
2. 集成席重跑三闸：编译 0 error CS → EditMode 99/99 → `FirstStreetBuild.BuildWindows` 出包。
3. 全绿才允许把 97 件在飞件按路径分批提交，禁 `git add -A`。
