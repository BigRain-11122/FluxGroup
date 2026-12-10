# 游戏开发技能库（Skills Library）

本库收录游戏美术与研发全链路的 AI Agent 技能，供 Codely CLI / Claude Code / Codex 等 SKILL.md 兼容代理加载。

## 统计

- **319 个技能**
- 79 个通用工程技能（sp-* 31 官方 superpowers / spzh-* 21 中文增强 / wz-* 8 Waza / 本机精选 19）
- 17 个 3A PBR 全流程技能（本地自写，见 `research/game-dev-mastery/07-aaa-pbr-asset-team.md`）
- 122 个 Blender 技能（28 技术流 + 94 专家型）
- 69 个 Unity 专属技能（47 knowledge + 22 middleware/uw）
- 9 个 Substance 3D 技能（本地自写，PBR 全流程）
- 5 个团结引擎专属技能（本地自写）
- 18 个游戏开发通用技能

## 目录结构

| 前缀/名称 | 数量 | 来源 | 许可 |
|---|---|---|---|
| `blender-*` | 28 | [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills)（5,134★，Blender 5.3 专用） | MIT |
| `bs-*` | 94 | [arjun988/blender-skills](https://github.com/arjun988/blender-skills)（6,207★，94 专家技能） | MIT |
| `uk-*` / `uw-*` | 69 | [IdoCohen560/claude-unity-game-studio](https://github.com/IdoCohen560/claude-unity-game-studio)（Unity 知识/中间件技能） | MIT |
| `substance-*` | 9 | 本地自写（GitHub 全网 Substance SKILL.md 均为 0★，无高星现成） | 本项目 |
| `pipeline-*` 等 17 项 | 17 | 本地自写（3A PBR 全流程缺口，依据调研报告 07） | 本项目 |
| `sp-*` | 31 | [obra/superpowers-skills](https://github.com/obra/superpowers-skills)（766★，官方社区） | MIT |
| `spzh-*` | 21 | [jnMetaCode/superpowers-zh](https://github.com/jnMetaCode/superpowers-zh)（8,681★，中文增强） | MIT |
| `wz-*` | 8 | [tw93/Waza](https://github.com/tw93/Waza)（7,688★，工程习惯） | MIT |
| 本机精选 19 项 | 19 | 本机内置（含 5 项量化交易，非游戏域） | 各技能头 |
| `tuanjie-*` | 5 | 本地自写（GitHub 全网无现成团结技能） | 本项目 |
| `create-game-assets` 等 18 个 | 18 | 本机内置 + 社区 | 各技能头 `license` 字段 |

### Unity 专属技能（69）

- `uk-tools-unity-*`：Addressables / Animation / Cinemachine / NavMesh / Object Pooling / Physics / Profiling / ScriptableObjects / State Machine / Test Framework / uGUI / UniTask / VContainer 等 22 项
- `uk-eng-unity-*`：Mobile Optimization 等工程技能
- `uw-*`：Unity 6.2+ 工作流（code review / dependency injection / game feel / network setup / UI Toolkit binder 等 13 项）

入口建议：Unity 任务先读 `uk-tools-unity-<对应主题>`，团结任务先读 `tuanjie-core`（路由到 CLI/URP/锁视角/构建）。

### Blender 技术流（28）

入口技能 **`blender-core`** 路由到全部 27 个专用技能：

- 建模：`blender-hardsurface-modeling`、`blender-sculpting`、`blender-retopology-uv`、`blender-geometry-nodes`
- 材质：`blender-pbr-materials`、`blender-texturing`、`blender-texture-baking`
- 灯光渲染：`blender-lighting-lookdev`、`blender-rendering`、`blender-time-of-day`、`blender-weather-fx`
- 角色：`blender-character-rigging`、`blender-facial-shapekeys`、`blender-animation`、`blender-clothing`、`blender-hair-grooming`
- 场景输出：`blender-environment-kits`、`blender-game-optimization`、`blender-export-pipelines`、`blender-asset-qa`、`blender-pipeline-automation`
- 其他：`blender-addon-development`、`blender-simulation`、`blender-stylized-npr`、`blender-video-editing`、`blender-workflow-recipes`、`blender-scene-setup`

### Blender 专家型（94，`bs-` 前缀）

- 导演/角色：`bs-blender-director`、`bs-blender-modeler`、`bs-character-artist`、`bs-creature-artist`、`bs-environment-artist`
- 风格：`bs-hard-surface`、`bs-anime-style`、`bs-cartoon-style`、`bs-hand-painted-style` 等 20+
- 游戏类型：`bs-genre-shooter` / `rpg` / `soulslike` / `metroidvania-roguelike` / `open-world-sandbox` 等 15 类
- 流程：`bs-animation`、`bs-asset-optimization`、`bs-export-pipeline`、`bs-godot-export`、`bs-compositing` 等

### 游戏开发通用（18）

`create-game-assets`、`game-ai`、`game-ui-ux`、`level-design`、`procedural-gen`、`shader-programming`、
`pixel-art-studio`、`algorithmic-art`、`canvas-design`、`frontend-design`、
`unity-animation`、`unity-build-pipeline`、`unity-csharp-scripting`、`unity-input-system`、
`unity-navmesh`、`unity-physics`、`unity-scriptableobjects`、`unity-tilemap-2d`

## 安装到本机

技能设计为放在 `~/.codely-cli/subsidiaries/cph4/skills/<name>/SKILL.md`。从本库复制：

```powershell
# 全部技能
Copy-Item -Path E:\Flux\subsidiaries\cph4\skills\* -Destination "$env:USERPROFILE\.codely-cli\subsidiaries\cph4\skills\" -Recurse -Force

# 或按类安装
Copy-Item -Path E:\Flux\subsidiaries\cph4\skills\blender-* -Destination "$env:USERPROFILE\.codely-cli\subsidiaries\cph4\skills\" -Recurse -Force
Copy-Item -Path E:\Flux\subsidiaries\cph4\skills\bs-* -Destination "$env:USERPROFILE\.codely-cli\subsidiaries\cph4\skills\" -Recurse -Force
```

## 许可与归属

技能原文来自上述 GitHub 仓库，许可见各技能 `SKILL.md` frontmatter 的 `license` 字段；
本库只做聚合与本地化适配，不修改原作者署名。MIT 许可允许再分发，保留版权声明即可。

配套文档：`research/game-dev-mastery/00-MASTER-INDEX.md`（游戏美术与研发全链路深研总纲）
配套专家团：`subsidiaries/cph4/agents/README.md`
