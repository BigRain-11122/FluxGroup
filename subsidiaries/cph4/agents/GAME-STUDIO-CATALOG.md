# 游戏工作室专家团（Game Studio Agency）

来源：`msitarzewski/agency-agents` · game-development 部门 · MIT 许可
星数：173,476★ / 28,388 fork（2026-12-07 核实）
安装日期：2026-12-07
格式：`codely-air` / `codely-oauth` · 每席位 `max_turns=20` · `timeout_mins=20`

调用方式：`task(subagent_name="<下方 ID>")`

## 通才设计席位（6）

| ID | 名称 | 职责 |
|---|---|---|
| `game-designer` | Game Designer | 系统与机制架构：GDD 编写、玩家心理、经济平衡、玩法循环 |
| `level-designer` | Level Designer | 关卡布局、节奏曲线、引导、遭遇战设计 |
| `narrative-designer` | Narrative Designer | 世界观、剧情结构、分支对话、角色声音 |
| `economy-designer` | Economy Designer | 经济系统、通胀控制、货币流与消耗回收 |
| `game-audio-engineer` | Game Audio Engineer | 交互音频、动态配乐、空间音效、混音总线 |
| `technical-artist` | Technical Artist | 美术-程序桥梁：着色器、管线、性能预算、LOD |

## 引擎专精席位（15）

### Unity（4）
- `unity-architect` — Unity 架构师：项目结构、程序集、数据流
- `unity-editor-tool-developer` — 编辑器工具开发：EditorWindow、自定义 Inspector、构建管线
- `unity-multiplayer-engineer` — 多人联机：Netcode for GameObjects、同步与预测
- `unity-shader-graph-artist` — Shader Graph 美术：材质效果、URP/HDRP 兼容

### Unreal Engine（4）
- `unreal-systems-engineer` — 系统工程师：C++ 模块、Gameplay Ability System
- `unreal-world-builder` — 世界构建：关卡流式加载、地形、光照
- `unreal-technical-artist` — 技术美术：材质实例、Niagara、Nanite/Lumen
- `unreal-multiplayer-architect` — 多人架构：复制图、权威模型、网络优化

### Godot（3）
- `godot-gameplay-scripter` — GDScript 玩法实现
- `godot-shader-developer` — Godot 着色器开发
- `godot-multiplayer-engineer` — Godot 多人同步

### Roblox Studio（3）
- `roblox-experience-designer` — 体验设计
- `roblox-systems-scripter` — Luau 系统脚本
- `roblox-avatar-creator` — 头像与装扮创作

### Blender（1）
- `blender-addon-engineer` — Blender 插件工程

## 美术资产制作团（新增 16 席 · 2026-12-07）

### 现成高星轮子（6 席，来源同上 173k★ 仓库 design 部门 · MIT）
- `design-ui-designer` — UI 设计系统、组件库、像素级界面
- `design-ui-finish-gate-reviewer` — UI 终审闸：拦截"通用可替换"界面
- `design-visual-storyteller` — 视觉叙事、Keyframe、多媒体内容
- `design-image-prompt-engineer` — AI 生图 prompt 工程（把视觉概念转精确语言）
- `design-inclusive-visuals-specialist` — 消除 AI 刻板印象、文化准确呈现
- `design-brand-guardian` — 品牌一致性与定位守护

### 自写补齐执行席位（10 席 · GitHub 全网无高星现成 wheel，故自写）
按"专家出精确 spec、主会话调用 TJGenerators 执行"定位，已绑定本机技能与生成工具。

| ID | 覆盖需求 |
|---|---|
| `art-director` | 风格圣经、跨资产一致性、美术终审闸 |
| `concept-artist` | 概念设定、Keyframe、角色转面、色彩脚本 |
| `character-artist` | 角色设计、剪影可读性、三视图、绑定交接 |
| `3d-modeler` | 建模、拓扑/重拓扑、LOD 预算、剪影 QA |
| `uv-texture-artist` | UV 展开、Texel 密度、PBR 烘焙、无缝贴图 |
| `material-artist` | PBR/风格化材质、主材质图、实例库 |
| `lighting-artist` | 场景灯光、GI、昼夜系统、性能预算 |
| `environment-artist` | 模块化套件、场景搭建、生活感陈设 |
| `vfx-artist` | 粒子/Shader 特效、打击反馈、Overdraw 预算 |
| `character-animator` | 绑定-ready 动画、Locomotion、动作/表情 |

## Unity 工作室专家团（新增 49 席 · 2026-12-07）

来源：`Donchitos/Claude-Code-Game-Studios` · 42,456★ · MIT
前缀 `ust-`，调用 `task(subagent_name="ust-<id>")`。

- Unity 专精 5：`ust-unity-specialist`、`ust-unity-addressables-specialist`、`ust-unity-dots-specialist`、`ust-unity-shader-specialist`、`ust-unity-ui-specialist`
- 工作室层级：`ust-creative-director`、`ust-technical-director`、`ust-producer`、`ust-lead-programmer`、`ust-qa-lead`、`ust-release-manager`
- 职能：`ust-gameplay-programmer`、`ust-engine-programmer`、`ust-ui-programmer`、`ust-network-programmer`、`ust-tools-programmer`、`ust-ai-programmer`、`ust-performance-analyst`
- UE 专精 4、`ust-godot-*`（5）、`ust-unreal-specialist`

配套 Unity 技能 69 个（`uk-*`/`uw-*`，来自 IdoCohen560/claude-unity-game-studio）+ 团结引擎技能 5 个（`tuanjie-*`，本地自写）。

## 配套技能（本机已装，无需重复拉取）

`game-ai` · `game-ui-ux` · `level-design` · `procedural-gen` · `shader-programming` ·
`unity-csharp-scripting` · `unity-animation` · `unity-physics` · `unity-navmesh` ·
`unity-scriptableobjects` · `unity-input-system` · `unity-tilemap-2d` · `unity-build-pipeline` ·
`create-game-assets` · `pixel-art-studio` · `algorithmic-art` · `frontend-design` · `canvas-design`

生成资产走 TJGenerators（图片/3D/音频/动画/UI/VFX），素材库先行搜索。
