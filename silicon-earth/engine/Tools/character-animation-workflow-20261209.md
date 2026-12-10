# 角色动作 / 骨骼 / 蒙皮工作流研究（2026-12-09 · silicon-earth 3D 线）

结论先行：**现有资产真正的杠杆不是"再做动画"，而是"一次 Avatar 化"** —— 48 个 POLYGON 包的人形角色共用同一套 19 骨骨架（已跨 5 包实证），把它建成 Unity Humanoid Avatar 之后，任何来源的人形动作（CC0 库 / 商店包 / AI 生成 / 视频动捕）都能直接 retarget 驱动全库角色，无需逐角色重绑。

## ① 资产实测（本机可复算）

| 项 | 实测值 | 判据 |
|---|---|---|
| POLYGON 包 | 48 包，FBX 26142 件 / 1894.8 MB | 按扩展名递归统计（排除 Library/Temp/_attic） |
| 人形角色 prefab | AD-042=19、AD-024=201、AD-028/030/031/022 各 18–40 …合计约 900 | `Prefabs/Characters` 目录计数 |
| 骨架 | **跨包同构**：AD-022/028/030/031/042 五包骨名集合完全一致 | prefab 内 `m_Name` 提取 19 个骨架节点 |
| 蒙皮 | 齐备：AD-042 单个 prefab 含 19 个 SkinnedMeshRenderer（全角色共骨切换） | `!u!137` 计数 |
| 真实人形动画 | **1 条 take**（AD-011 CharacterPose.fbx，animationType=3 Humanoid） | 全库 fbx.meta 扫 `takeName` |
| 真实四足动画 | AD-003 狗 84 条 clip（animationType=2 Generic，含 AnimatorController + 2 张 AvatarMask） | 同上，按包聚合 |
| 其余 FBX 动画 | 0（AD-017 符文 3 条、AD-026 鱼鲨 2 条为道具/生物，非人形） | 同上 |
| 引擎 | 团结 2022.3.62t19 / Tuanjie 1.11.2 / URP 14.2.0-t1 | ProjectVersion.txt、manifest.json |
| 动画运行时扩展 | 无 Animation Rigging（PackageCache 只有 `com.unity.2d.animation@9.2.0` + `modules.animation`），无 Cinemachine | Library/PackageCache + ScriptAssemblies 实查 |

**骨架逐骨清单**（Synty 私有命名，这是全部问题的根源）：
`Root → Hips → Spine_01 → Spine_02 → Spine_03 → Neck → Head →(Eyes, Eyebrows)`
`Hips → UpperLeg_L/R → LowerLeg_L/R → Ankle_L/R → Ball_L/R → Toes_L/R`
`Spine_02 → Clavicle_L/R → Shoulder_L/R → Elbow_L/R → Hand_L/R → Finger_01~04 / IndexFinger_01~04 / Thumb_01~03`

注意命名陷阱：Synty 的 **Shoulder = 上臂**、**Elbow = 前臂**、**Ankle = 脚**、**Ball = 脚掌**。按常识硬映射会把整条手臂拧断。

**Humanoid 映射（必需骨 100% 覆盖，可静态证明）**：

| Unity | Synty | Unity | Synty |
|---|---|---|---|
| Hips | Hips | LeftUpperLeg | UpperLeg_L |
| Spine | Spine_01 | LeftLowerLeg | LowerLeg_L |
| Chest | Spine_02 | LeftFoot | Ankle_L |
| UpperChest | Spine_03 | LeftToes | Ball_L |
| Neck / Head | Neck / Head | LeftShoulder | Clavicle_L |
| LeftUpperArm | Shoulder_L | LeftLowerArm | Elbow_L |
| LeftHand | Hand_L | （右同构） | （_R 后缀） |

## ② 已建产物（不要重复造）

- `Assets/Art/CharacterPipeline/`：AD-011 英雄 → URP 卡通材质（SyntyToon shader）→ 8→24 条程序化 clip → 3 个 AnimatorController → 截帧验收。脚本链：`CharacterPipeline.cs` → `HumanoidAnimsV2.cs` → `RealAnim.cs`。
- 已解决的关键坑（**继承，别重踩**）：程序化 Humanoid 曲线必须用**带空格的显示名**（`"Left Upper Leg Front-Back"`），用 `m_LeftUpperLeg` 内部名写进去**不生效**；batchmode 下 `Animator.Play` 不推进时间，截帧要 `clip.SampleAnimation` + 反射刷蒙皮矩阵。
- `Assets/Art/PolygonToon/`：8 包 × 303 个 .mat，材质转换层已铺开（对应 AD-001/010/015/021/022/039/042/048）。
- 局限：程序化动作是正弦波拼的"骨架体操"，能证明链路通，**不具备表演质量**；它不能替代真动画。

## ③ 开源 / 商店选型（本次核实，星数与许可如实标注）

**动作数据来源（四路，按落地成本排序）**

| 路径 | 项目/商品 | 数据 | 核实状态 |
|---|---|---|---|
| A. CC0 动画库 | Kaykit Character Animations（kaylousberg.itch.io） | 161 条人形（走跑跳/近战/远程/emote/工具），FBX+GLTF，CC0 | 页面实测：CC0 1.0、4.9/5(300)、仍在更新（5 小时前）；**未入库** |
| B. 商店动画包 | AssetStore「战士套装超级礼包」 | **683 个 Mecanim 人形动画** + 角色控制脚本，¥756 | 商店接口实测 |
| B. 商店动画包 | AssetStore「Sitting Animations Pack」 | 11 条坐姿（办公/休闲），¥48.99 | 商店接口实测 |
| B. 商店动画包 | AssetStore「Rib Studio Mocap」系列（步枪/弓/爬行/战斗） | 写实动捕，¥96.6–241.5 | 商店接口实测 |
| C. AI 文本→动作 | **Kimodo**（nv-tlabs） | kinematic motion diffusion，可控人形动作 | GitHub 实测 **4.1k★，Apache-2.0**（代码；权重另许可见 HF）；2026 论文 |
| C. AI 文本→动作 | **HY-Motion 1.0**（腾讯混元） | 文本→3D 人形动作 | 仓库存在；许可=**腾讯混元社区许可，限 Territory（境外禁用）**；★ 未能核实 |
| C. AI 文本→动作 | MotionGPT（OpenMotionLab） | 文本/语言→动作，NeurIPS 2023 | GitHub 实测 **2.0k★，MIT** |
| C. 本地现成通道 | 本机 **TJGenerators MCP** | `generate_motion`（默认 Hunyuan，支持 `video_url`→Viggle）、`unimate_motion_generate`、`unirig_rig`（UniRig 自动绑骨）、`list_rodin_rigging_animations`（存量动画库） | 本会话工具目录实测存在 |
| D. 视频→动作 | **GVHMR**（ZJU3DV） | 单目视频→世界坐标人体动作，SIGGRAPH Asia 2024 / TPAMI 2026 | GitHub 实测 **2.4k★** |

**运行时机制**

| 项 | 判断 |
|---|---|
| Unity 官方 Motion Matching 包 | **不可用**：面向 Unity 6.x，本工程 2022.3.62t19 |
| JLPM22/MotionMatching（Unity 实现，SIGGRAPH Asia 2025「Environment-aware Motion Matching」） | 可读可移植，但要对照 2022.3 改；作为 P3 储备，不是 P0 |
| Animation Rigging（com.unity.animation.rigging） | 2022.3 有 1.2.x 版本，**本工程未装**；脚部贴地/手部持物/头部注视必须靠它或自写 IK |
| Playable API（`PlayableGraph` + `AnimationMixerPlayable`） | 内置可用，**是"AI 能掌控"的关键**：状态机可全代码生成，不依赖手点 Animator 面板 |

## ④ 推荐工作流（母版 Avatar + 多源动作 + 代码驱动）

```
Synty 骨架 ──(AvatarBuilder)──> SyntyHumanoid.avatar   ← 只做一次，全库 900 角色共用
                                     │
   Kaykit CC0 / 商店 683 条 / AI 生成 / GVHMR 视频 ──(sourceAvatar)──> 自动 retarget
                                     │
                     AnimatorController(代码生成) + Playable 混合 + IK 叠加
```

分级职责：
1. **骨架层**：Humanoid Avatar 是唯一真相源；任何新增角色必须过这套映射，否则不入库。
2. **动作层**：动作只准作为 clip 入 `Assets/Art/CharacterPipeline/Animations/`，按语义命名（`idle_look_phone` / `walk_normal` / `work_type_keyboard`），不允许一个动作绑死一个角色。
3. **逻辑层**：状态机由脚本生成（状态表 + AnyState 触发），参数名固定一套（`Speed` / `Action` / `Emotion`），这样 AI 改逻辑 = 改一张表。
4. **表现层**：IK 叠加（脚贴地、手抓物、头看人）；缺 Animation Rigging 就先装包，别自写 Two-Bone IK 浪费时间。

## ⑤ 分阶段施工（每阶段带验收判据）

| 阶段 | 动作 | 验收（必须机检，不看截图） |
|---|---|---|
| **P0**（半天） | 落地 `subsidiaries/cph4/tools/character/SyntyHumanoidBridge.cs`（已写好，需复制进 `Assets/Editor/`）→ 生成 `SyntyHumanoid.avatar` | `avatar.isHuman==true && avatar.isValid==true`；用 1 条外部 clip（如 AD-011 的 CharacterPose）挂上后代角色不出现肢体撕裂（骨骼角度偏差 <5°） |
| **P1**（1–2 天） | Kaykit CC0 161 条入库 → 批量设 Humanoid + sourceAvatar → 按语义建 controller | 每条 clip 在 3 具体型差异角色（Biker / Grandma / Kid）上 `SampleAnimation` 后 bone 世界位置偏差 <2cm；无 T-pose 塌陷 |
| **P2**（2–3 天） | AI 动作接入：先走本机 `generate_motion`（零部署）；需要大规模再上 Kimodo 本地推理 | 自然语言一句话 → FBX → retarget → 播放；人工对比原文描述的执行率（点名"执行了什么/漏了什么"） |
| **P3**（约 1 周） | Playable 状态机 + Animation Rigging（脚贴地/持物/注视）；Motion Matching 视需要 | 斜坡/台阶脚不悬空；持物手不抖；切换无跳变 |

## ⑥ 合规与红线（必须先定，避免白做）

1. **HY-Motion 许可含地域限制**（境外禁用）—— 若将来出海，这条动作来源必须切断。Kimodo 代码 Apache-2.0 但**权重/数据另许**，商用前逐项查 HF 页面。
2. **Kaykit CC0**：可商用、可改、无需署名，但不得转售未修改原件。
3. **Mixamo**（若采用）：Adobe 许可，免费商用，不得转售动画素材本身。
4. **AssetStore 包**：随商店授权商用，注意"单项目/多项目"条款。
5. **与既有 CEO 令的冲突需一句话裁**：2026-09-29「3D 资源禁云端生成·库=唯一源」字面针对模型/贴图；动作数据属不属于"3D 资源"，我的判断是**不属于**（动作不构成美术资产本体），但按"唯一源"精神，一切生成动作必须入库登记、可复算。此判断未获 CEO 确认，标为待裁。

## ⑦ 未验证项（不做假绿）

- `SyntyHumanoidBridge.cs` **已写未跑**：AvatarBuilder 在团结 2022.3 上的实际结果（尤其 `UpperChest` 与 `Ball_L` 的映射接受度）需实跑确认。跑一次即可定谳。
  - 静态复核已抓到并修掉一处真实错误：`HumanBone.boneName`（应为 transform 路径）与 `humanName`（应为 `HumanTrait.BoneName`）最初写反了 —— 这类错误不会报编译错，只会在 `isValid=false` 时静默失败，故"跑通"之外的静态复查同样必要。
  - 骨架解析已限定在 `Hips` 子树内：AD-042 的 prefab 内嵌 19 具角色 + 19 套同名骨架，按全局名字索引会串到别的角色。
- HY-Motion 1.0 与 UniRig 的 star 数：本次 web 抓取被页面跳转污染，**未取得**，不作引用。
- AD-011 `CharacterPose.fbx` 的那 1 条 take 内容与质量：仅从 meta 确认存在，未取样判定。
- 900 个角色 prefab 是否 100% 共用同一骨架：仅抽 5 包验证，剩余 43 包未逐包比对。

## 验证声明

- 实测来源：本机文件系统枚举（Get-ChildItem 递归 + 正则解析 .prefab / .fbx.meta / manifest.json / ProjectVersion.txt），GitHub 页面抓取（Kimodo/MotionGPT/GVHMR/Kaykit），AssetStore 检索接口。
- 未运行：Unity 编辑器任何批处理；未修改任何既有资产。
- 新增文件：`silicon-earth/engine/subsidiaries/cph4/tools/character/SyntyHumanoidBridge.cs`（不在 Assets 下，不参与编译）。
