# COZY Stylized Weather 3 v3.6.23 — 科学判断（2026-12-08）

## 包身份
- 源包：`MISC-049`，381MB，`COZY Stylized Weather 3 v3.6.23`。
- 真身=UPM 包 `com.distantlands.cozy.core`（package.json 齐全，unity 2022.3，自带 URP samples）。
- 落地现状：`Assets/_External/Vendor/ThirdParty/VFX/MISC-049/Packages/com.distantlands.cozy.core/`（解包器按 `Packages/` 接受，绕过 manifest 直接落盘）。

## 事实判定
1. **URP 兼容=原生**：22 个 Runtime shader 全是 `RenderPipeline=UniversalPipeline`，include 全指向 URP 14.2.0-t1 官方 ShaderLibrary；`Samples~/Fog Cards (URP)` 是 URP 专用。无需自写转换。
2. **团结 HLSL 后缀坑**：Runtime shader 有 865 处 `1.0f` 类字面量 → 体素线实证团结 2022.3 会报 `unexpected token`，**需实测确认**；若报，则定点剥离后缀，不全量替换。
3. **依赖解析**：asmdef 引用 8 个 GUID，2 个命中 URP Core/Universal Runtime；3 个命中包自身三个 asmdef；剩 3 个（b3763d/d60799/c510c1…）需实验确认是否编译期必需。
4. **脚本状态**：133 个 `.cs` 被禁用为 `.cs.bak`（76 Runtime + 56 Editor + 1 samples）。天气核心 `CozyWeather`/`CozySystem` 全在里面 → **不恢复=整包不可用**。
5. **外部依赖**：源码仅需 URP + UI + UIElements + 少量 TMPro（sample，manifest 已有）；无 Amplify/Odin 编译依赖。

## 落地方案（按优先级）
- **方案 A（首选·受控实验）**：恢复 Runtime + Editor 脚本 → 无头编译 → 按 CS 错误定点修（缺类型补 stub 或禁可选模块）→ 编译干净后保留。
- **方案 B（若 A 失败）**：只恢复 Runtime 核心脚本（天气系统可用），Editor 脚本永久禁用（用 prefab/API 配置，牺牲面板）。
- **方案 C（兜底）**：Runtime 也编译时，逐个禁用冲突模块保核心链路，目标是 `CozyWeather` 可挂载并驱动云/雨/时间。

## 验收
- `CS_ERRORS=0` 且 `SHADER_ERRORS=0`（团结 2022.3.62t19 无头）。
- `CozyWeather.cs.bak` 恢复、可挂载；URP shader 全编译通过。
- 不引入 demo 场景资源到生产场景。
