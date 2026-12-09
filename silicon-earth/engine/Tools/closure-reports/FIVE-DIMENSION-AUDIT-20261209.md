# 自研五维严审报告（2026-12-09 · 版权化/自主化/科学性/创新性/稳定性）

> 用户令：尤其严审自研的版权化、自主化、科学性、创新性、稳定性。
> 方法：机器闸 + 代码扫描 + 参考值验证，全部给证据；发现问题当场修并复验。

## 一、版权化 — PASS ✅

```
OWN_FILES=34  THIRD_FILES=293  THIRD_NGRAMS_SOURCE=87742
MARKER_HITS=0            ← 无任何第三方标记/复制痕迹
MISSING_ORIGIN_HEADER=0  ← 原创头 100% 覆盖
DUP_WINDOWS=0            ← 无重复代码窗口
VERDICT=PASS
```

- 对照了 87742 个第三方三元组，0 雷同。
- 本轮抓到并修：`SiliconAtmosphereHost.cs` 缺中文原创头（闸判 RISK），已补
  `// 硅基世界原创实现，2026-12-09。`。
- 商业资产使用边界：SW2/COZY/MK Toon 仅按 EULA 使用 + 署名；POLYGON 发布排除（`build_release_filter.py`）。

## 二、自主化 — PASS ✅

扫描自研 Runtime 全部 C#，**零硬依赖**商业资产：
```
DistantLands | CozyWeather | StylizedWater  →  0 命中
```
- 水面/天空/地形/建筑/角色/植被全部走自研 SiliconToon shader。
- 移除 COZY 后系统仍完整可跑：`SiliconAtmosphereHost` 自带 Chronos（时间/四季）+ 光照 + 雾 + 气候；
  粒子优先读自研内核，COZY 只作可选数据源。
- SW2 仅作水面 shader 缺失时的 fallback。

## 三、科学性 — PASS ✅（本轮新增机器验证）

新增两条**真实天文参考值**断言（原有 0..24h 范围检查是恒真的）：

| 断言 | 参考值 | 结果 |
|---|---|---|
| 赤道春分昼长 | 12.0h | ✅ PASS |
| 31.2°N 夏至昼长 | 14.0h（标准公式 14.03h） | ✅ PASS |

其他科学正确性核对：
- 太阳赤纬 `23.44·sin(2π·yearPhase − π/2)`：yearPhase 0→冬至、0.5→夏至 ✅
- 太阳高度 `asin(sinφ·sinδ + cosφ·cosδ·cosH)` ✅
- 昼长 `24·acos(−tanφ·tanδ)/π` + 极昼极夜分支 ✅
- Gerstner 深水色散 `ω=√(gk)` ✅
- xorshift32（13/17/5）✅
- 季节 `FloorToInt(DayIndex/7)%4` ✅

⚠️ 已知不达标：CPU/GPU 波场仍不同源（C3-3 已诚实标注"未验证"，需 GPU 读回比对）。

## 四、创新性 — PASS ✅（可核验的超越点）

| 创新点 | 商业资产做不到 | 机检证据 |
|---|---|---|
| 可注入时钟 + 快照回放 | COZY 强绑系统时钟 | `ISiSystemClock`/`SiClockSnapshot`；E2E 有回放断言 |
| 确定性天气种子 + 负控 | 商业多为随机 | `FORECAST_DETERMINISTIC` + `FORECAST_SEED_SENSITIVE`（不同 seed 必须不同序列） |
| 统一色板 + 季节色调一体化 | 材质各自配 | `SiliconSeasonTint` 在 Core 单点定义 |
| 单一波场自检 | 商业无 | 解析法线 vs 数值梯度 285 点 0.00° |
| 通道级天气过渡 + 气候因果链 | 商业为整体混合 | E2E 雨→wetness 升、雪→snowCover 升 |
| 百万在线接口边界 | 无 | `ISiNetTransport`/`ISiAssetProvider`/`ISiTelemetry` |

## 五、稳定性 — PASS ✅（本轮修 5 处）

| 问题 | 修法 |
|---|---|
| `SiliconWeatherParticles` 每帧 `Camera.main` | 缓存 `_cam` |
| `SiFoliageInteractor` 每帧 `Camera.main` | 缓存 `_cam` |
| `SiPlanarReflection` 每帧 `Camera.main` | 缓存 `_srcCam` |
| `SiliconWaterSample` 无波场时每帧 `FindObjectOfType` | 2s 重试节流 |
| `SiliconAtmosphereHost` 缺原创头 | 补声明 |

前几轮已修：PropertyToID 缓存、`DestroyObj` 分模式销毁、RT/相机重复创建、单例守卫、
SafeNormalize 防 NaN、测试探针不上架、门禁 ExitCode + 回执新鲜度。

## 六、最终闭环

```
版权闸 VERDICT=PASS  (34 own / 293 third / 0 marker / 0 missing header / 0 dup)
cs=0  shaderErr=0
[SI-E2E] RUN=1/2/3  PASS=55 FAIL=0
[SIBATCH] FINAL verdict=PASS shaderErrors=0 passRuns=3
```

## 七、诚实标注（仍未达标）

1. CPU/GPU 波场不同源（C3-3 需 GPU 读回）。
2. 无雷电事件、无天气音效。
3. 水体与建筑无季节变化（只有地面/植被有）。
4. 旧 `SiliconClock` 仍在 `SiliconWeatherSystem` 内（主场景不用但未删）。
5. 水面附加光未加。
