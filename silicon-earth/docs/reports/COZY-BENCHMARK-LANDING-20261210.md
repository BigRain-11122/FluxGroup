# Cozy 对标落地记录 · SiliconWeather（2026-12-10）

> 依据：`docs/reports/COZY-DEEP-DIVE-20261210.md`。性质：clean-room 落地，只借鉴通用思路，不复制 Cozy 代码/变量/ID/资产。

## 1. 本批落地范围（一条路径：世界权威 → 客户端呈现）

| 能力（对标思路） | 自研实现 | 文件 |
|---|---|---|
| 五阶段有序帧管线 | `SiFrameStage.Reset→Decide→Blend→Propagate→Dispatch`，`SiWeatherFrame.Tick` 固定顺序 | `engine/Assets/SiliconWeather/Runtime/SiWeatherFrame.cs` |
| 连续权重 + crossfade | 快照 kind→六通道权重；目标不变不重算，smoothstep 过渡，归一化防漂移 | 同上 `FromRegion/Tick/Normalize` |
| 主导态事件边沿 | `DominantChanged(from,to)` 按**目标态**触发一次，中间过渡不重复报 | 同上 `Tick/Decide` |
| 统一 FX 权重契约 | `ISiWeatherEffect.ApplyWeather(SiWeatherWeights)` + `SiWeatherFxBus.Register/Unregister/Dispatch` | 同上 |
| 权威宿主接线 | `SiWorldAtmosphere` 持有 frame + bus；`Update` 与 `SetHour/SetRegion` 都先 Tick→Dispatch→Apply | `SiWorldAtmosphere.cs` |
| 粒子接权威 | `SiliconWeatherParticles` 实现 FX 契约，在 `Start` 注册到 `SiWorldAtmosphere.Fx`，旧宿主仅作无权威场景回退 | `SiliconWeatherParticles.cs` |
| 后处理接同一权重 | `SiAtmosphereVolumeDriver` 改读 `atmosphere.Weights`，不再直读瞬变快照 | `SiAtmosphereVolumeDriver.cs` |
| EditMode 断言 | 阶段顺序、crossfade 单调且归一化、事件只发一次、未知 kind 回退、FX 总线分发 | `Tests/EditMode/SiWeatherFrameTests.cs` |

## 2. 明确不做（本批边界）

- 不改 `Assets/_External/Vendor/ThirdParty/VFX/COZY/**` 任何文件。
- 不引入 `CZY_*` shader ID、Cozy 类名、Cozy profile/asset。
- 不改世界侧 `modules/m-w2-clock/weather.py`；天气仍是世界权威按 day 复算，客户端不抽签。
- 不做全局写者收敛（6 个写者→1 个）：该项涉及旧宿主/桥的运行时职责，风险大于本批收益，留待 A/B 实测后单独一批。
- 不做 Perennial/Transit 曲线、月相、体积雾、音频总线：属内容层扩展，不是当前体验断点。

## 3. 验证状态（实测，不冒充全绿）

- 静态自检：5 个改动文件大括号配对正确；本批改动文件第三方类型/GUID 零引用；`verify_clean_build.py --self-test` PASS。
- 隔离断言：`D:\FluxGroup-store\local\build\si-weather-frame-harness` 以 dotnet 直接编译真实 `SiWeatherFrame.cs` + `SiWeatherWeights` + `SiWeatherRegion`，10/10 PASS（含 crossfade 单调、归一化、主导态只报一次、FX 总线注册/退订）。
- 整工程编译：团结 2022.3.62t19 `-batchmode -runTests -testPlatform EditMode`，日志 `engine/Logs/si-weather-frame-final.log`：`OURS_CS_ERRORS=0`。
- 阻塞（非本批改动）：`engine/Assets/Editor/SiStreetCornerBuilder.cs:106` 有 3 条 `CS1503 out bool → out string`，该文件是并行会话 19:58 新建的未跟踪文件；它导致整工程编译在测试执行前中止。未修改该文件。
- 版权闸：`verify_clean_build.py` 全量判 FAIL，G2 命中 `Assets/Art/PolygonToon/**` 的既有路径；不在本批修改清单内，未擅自清理。
- `git diff --check`：rc=0（只有并行文件的 LF/CRLF 提示，无空白错误）。
- 待动态验收：同机位 06/12/18/00 时点与晴→雨切换的实际画面/粒子；GUI Play 帧时间；等并行编译错归零后重跑完整 EditMode。

## 4. 已知风险与回退

- 天气 crossfade 默认 12 秒；`SiWorldAtmosphere.weatherTransitionSeconds` 可调，设 0.1 秒近似原瞬切行为。
- `SiliconWeatherParticles` 仍带 `[RequireComponent(SiliconWeatherSystem)]`（旧场景兼容），不影响权威总线路径。
- 若 EditMode 红：优先看 `SiWeatherFrameTests` 断言与 `SiWorldAtmosphere.Weights` 是否为空；回退点是本批 5 个文件的改动前版本，未触碰场景/third-party。
