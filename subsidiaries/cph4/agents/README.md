# 游戏工作室专家团（Agents Library）

本库收录可经 `task(subagent_name="<id>")` 调度的游戏开发专家代理，覆盖设计、程序、美术、引擎四大面。

## 统计

- **118 个代理**（49 原席位 + 49 Unity 工作室 + 5 Substance + 13 个 3A PBR 全流程席位 + 内置）
- 格式：`codely-air` / `codely-oauth`，每席位 `max_turns=20` / `timeout_mins=20`
- 完整清单见 `GAME-STUDIO-CATALOG.md`

### Unity 工作室席位（`ust-` 前缀，49 个）

来源：[Donchitos/Claude-Code-Game-Studios](https://github.com/Donchitos/Claude-Code-Game-Studios)（42,456★，MIT）
完整工作室层级：创意总监 / 技术总监 / 制作人 / 主程 / 玩法程序 / UI 程序 / 引擎程序 / QA / 发布经理 等。

Unity 专精 5 席：`ust-unity-specialist`、`ust-unity-addressables-specialist`、`ust-unity-dots-specialist`、
`ust-unity-shader-specialist`、`ust-unity-ui-specialist`。
另有 UE 专精 4 席、Godot 专精 5 席。

## 来源

| 批次 | 数量 | 来源 | 许可 |
|---|---|---|---|
| 游戏设计/引擎（21） | 21 | [msitarzewski/agency-agents](https://github.com/msitarzewski/agency-agents) game-development 部门（173,476★） | MIT |
| UI/视觉（6） | 6 | 同上 design 部门 | MIT |
| Blender 工具（1） | 1 | 同上 `blender/blender-addon-engineer` | MIT |
| 美术资产执行（10） | 10 | 本地自写（GitHub 全网无高星现成执行席位） | 本项目 |
| 通用（2） | 2 | `context-min`、`unity-insight`（本机内置） | 本机 |

## 席位总览

### 设计与叙事
`game-designer`（GDD/玩法循环）、`level-designer`（关卡节奏）、`narrative-designer`（剧情）、
`economy-designer`（经济系统）、`game-audio-engineer`（交互音频）

### 美术资产执行
`art-director`（风格圣经/终审）、`concept-artist`（概念设定）、`character-artist`（角色设计）、
`3d-modeler`（建模/拓扑/LOD）、`uv-texture-artist`（UV/PBR 烘焙）、`material-artist`（材质/实例库）、
`lighting-artist`（灯光/GI）、`environment-artist`（模块套件/场景）、`vfx-artist`（粒子/FX）、
`character-animator`（绑定/动画）

### 技术美术与引擎（Unity / Unreal / Godot / Roblox / Blender）
`technical-artist`、`unity-architect`、`unity-editor-tool-developer`、`unity-multiplayer-engineer`、
`unity-shader-graph-artist`、`unreal-systems-engineer`、`unreal-world-builder`、`unreal-technical-artist`、
`unreal-multiplayer-architect`、`godot-*`（3）、`roblox-*`（3）、`blender-addon-engineer`

### UI 与视觉
`design-ui-designer`、`design-ui-finish-gate-reviewer`、`design-visual-storyteller`、
`design-image-prompt-engineer`、`design-inclusive-visuals-specialist`、`design-brand-guardian`

## 安装到本机

代理文件放在 `~/.codely-cli/subsidiaries/cph4/agents/<id>.toml` 即可被 Codely CLI 加载：

```powershell
Copy-Item -Path E:\Flux\subsidiaries\cph4\agents\*.toml -Destination "$env:USERPROFILE\.codely-cli\subsidiaries\cph4\agents\" -Force
```

安装后用 `task(subagent_name="3d-modeler")` 验证可调度。

## 格式说明

```toml
name = "game-designer"
description = "..."
display_name = "Game Designer"
tools = ["glob", "search_file_content", "read_file", "write_file", "replace"]

[prompts]
system_prompt = """..."""
query = "${task}"
inherit_core_system_prompt = false

[model]
model = "codely-air"
auth = "codely-oauth"
wire_api = "chat"

[run]
max_turns = 20
timeout_mins = 20
```

注意：正文含反斜杠（Windows 路径、正则、`\:`）时必须做 TOML 转义，否则代理会静默回退成主会话身份。

配套技能库：`subsidiaries/cph4/skills/README.md`
配套深研：`research/game-dev-mastery/00-MASTER-INDEX.md`
