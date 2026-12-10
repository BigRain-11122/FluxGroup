# 硅基世界 · 动态环境实现回执（2026-12-07 15:39 +08:00）

## 0 结论

在 `m-a4-engine` 工程内实现了 **24 小时昼夜循环、四季日照、晴/雨/雾/雪四态天气、实时方向光阴影**，并产出 64 帧真实引擎渲染矩阵。当前是 **B5/G-TECH 的部分推进**：引擎已编译、真实 3D 场景已建、实机截图已出；但 Profiler、Windows 包、阴影方向定量标定、G-E1–G-E5 判定仍未跑，**B5 仍为 BLOCK，不得标记为 PASS**。

## 1 工程口径

- 引擎：`J:\unity\2022.3.62t15\Editor\Tuanjie.exe`，`m_EditorVersion: 2022.3.62t15`。
- 渲染管线：当前工程 `Packages/manifest.json` 无 URP/HDRP 包，是 **Built-in RP**。
- 与 P2 规格的偏差：P2 文本写 URP2D；本次按用户批准的「内置管线」方案落地，使用 `Light`、`Camera`、`RenderSettings.fog`、`ParticleSystem`、内置 `Standard` 材质，不引入 URP 包、不写自定义 shader。
- 相机：只读取 `CameraContract` 的 55/25/0、ortho13、distance44 常量；`cameraDigest` 保持 `sha256:db601ffa9609f16031dbc9393c0bb3f3b8493ab8107e484e87063e7b4336053a`。
- 数据面：环境时钟/天气/季节都是渲染层状态；未写 `time.json`、`events.jsonl`、`memory.json`、`state.json`；未伪造世界天气事件。

## 2 新增文件与职责

| 路径 | 职责 |
|---|---|
| `silicon-earth/modules/m-a4-engine/project/Assets/Scripts/SiliconEnvironmentController.cs` | 运行时控制器：24h 时钟、太阳/月亮方向、CCT→RGB、四季日出日落与最大高度角、晴/雨/雾/雪、环境光、雾、粒子发射率、季节色乘子 |
| `silicon-earth/modules/m-a4-engine/project/Assets/Editor/SiliconEnvironmentBuild.cs` | 编辑器构建器：建 48m 地面与 9 座块体、方向光、雨/雪粒子、控制器；提供 `CaptureHero` 与 `CaptureMatrix` 两个批处理入口 |
| `silicon-earth/modules/m-a4-engine/project/Assets/Scenes/EnvironmentShowcase.unity` | 真实 3D 演示场景，已加入 Build Settings |

## 3 命令与输出证据

### 3.1 编译与建场

```powershell
& "J:\unity\2022.3.62t15\Editor\Tuanjie.exe" -batchmode -quit `
  -projectPath "K:\Fluxgroup\FluxGroup\silicon-earth\modules\m-a4-engine\project" `
  -executeMethod SiliconEnvironmentBuild.BuildSceneOnly `
  -logFile "K:\Fluxgroup\.codely-cli\tmp\env_build2.log"
```

观察输出：

```text
[SiliconEnv] scene ready: Assets/Scenes/EnvironmentShowcase.unity
Batchmode quit successfully invoked - shutting down!
Exit Code: 0
```

### 3.2 12:00 雨后初晴主图

```powershell
& "J:\unity\2022.3.62t15\Editor\Tuanjie.exe" -batchmode -quit `
  -projectPath "K:\Fluxgroup\FluxGroup\silicon-earth\modules\m-a4-engine\project" `
  -executeMethod SiliconEnvironmentBuild.CaptureHero `
  -logFile "K:\Fluxgroup\.codely-cli\tmp\env_hero.log"
```

观察输出：

```text
[SiliconEnv] hero screenshot: K:\Fluxgroup\FluxGroup\silicon-earth\modules\m-a4-engine\project\Build\EnvironmentShowcase\environment-hero-12-clear-spring.png (314871 bytes)
Batchmode quit successfully invoked - shutting down!
Exit Code: 0
```

人眼复核：1920×1080、真实 3D 块体、方向光硬阴影、暖色顶灯；不是 2D sprite showcase。

### 3.3 64 帧矩阵

```powershell
& "J:\unity\2022.3.62t15\Editor\Tuanjie.exe" -batchmode -quit `
  -projectPath "K:\Fluxgroup\FluxGroup\silicon-earth\modules\m-a4-engine\project" `
  -executeMethod SiliconEnvironmentBuild.CaptureMatrix `
  -logFile "K:\Fluxgroup\.codely-cli\tmp\env_matrix.log"
```

观察输出：

```text
[SiliconEnv] matrix captured: 64 frames in K:\Fluxgroup\FluxGroup\silicon-earth\modules\m-a4-engine\project\Build\EnvironmentMatrix
Batchmode quit successfully invoked - shutting down!
Exit Code: 0
```

矩阵口径：`4 时刻(0/6/12/18) × 4 天气(clear/rain/fog/snow) × 4 季节(spring/summer/autumn/winter) = 64`。
sidecar：`Build/EnvironmentMatrix/matrix-sidecar.json`，`gate="G-E0-capture-not-verdict"`，`renderPipeline="Built-in"`，`engineVersion="2022.3.62t15"`。
sidecar 实测：`cameraDigest=sha256:db601ffa9609f16031dbc9393c0bb3f3b8493ab8107e484e87063e7b4336053a`，`sceneDigest=sha256:649ab3d05ff9fce298b50e831e163c67b212f1f17f8fcf7a7d0ebacc7b3c6ae2`。

人工抽看：`E-00-clear-spring.png` 为夜间暗场，`E-12-snow-spring.png` 可见雪粒子与雾密度变化，昼夜与天气差异不是空字段。

> `Build/` 与 `subsidiaries/media/` 均被 `.gitignore` 排除；截图与 64 帧矩阵是本地证据，不进 git。代码、场景、本回执进 git。

## 4 门状态（严禁冒充 PASS）

| 门 | 状态 | 说明 |
|---|---|---|
| 引擎编译 | PASS | Tuanjie 2022.3.62t15 编译通过并成功退出 |
| 真实场景截图 | PASS | 1920×1080 D3D 实机渲染，非 `-nographics` 空帧 |
| G-E0 矩阵捕获 | CAPTURED，NOT VERDICT | 64 帧与 sidecar 齐；尚未跑自动判定与变异测试 |
| G-E1 阴影方向一致 | NOT_RUN | 未做固定测试柱的逆投影质心标定 |
| G-E2 无双阴影 | NOT_ASSESSED | 未跑组件清单与 projector/caster A/B 图 |
| G-E3 色板稳定 | NOT_ASSESSED | 未跑 64 帧色簇与 albedo digest 稳定性 |
| G-E4 性能 | NOT_ASSESSED | 无 Profiler/Memory 实测 |
| G-E5 时钟确定性 | NOT_ASSESSED | 未跑两次逐字节对比 |
| B5 团结引擎底层 | BLOCK（部分推进） | 已编译/建场/实机截图，但 T 门、Profiler、Windows 包、A1–A10 未过 |

## 5 恢复任务记录

- `等待场景重建日志`：上一次前台 shell 停在 `waiting scene build...`，本次未续等，直接重建并验证场景。
- `后台运行 Qwen v7 批量守护脚本`：已停止，日志显示队列 `pend=0`；本次未重启，避免与当前引擎验证抢资源。

## 6 同批提交

本回执与上述新增脚本、场景、`.meta`、工程设置及当前工作区最新改动同批提交并推送 `origin/main`；主提交号 `5823b0ce1`。推送后运行态心跳文件 `subsidiaries/cph4/fleet/production/supervisor.json` 又被后台任务更新，已随勘误提交单独跟上。
