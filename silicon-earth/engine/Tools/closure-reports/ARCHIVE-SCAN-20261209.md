# 自研重复件归档复核（2026-12-09 01:3x）

## 结论

ITERATION-STATUS 待办 4（归档 SiliconToon_Water / SiliconWaterCore / WeatherDirector /
WeatherParticles）**撤销**：前两个是活跃依赖，后两个盘上已不存在。不归档、不删任何文件。

## 引用扫描证据（grep SiliconWaterCore|SiliconToon/Water|SiliconToon_Water）

- `Assets/SiliconToon/Shaders/Includes/SiliconWaterCore.hlsl`
  - 被 `Assets/SiliconToon/Shaders/SiliconWaterSurface.shader` L51 include（C3 主水面，clean-room 核心）。
  - 被 `Assets/SiliconToon/Shaders/SiliconToon_Water.shader` L73 include（旧水面）。
  - 判定：**活跃依赖，绝不归档**。
- `Assets/SiliconToon/Shaders/SiliconToon_Water.shader`
  - 被 5 个 Editor 工具引用：`SiToonPlaySlices.cs`（出片）、`SiToonWaterProof.cs`（验收）、
    `SiToonLinearize.cs`、`SiToonVerifyAll.cs`、`SiliconClosureRunner.cs`（闭环 runner）。
  - 被 `SiliconVisualCapture.cs` 作为 fallback（`Shader.Find("SiliconToon/Water")`）。
  - 判定：**活跃依赖，归档会导致 5 个工具失效**，保留。
- `WeatherDirector` / `WeatherParticles`：glob `Assets/**/{...}*` 无命中，盘上已不存在，无需动作。

## 纪律

按"有引用则保留并说明，零引用才归档（移动不删）"处理。此次是过时待办，不是真冗余，
所以连移动都不做——避免无谓破坏已验证的工具链。已同步修订 ITERATION-STATUS.md。
