# 吸嘟嘟 · 我的认知正本（2026-12-03 立，覆盖此前所有零散记忆）

> CEO 令「你好好梳理一下认知和记忆，不要再来这些傻逼错误了」。
> 本文是我在这个项目上的**唯一行为准则**。与此冲突的旧记忆、旧文档，一律以本文为准。
> 每次开工先读本文，再读 `docs/CANON-v2.md`。

## 一、这个项目是什么（一句话）

车机与 Steam 上的**纯 2D** 治愈系「吸东西」游戏；玩家带一只吸嘟嘟，把场景一点点吸干净。
首发两端：车机 Android（HMI，16:10，主力）与 Steam（Windows64）。

## 二、谁干什么（边界，别越界）

> **CEO 2026-12-04 分工令**（原话「你反正就负责除了美术外游戏的所有，不要冲突就行」）：本线＝**除美术外游戏的一切**
> （玩法/系统/数值/关卡/机制/程序/代码/构建/闸/商业化）；**美术归另一个会话**（美术资产、贴图、UI 视觉与特效资源、
> 视觉定稿、审美判断，含它在飞的液态玻璃 GUI 件 Home.prefab / Home.unity / MainMenuScreen.cs / LiquidGlass*.cs 等）——
> 不碰、不代做视觉判断；要改美术件＝写需求单给美术线；编辑器自动改写的贴图 meta 噪声一律还原不入库。
> 正身 `GimmeAll/docs/COORDINATION.md` §〇。

| 我干 | CEO 干 | 美术线（另一个会话）干 |
|---|---|---|
| 除美术外的一切：代码、门禁、构建、数值、商业化、玩法机制 | 美术定稿、玩法拍板、商业与服务器（物理件）、最终眼感验收 | 美术资产、贴图、UI 视觉、特效资源、审美判断 |
| 把东西摆好、能跑、有证据 | 说"不对/难看/重做"，我改 | 它的在飞件我不碰（worktree + 零交集） |

**CEO 说"你专业"＝授权我定技术方案；不等于可以改他的资产、也不等于可以编他的设定。**

## 三、我反复犯的错，与对应硬规则（每条都有实锚，别再犯）

### 1. 把简单事做成管线（最严重）
- 实锚：换首页背景，我写了缩放+重编码+预烘模糊的派生脚本。
- CEO 原话：「不就是弄个摄像机，建个面片把图放上去？然后切换不就好了？？」
- **规则**：换图＝原图原样复制 + 只改导入设置。需要别的尺寸＝回母版重导。**动手前先问"引擎自己会不会做"**，会就别写。

### 2. 批量操作资产，留下烂摊子
- 实锚：把 female/male/scene 三档写成同一张（抹掉男女宝区分）；同目录留下 `x.jpg` 与 `x.png` 同名并存，`Resources.Load` 命中不确定 → 画面"破碎"。
- **规则**：资产操作一次只动一类；**同目录禁同名不同扩展名**；派生件单独目录；批量前先动一个验证。

### 3. 拿不可信的证据下结论
- 实锚：外部抓屏（PrintWindow/BitBlt）在 DX 窗口上抓到的是 DWM 定格/撕裂表面，看起来正好像"背景被平铺"，把我带偏一整轮。
- **规则**：实帧只认进程内 `QaShot`（ReadPixels）；判"糊"只看**导入后真实尺寸**，不看 meta 文本。

### 4. 编造既有设定
- 实锚：男女宝造型我自己编了"藏蓝配色/小挎包"，实际男宝是**草叶呆毛无蝴蝶结**、女宝是**粉蝴蝶结**。
- **规则**：涉及角色/美术设定，**先找原图与原文档**；找不到就问，不猜。

### 5. 半成品当交付
- **规则**：没有实帧证据不说"完成"；中间态明确标注"未接运行时/未生效"。

### 6. 反复说"下一步"，不闭环
- **规则**：一轮里能做完就做完；做不完要说清卡在哪一层，而不是重复计划。

### 7. 用解释代替修复
- **规则**：CEO 问"为什么坏了"，先给结论+证据+修法，再谈原因；原因不能超过三行。

## 四、当前事实（2026-12-03）

- 引擎：团结 **2022.3.62t19**（HMIAndroid / windowsstandalonesupport / QNX 已装）
- 渲染：Built-in，纯 2D，正交相机；排序＝六个 Sorting Layer
- 目录：`Scenes / Prefabs{Screens,Widgets} / Art{Atlas,Fonts,Audio} / Resources / StreamingAssets / ThirdParty / _Project`
- 分包：首包＝前 3 关+新手+品牌 PV；远端 A/B/C 按关卡段
- 玩法模式：单人 / AI 陪伴（另一只嘟嘟当队友）/ 后排屏参与；不做真联机
- 首页图：定版在 `C:\Users\sjs20\Desktop\吸嘟嘟\首页`（入库 14 张 PNG：female 5 / male 4 缺 cloud / scene 5，原样复制零加工）
- 未完成：Prefab 接运行时（S1 尾）、其余屏积木化、Atlas+Addressables、两键出包
- **液态玻璃 GUI v2（2026-12-03 CEO 两令：「把苹果液态玻璃的 gui 做出来」→「构图排版很丑/字体也是/没用定版 logo/玻璃不高级，拉齐专家去做」）**：正身 `docs/architecture/LIQUID-GLASS-v1.md`（已是 v2 内容）。**定版参照=桌面 `吸嘟嘟\liquid-glass-gui\index.html + shot-menu3.png`；定版 logo=`桌面\吸嘟嘟\logo\`（工程 `Resources/logo/`）；定版字体=`桌面\吸嘟嘟\字体\AlibabaPuHuiTi-3`（已子集入 `Resources/Fonts/ui_body|medium|display.ttf`，取用 `UIFont.Body/Medium/Display`）**——写菜单一律按这张稿，不再自拟版式；正文不用站酷快乐体。玻璃：菜单=静态底图模式（相机 OnRenderImage 拿不到 UI 背光）；字色只用 `LiquidGlassStyle.Ink/InkSoft/InkFaint/CtaInk`。改完 `BuildCarLayout` 必须重跑 `PrefabSnapshot.SnapshotHome → HomePrefabBinder.Bind`（按名绑定）；美术微调直接改 `Resources/Glass/*.mat`。真帧 `D:\FluxGroup\build\qa\glass\交付_液态玻璃_v2_对齐设计稿_20261203\`。

## 五、正典索引（只读这些）

| 主题 | 文件 |
|---|---|
| 唯一索引 | `docs/CANON-v2.md` |
| 2D 官方规约（我必守） | `docs/architecture/2D-OFFICIAL-RULES-v1.md` |
| 重构纲领（含分包） | `docs/architecture/REBUILD-2D-PLATFORM-v1.md` |
| 目录规范 | `docs/architecture/REPO-LAYOUT-v2.md` |
| 屏幕与场景 + 模式设计 | `docs/family/SCREEN-MAP-v1.md` |
| **玩法五面审计（面清单，41 项）** | `docs/design/GAMEPLAY-AUDIT-v1.md` + `gameplay-audit-v1.json`（W0–W7 执行序） |
| **关卡设计（7 站 41 关 + CEO 裁决）** | `docs/design/LEVEL-DESIGN-v2.md` |
| 开工清单 | `docs/HANDOFF-20261203.md` |
| 已退役文档 | `docs/_retired-20261203/`（含 WHY） |

## 六、每次开工第一件事

```powershell
python Tools/unity_conventions_check.py      # 约定
python Tools/structure_gate.py               # 目录=程序集
python Tools/sorting_layers_check.py         # 排序层
python Tools/repo_layout_check.py            # 落位规范
```
四道全绿再动手；改完再跑一遍，红了先修自己的。

## 七、禁止清单（出现即停手）

1. 脚本改图（缩放/重编码/生成派生变体）
2. 同目录同名不同扩展名
3. 一次性批量移动/改名大量资产或 `git mv` 整个目录
4. 用外部抓屏结果当视觉证据
5. 没有实帧就说"好了"
6. 编造角色/美术设定
7. 在 App 层放横切关注点（排序、UI 门面）——F* 引用不到
8. 手工批量编辑 `.meta`

## 八、工程结构真相（2026-12-03 18:xx CEO「梳理工程」令实锤，当天已修）

| 事实 | 状态 |
|---|---|
| **正本唯一**＝`D:\FluxGroup\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll`（git 仓） | ✅ CEO 钦定 |
| `D:\FluxGroup\FamilyBuild_CAR`＝`Tools/family_line.py` 出包前镜像的**派生投影树**，曾漂移 50 个坏 jpg 被 CEO 误看 | ✅ 已删 3.5GB；脚本重建时自动放 `README_投影树_勿开编辑器.txt`；**永不在此开编辑器** |
| 远端 `origin`＝本机镜像 `D:\FluxGroup-store\mirrors\gimmeall.git`（同盘）；GitHub 远端 12-02 已删 | ⚠️ 无异地备份＝CEO 物理件，只记录不催办 |
| 曾有**双正典**（`CANON.md` 11-26 与 `CANON-v2.md` 并存）+ MODULARIZATION v1/v2 并存 | ✅ 旧件退役到 `docs/_retired-20261203/`，WHY.md 留证 |
| manifest 被 3D 模板污染：17 个零引用包/模块（含 `com.unity.ads` 撞"无广告"口径） | ✅ 已砍，lock 重算，无头编译 0 错 |
| 5 个 `Resources` 根共 ~203MB（UIKit 116 / App 44 / Fonts 23 / Audio 13 / F1 7），`Resources.Load` 109 处 | ❌ 未动——与分包令冲突，S3 Addressables 未开工；其中 32 个 `.bak`（43MB）已删 |
| 构建场景只有 `Main.unity`（仅 Main Camera）；其余 UI 仍 100% 运行时代码装配 | ⚠️ 主菜单已走 prefab（S1 落地，见下）；其余屏 S2 |
| `com.unity.textmeshpro` 已装但 `Assets/TextMesh Pro` 未导入、零使用（仍 legacy `Text`） | ⚠️ 待定：导 Essentials 或撤包 |
| **W8 模块边界（12-04 落地）**：`K0.contracts` 已建（`GimmeAll.Contracts`，零引擎依赖）；微信五服务 + `WxPlatformBoot` 收进 `GimmeAll.PlatformWx`（`defineConstraints:["WEIXINMINIGAME || UNITY_WEBGL"]`＝Bootstrap 守卫同式；**禁 `includePlatforms:["WebGL"]`**——微信小游戏是独立 BuildTarget）；App/F5/F6 的 asmdef **与源码**都零 SDK 触点（震动/启动入参经 `Contracts.PlatformSeam`）；`module_lint` B1–B12 PASS。切片门禁 v3：回执绑定被测内容（api_hash/tests_hash），改码即过期 | ✅ 正身 `docs/architecture/MODULARIZATION-v2.md` §四/§五 + `docs/COORDINATION.md` §五.2；未竟＝切片用例归属表（约四成测试类不属于任何切片）、微信真机包入包未实测 |
| 测试 **494 过 / 8 败**（12-04 午；败的全是资产缺件：companion×24 / scene_room_thumb / dudu_idle 图集 / wc_pill PPU / icon_share / 章宝箱铸件） | ❌ 资产面，归美术线 |
| **渲染管线＝Built-in**（`GraphicsSettings.m_CustomRenderPipeline` 空、零 render-pipelines 包、零 URP 代码），9/23 建仓即如此 | ✅ 定案不换：纯 2D+uGUI 无 2D 灯光/后处理需求；等美术真要 2D Light 再立 ADR 切 URP（CEO 12-03 问过） |
| **嵌套 MonoBehaviour 不可序列化**（约 20 个：运行时 AddComponent 能用，存 prefab/场景即 `m_Script fileID:0` 死桩，Unity **拒存**）——两个会话"改名/保存没落盘"的真因 | ✅ 已搬 5 个顶层同名文件（`UIKit/Car/{CameraViewportFitter,InfoVisibilityFollower,SlotActiveFollower,InfoPlateFitter}.cs` + `UIKit/ButtonShadowPad.cs`）；其余 ~15（DevLevelBoot.Runner/HitStop.HitStopDriver/StoreScreen.UiNudge/CarCabinBridge.Keeper…）入债：谁先把它们挂到要存 prefab 的对象上谁搬 |
| 团结 meta GUID＝60 位加密格式（含 `+ /`），YAML 引用＝hex32 | ✅ 团结标准不是损坏；别用 hex 正则扫 meta 判丢失脚本（全假阳） |
| **S1 机制**：`UIKit/ScreenPrefabTable`（SO，`Resources/Screens/`）持 `Home` → prefab 留 `Prefabs/Screens/`（落位门禁不改）；`ProgressionScreens.CreateMainMenu` 横屏且表在 → `Instantiate` 到 `CarLayout.PlayFrame`，否则代码建树；`MainMenuScreen.Awake` 见 `_content` 已序列化即 `InitFromPrefab`（重接 onClick/键盘/解锁门，缺引用自动回退代码建树）；编辑器工具 `HomePrefabBinder`（菜单 吸嘟嘟/2D基座/绑定 Home 积木，幂等） | ✅ prefab 已绑 19 引用、死桩清、LegacyColumn 删、根改纯拉伸；验证件 `Tests/Editor/S1HomePrefabShot` **PASS**（12-03 20:20 进 Play 实跑：`[MainMenu] prefab-mode bound: Home(Clone)`；截帧 `Logs/s1_home_prefab_1920x1080.png`） |
| **关数真相＝7 站 41 关**（家 1–5 / 挑战段 22–30 / A 91–95 / B 96–100 / C 101–105 / D 106–110 / E 111–112 / F 86–90），CANON 旧写 33、SCREEN-MAP 旧写 30 皆误记 | ✅ 12-03 三处统一为 41；E 站只有 2 关、挑战段插在第 6 关位＝结构债（W6，待 CEO 一句话） |
| **首启流程**：原代码 忠告→登录→直接进 L1（零首页）+ 编辑器 `DevForceFirstRun` 强制每次首启；CEO 12-03 流令 忠告→首页→开吸才选男女宝 | ✅ 12-03 改 `Bootstrap.OnHealthNoticeClosed` 一律 `Set(Menu)`（提交 21296c9f，编译 0 错，复跑验证件登录屏不再出现）；男女宝"开吸时选"未做（W2） |
| **玩法重构面**（CEO 12-03「不仅底层，还要玩法/关卡/机制/数值/表现」→ 晚「全部自行决策，科学推进，持续建好」）：审计 41 项＝有效 13 / 已做 12 / 冲突 7 / 缺 7 / 过时 2 | ✅ W0 b63ecc10 · **W1 席位化** 48d161b5 · **W2 男女宝+AI 伙伴** 2abdfac3（`PlayerIdentity`/`DuduSkill`/`CharacterGate`/`AiPartnerDriver`+`AiShare`）· **W6 关卡结构** 628ef283（挑战段移到 B 后；`UnlockFlow` 车机按梯子位次；E 站维持 2 关＝RULING-007 快闪站有意，撤回补关拍板）· 文档 62cfcee2 · 全量 **485 过/8 败**（8 个全资产缺件）。**待做**：W3 后排屏（Display 2 样机归 CEO）/ W4 清死系统（广告路径、伙伴成长、日活超集、灰度失败、18 章着色）/ W5 表现 / W7 数值标定 |
| **合并被拒判例**（12-03 晚）：GUI 线在主树未提交地重构 `MainMenuScreen.cs`（142+/179-），我在同文件改 1 行 → ff 被拒（git 不覆盖别人在飞件）。正解＝把我的改动挪到别处（路由进 `Bootstrap.OnDailyRequested`），分支里 `git checkout main -- <该文件>` 还原，交集归零再 ff；**不要**用 `update-ref` 硬推（会把对方工作区变成"回退我的改动"） | ✅ 0e7f851b |
| **W7 标定驾驭**（12-04 凌晨，`ce972d0f`）：`Tests/Editor/AutopilotPlay.cs`＝无头进 Play 跑一局自动试玩（`-autopilot [-autopilot-partner] -executeMethod GimmeAll.Tests.AutopilotPlay.Run`，不带 -quit/-nographics）；点击链沿用 S1；进 Play 2s 置伙伴标记、3s 置 `CarCabinMock.SetParkingGear(true)`；局末日志 `AIPARTNER|end|…|share=…|share_ok=…`。CharacterGate 在 `-autopilot` 下自动选女宝 | 🛑 **实测定论：批处理无窗口时玩家循环≈0.07fps**（150s 墙钟 14 帧，`Time.time=0.3`；锁没锁/时标 1/目标在场/伙伴席位已建＝不是逻辑）。标定须在窗口编辑器或 `-runTests -testPlatform PlayMode` 跑；三项目标（AI≤35%、两技吞吐差≤10%、车机框吸力复标）待实测入 LEVEL-DESIGN-v2 §3 |
| **贴图导入真因**（CEO 开场骂的马赛克）：这个团结版本**忽略 `overridden:0` 的平台块**，生效上限＝Default 块 512；Default 块的值三种 API 写法都写不进（赋值后回读仍 512）；meta 顶层 `maxTextureSize: 2048` 是没用的镜像。只有 **Standalone/HMIAndroid/QNX 写 `overridden=1`+4096 才生效**（对照 bi_dark）。主树 Library 缓存掩盖了它，车机包/新导入必复发 | ✅ 12-03 96a5047a：35 张大图按平台钉死，`TexImportFix.NormalizeDefault` 回读「导入==源尺寸」；像素门改为源尺寸对拍、去掉已废 `_glass` 与 ≥2560 旧口径；登录定版 2047×1152 真全尺寸 |
| **自循环机制化**（12-04 02:4x，CEO「复盘所有问题，从机制上环境上做好自循环自驱」，`84d17d11`+`0e934284`）：全问题根因总表 A–J（我的 4 族：做复杂/批量动资产/编设定/半成品；机制 4 族：双正本/并行/无群审/自驱停摆；环境 2 族：Unity 坑/无头工具坑）→ 三条结构性原因（无单一事实源 / "记得"代替机制 / 循环靠人按）→ 三层自循环：`python Tools/selfdrive_gate.py`（H1–H8 + NEXT，跳过 `blocked_on`）→ Cowork 计划任务「吸嘟嘟玩法线自驱会话（每4h）」`9e7e8e15…`（自治、新会话）→ 反空转。老 Windows 任务 `GimmeAll-ClosedLoop`/`MiniGameFamilyDevTick` 11-30 起 Disabled 无令，**未重开** | ✅ 正身 `docs/design/RETRO-20261204.md`；当前 NEXT＝LV-05（七站着色）；阻塞 11 项（样机 2 / GUI 线 5 / 美术 1 / S3 2 / 待裁决 1） |
| **自群审一轮**（12-04 00:4x，CEO「自己推进，自己群审，复盘，迭代，修问题，完善」）：两席并行（代码审查席 20 条 / 玩法 QA 席 16 条）→ 修 20（`9a36e7db`）、延后 10（审计 §9.2）、复盘 3 条（`5b1b29f4`）。**P0 教训**：伙伴场 `AddComponent` 后才赋 Seat，Awake 已按席位 0 抢 `_active`——"Awake 先于赋值"族第三次犯；**规矩**：AddComponent 后要设的字段先问 Awake 读不读，读＝`NextX` 交接位；新断言必须能被故意破坏打红；每波落地后合 main 前固定两席群审 | ✅ 全量 487 过/8 败；租约全放；下一轮群审在 W6-2/W5 落地后 |
| **同仓并行会话**：CEO 按设计同时跑多条线（12-03 晚：GUI 玻璃态线 + PV 线 + 我的关卡线）。我一开始把它当风险上报，被纠正「你做你的关卡玩法，我说过模块化并行开发，好好解决，不要冲突」 | ✅ 机制化：`module_lock` 租约（**在正本主树领**，worktree 隔离看不见）+ 独立 worktree `D:\FluxGroup-store\worktrees\gimmeAll-gameplay`（分支 `gameplay/w1-seat-split`，绿了 ff 回 main）+ 按路径提交 + K0 只做加法＝`COORDINATION.md` §十五律。现状：GUI 线在主树改 `MainMenuScreen.cs`/`HomePrefabBinder.cs`（F2/EditorTools，我的租约）未领租约——下次它开工前应 `status`+`acquire`；我不碰它在飞件 |

**工具坑（当天实踩）**：
- GUI exe（`Tuanjie.exe`）用 PS `&` 直调不等待，后台壳秒退即 job-object 连坐杀编辑器；而 `Start-Process -Wait` 等的是**整棵进程树**（编辑器退了它还在等孤儿，44 分钟假卡）——正法 `-PassThru` + `$p.WaitForExit(ms)` 只等主进程。
- 盘上刚增删 .cs 就起批处理，首轮可能跳过 Refresh 用旧文件清单编译（新文件"不存在"/已删文件 CS2001）——日志里 Refresh 行在 error 之后、Tundra success 在最后＝中了，再跑一遍即正。
- `git commit --amend -- <paths>` 折进的是 **HEAD**，不是你以为的那个提交——分组提交后 `git show --stat` 逐个核对。

**FX-07 共享星罐（2026-12-04 晚，提交 7d0a07b1）**：BellyWindow 席位注册表（伙伴肚窗不抢 Active、换席先摘旧槽、席位色）+ SharedStarJar 底部居中共享罐（GoalType 过滤、RecordId 去重、罐满=过关与 SoloWinRule 逐值对拍、结算冻结、败局藏罐可复活、无正交相机不渲染、**总线倒序分发时达标那件在冻结后仍必须入罐**）+ LevelCompleted 加法三字段（PrimaryCleared/PartnerCleared/PartnerPresent）+ ResultScreen.SeatSplitLine（单人空串零回归）+ CarryMouth 箱关入账带 Seat。验证：全量 499 过/8 败（基线）；TestBellyShare 5/5；窗口实帧 Logs/fx07（7/8→8/8→「你 4 · 伙伴 4 · 清理 8/12」）VERDICT=PASS；两席群审 30→25 条：修 13/延后 5/非问题 7（审计 §9.4）。gate 当前 NEXT=none（done 17 / blocked 11）。

**GP-11 车机「不做失败」收口（2026-12-04 深夜，提交 2b0cf5a6）**：车机 41 关里挑战段 22-30 与站 F 86-90（14 关）是正册深拷贝、数据列没有 softLanding——一超时仍出败局屏，违 CEO 10-24「不做失败（孩子在车里哭＝产品死）」。判据收到 `F2.Progression/FamilyNoFailPolicy.cs`（`SoftLandingFor(数据列, 家庭构建)` 纯函数 + `IsFamilyBuildFor(产品身份, identifier)`；编辑期只认 `EditorFamilyOverride`），`LevelRunner` 发 LevelStarted 时唯一盖章点；顺带修「软着陆用纯计数星级 ⇒ 挂机等超时比限时清完星还多」改走 `StarsForWin`（超时金降银）。验证：编译 0 错；全量 504 过/8 败（基线）；F2 切片 179/0 + 回执；窗口实帧 `Logs/gp11` VERDICT=PASS（「先收好啦！」+ 全屏零失败字样）。群审两席 28 条：修 10 / 延后 3 / 非问题 2 / 判意图 3（审计 §9.5–§9.7）。**裁决**：软着陆＝到站（推进/解锁照走、档位记录表现、金不留超时局），已入 `LEVEL-DESIGN-v2 §0`；**入册未修**：险境双选 B「通关 +15 星沙」在软着陆仍兑付（App，下一轮）、章末首通赠同病、免费续时无 UI 反馈（GUI 线）、`AdFaceVisible` 不读编辑器覆盖（可测性缺口）。gate 仍 NEXT=none（done 18 / blocked 11；新增 FX-08 明信片「环游 18 站」与 7 站不符→gui-line）。

**T1 Souvenir 每站首清带回一件（2026-12-05，提交 `c7cb3528`）**：T1 全环最后一段——`App/SouvenirFlow.cs` 只车机（`CarLayout.IsCar`，与 `UnlockFlow` 同门，运行时由 `UIRoot.cs:169 CarLayout.Build` 定值，`Handle` 读到的可信）、只站末（`CarIsStationLast`）、幂等（`vh.meta.souvenir` 8 位位图，bit=站序−1）；`[RuntimeInitializeOnLoadMethod(BeforeSceneLoad)]` 订阅 `LevelCompleted`，硬清与软着陆两条发布路径（`GoalTracker.cs:139`/`:181`）都算「到站」——软着陆＝到站，与 GP-11 一致，已写进代码注释。陈列行「旅途印记 N/8」只在车机分支追加（竖屏逐字节不变）。`MetaStore.Service` 是懒创建 getter 永不 null，无 NRE 风险。验证：全量 **511 过/8 败**（基线）；F2 回执 183/0；`TestSouvenir` 三例（站表/车机首清一次/竖屏+越界负控，删守卫必红）；module_lint+两负控全绿。两席群审 7+7 条**无 P0**（代码 P1＝测试缺「仅车机」负控已补；流程 P1 全为 UX 反馈类，归 GUI 线落地结算屏时做）。gate **done 19 / blocked 11 / NEXT=none**（剩余全 blocked：样机 2 / GUI 线 5 / 美术 1 / S3 2 / 待裁决 1）。编辑器每次启动补的 `*.png.meta` QNX 噪声＋`TimeManager.asset` 一律 `git checkout` 还原不入库（当天又踩一次）。


**SY-07 软着陆不兑付胜局奖励（2026-12-05，e25e64a8+e5c61899+7855f60e+db1a7158）**：gate 虽 NEXT=none，审计 §9.6 的「下一轮 App 切片」P1 只写在 md、机读审计没登记（RETRO 根因「记得代替机制」）——先把 SY-07/FX-09/QA-5 入册 gameplay-audit-v1.json，gate 才重新派单。SY-07＝软着陆（到站非通关）时不兑付：豪赌 B +15（InLevelChoiceFlow，另补跨关 LevelId 守卫：别关迟到沿不吃本关上膛位）、章末首通赠（MetaFlow，不置 ChapterClearedOnce，真通关重玩再补）、每日任务「通关」进度（DailyTaskFlow）；两流补 SubsystemRegistration 复位。**新口径分界（写进代码+审计 §9.9）**：只拦以「通关/首通」为名的兑付，进度推进（章宝箱位图/解锁/图鉴/纪念物/续玩/double）按 GP-11「到站即推进」照给——边界测试同绑 ChapterChestFlow 断言软着陆仍记关首通位图。验证：全量 515 过/8 败（基线）；5 处故意破坏负控全部精确打红；APP 回执 119/0（此前 APP 切片回执缺失，本次补建）+ F2 98/0；两席群审 26 条修 7/判意图 11/延后 8。gate 现 NEXT=FX-09（软着陆卡文案），open=2（FX-09/QA-5），done=20。


**FX-09 软着陆卡诚实文案（2026-12-05 19:0x，6cca9da9+df68d542）**：gate NEXT=FX-09（审计 §9.9 延后项）。软着陆＝超时到站（GP-11 不做失败），卡面原来沿用胜局文案：0 件捕获印「先收好啦！」、分享句取「已吸满」胜局池、押过的豪赌 +15 与章末礼没兑付只字不提。修法＝①标题 0 件改「空手也到站啦！」；②新增 SoftSettleTemplates 软着陆池（三句**禁完备性断言**）；③页脚印「豪赌 +15 星沙没到手 · 章末礼留着，回关再领」（只列本局真发生的未兑付，两件都没有=整行隐藏）；④订阅 InLevelChoiceResolved 镜像上膛位（置位语义 + 失败沿/结算沿一次性消费 + 关号守卫）；⑤车机页脚 1000×56、竖屏 1040×64。**可复用教训（跨项目）**：a) 「诚实文案」要在同一局的**所有出口**（标题/明细/页脚/分享出去的海报）逐处查完备性断言——分享句是玩家外人先看到的那张，假话成本最高；b) 「礼留着/奖励没发」类承诺必须**读不到真值就不承诺**（乐观默认＝把没发的东西卖成已发），且判据只能一处（F2 不反向依赖 App 时走 Contracts 契约面）；c) 测试里「两项都为假」的用例是**恒真断言**——要钉死 && !TookExtend 必须构造 {TookExtend=true, GambleArmed=true} 的畸形沿；d) 底部页脚加宽先算矩形与相邻钮 hitpad 相交（1100 左缘 -130 vs「看旅行车」右缘 -120＝10 单位擦边，注释原写「不压」是错的）；e) 测试清理用 MetaStore.WipeTestKeysForCurrentPrefix()（键族全清），手写 prefix.ch 猜键名会跨跑 flake（首遍绿次遍红）。结果：全量 521 过/8 败（基线）；F2 切片 104/0 干净树；三处负控精确打红；两席群审 17 条→修 7/判意图 1/入册延后 2（FX-10 回关入口=design、FX-11 免费续 30s 零 UI=gui-line）。

**QA-5 局末取证日志三态（2026-12-05 19:5x，2da38d70+ec352fc1）**：自动试玩日志只有 captured/seconds 时，软着陆（超时到站）与真通关读起来一样——超时局会被当 cleared 存档核对。修法＝Kernel/PilotLogFields.Settle(settled, soft, cleared, total, stars) 单源三态（end=clear 真通关 / end=soft_clear 软着陆 / end=fail 未结算，未结算印 - 不印假 0），三处生产日志（PILOT|level_end / [AutopilotPlay] level ended / AUTOPILOT|advance|replay|stop）全走它。**可复用教训（跨项目）**：a) 「结算类」日志必须显式第三态——LevelCompleted 只在通关/软着陆两条路径发布，失败·重开·中途退出不发布，只印 soft=0 等于把打输当通关；判据位=_levelSettled（收到结算事件才算）；b) 三处手写格式串＝三份真相，日志格式必须单源下沉（Kernel 纯函数），测试要锁**接线**（真组件 EndLevel 打印三次）而不只锁纯函数，否则另两处漂移永远绿；c) EditMode 驱 MonoBehaviour 生命周期用反射直调（InvokeInstance("OnEnable")），SendMessage 会打 "Assertion failed on expression: 'ShouldRunBehaviour()'" 噪声；d) 新增 .cs 首轮编译必用旧文件清单（CS0103 名字不存在）——再跑一遍即正。结果：全量 523 过/8 败（基线）；QA 切片 33/8（expected_fail 8/8）干净树；负控两处（soft 硬编码 0 / settled 硬编码 true）精确打红；两席群审 19 条→修 5/入册 1（QA-6 免费续时可见性）。

**QA-6 免费续时可见性（2026-12-05 20:2x，f3d39ae2+153979e8）**：首次超时免费续 30s 只发 FamilyFreeContinueUsed、不发 LevelCompleted，局末日志里没痕迹——读者无法判断「续时后仍超时」还是「干净超时」，也无法解释 seconds 超时限。修法＝PilotLogFields.Settle 增 ree_continue=0|1（**结算与未结算都印**——锁存布尔不是读数；cleared/stars 未结算仍印 -），三处镜像按 LevelStarted 清零并校验关号（与 LevelTimer.OnLevelStarted 同源，防复活重开/别关迟到沿串位）。**可复用教训（跨项目）**：a) 「锁存布尔」与「读数」要分开对待——未结算局没有 cleared/stars 可信值，但 free_continue 是已知事实，丢它就是丢最该被看见的那类局（续时后中途退出）；b) 纯函数参数**不要给默认值**（ool freeContinueUsed = false 让漏传静默印假 0，正是「未采集 ≠ 0」的反面）；c) 清爽零点的信号源要与生产源同源（pilot 按 Playing 边 vs LevelTimer 按 LevelStarted 会在复活重开时分叉）；d) 每关镜像要在 LevelStarted 一次性清空**整组**（只清新位会得到「end 来自新关、cleared 来自旧关」的混读）。结果：全量 523 过/8 败；QA 切片 33/8 干净树；负控两处（fail 行丢位 / 每关清零被删）同时打红；两席群审 17 条→修 6/入册 1（QA-7 门禁盲区）。gate 现 NEXT=none（done 23 / blocked 14）。

**PV v9e 全链收口（2026-12-05 20:1x，PV-B-1~B-8 本地队列完成；正本 `GimmeAll/Tools/pv/storyboard/RETRO-20261205-pv-v9e.md`）**：19 条评审团 P0 终态＝**18 PASS / 1 BLOCKED（R1 起雾爪印缺设计稿）/ 1 保留（A1 为 CEO 定稿不动）**；五件交付 ffprobe 实测＝主版 1080p60 1920×1080/60/4395f/73.536s、4K60 3840×2160/60/4395f、竖版 1080×1920/60/4395f、Play 1710f/28.565s（≤30s）、首启 791f/13.248s（≤15s），音频 PCM MD5 40C6CF53 五件逐字节一致（I=−14.1 LUFS/TPK=−2.2）。**三条可复用判例**：①绝对色温阈值（R/B≥1.40）在暗顶棚镜头上恒假阳——判据改「GRADED 与 SILENT 同向 + 幅度上限」，与 12-05 声音 LRA 条同族（绝对频域判据随内容尺度失真）；②4K60 管线在 ebur128 行静默退出未落 DONE 而成品完整——「成品」只认 ffprobe（尺寸/帧数）+ 音频 PCM MD5 + 响度实测三件，脚本 DONE 行只作参考（假绿族）；③音频对拍先钉 `-f s16le -ar 48000 -ac 2` 口径再比，否则两次提取参数不同会造出「MD5 不一致」的假差异。**交付面缺口（如实）**：桌面 `PV成片_v9e\` 的 1080p60 仍是 14:51 旧 grade 件，竖版/Play/首启 未入目录——重出母版后必须刷新桌面交付目录，交付说明只指向最新件。D2 v5 视频（1,655 积分）与 R1 设计稿仍在 CEO 侧。

**FX-10 软着陆卡回关入口裁决（2026-12-05 22:5x，26e7b309）**：gate NEXT=none 第 2 轮空转，14 条 blocked 里唯「design」面归本线裁决——FX-10「软着陆卡『章末礼留着，回关再领』缺卡面 1-tap 回关入口」。**裁决＝明确不做 1-tap 按钮**（accept 分支含「裁决不做」）：①§9.6 #2 已定「软着陆主钮=下一站（到站推进）」，不改；②竖屏明信片板占中段 y804–1364（`BuildPostcardPanel` 板 880×560 @(0,124)），四周无干净空槽，加次级钮必挤压/重叠＝过度工程化，违「简单干净优先」；③「回关再领」不是假承诺——回主菜单→旅程→选关→重玩 3 跳路径真实存在，这是**诚实提示不是按钮承诺**；④文案合并句 `.Length==25` 已满格（`TestSoftSettleNoteText_TruthTable` 锁 ≤25 单行），改口必破预算或缩短 gamble 子句降清晰度。**可复用教训（跨项目）**：a) 设计裁决也要能在 accept 里「明确不做 + 留判据」——不是每个同审项都要产出代码，把「为什么不做」写死比硬加一个挤版面的按钮更专业；b) 「便利性（1-tap）」与「版面密度/一致性」冲突时，稀有边缘态（章末软着陆）取简单干净、把路径说清即可；c) 竖屏绝对定位版面加件前，先算所有已占矩形（明信片板/主钮/补给位/footer）的 y 区间找真空槽——不能凭「supply 隐藏了就空」想当然（supply 位 y800 与 title y790–940 重叠，soft-settle 时 title 在）。doc-only 回写：审计 FX-10 status→done、RETRO §4 加设计裁决行、HANDOFF §18 回执；无 .cs 改动，沿用 523 过/8 败基线，gate H1–H8 绿（blocked 14→13 / done 23→24）。

**2D 重构转向 + 专家团接入（2026-12-06，CEO 令）**：CEO 明令「吸嘟嘟是 2D 车机游戏，已有一批我通过的资产；之前 AI 在团结引擎拼得乱七八糟毫无美感、玩法也是垃圾，好好重构，拉最专业游戏开发专家团队，尽可能并行」。**红线**：不改 CEO 定版资产（login/**/*.png 14 张、桌面\吸嘟嘟\首页），2D 资产复用 STYLE-SPEC-v2 不重出。**已接入专家技能**：dudu-2d-producer（2D 资产正典）、aesthetic-core（审美总控·0-5 分卡+E1/E2 证据）、aesthetic-ui-icon/aesthetic-visual（诊断席各自带）、game-ui-ux、unity-2d、unity-ui、unity-game-architecture、agent-librarian（库长席，总册 cph4/agents/AGENT-LIBRARY.md，游戏专家 11 席 ccgs 族）。**诊断面（阶段一，4 席并行只读）**：UI/场景审美席、玩法机制席、资产盘点席、场景装配架构席。**实测基线**：玩法线 selfdrive_gate H1-H8 绿、523 过/8 败、audit 52 项 open=0/done=24/blocked=13（剩全卡 CEO 样机/GUI 线/美术/S3）；PV v9f phase=P7、next_action=B-8 复盘（RETRO-v9f 未落）、成片 1080p60+竖版已出。**自动化重建**：本机活跃机队任务 8 个全停（StructureCheck S4U 无管理员令牌禁不掉，只读体检保留）；两个旧 Cowork 会话改判据驱动+群审+反空转版重启（PV 10min `98d1d96f…`/玩法 4h `9e7e8e15…`）；PV 轮次手动触发实证 running。**STYLE-SPEC-v2 正典真实路径**：技能文档里的 `C:\Users\sjs20\Desktop\FluxGroup\.codely-cli\tmp\gimmeall-2d-refs\STYLE-SPEC-v2.md` 已失效（Desktop 旧镜像），D 盘工作区 rg 无 STYLE-SPEC 文件——资产席需实查真实落点，勿信技能里旧路径。

**阶段一诊断结论（2026-12-06，专家团 6 席回执，接续重构的依据）**：
1. **资产底盘（资产盘点席）**：不用重出图。工程已有 44 件 kit 控件（panel/button/pill/icon/badge/toggle，`Assets/_Project/UIKit/Art/Resources/kit/`，有 `Tests/Editor/TestKitAssembly.cs` 44 件全量装配+三带+尺寸档+Sliced 断言背书）+ login 14 张定版（scene 5 与 female 5 逐字节同；桌面「首页」9 张与其一一对应，禁改）+ 72 造型单件 `production/launch/brand/characters/variants/cells/dudu_skin_*.png`（418×418，非控件）。真缺口仅 1 件 S 级 `icon_chest`（`UIArt.Icon("chest")` 无映射、已程序化降级）；`kit_btn_menu_m` 在库未验；loading final_01..05 已退 `_retired\loading-20261202\`，`Raw\loading\current\` 50 张在役母版重入库即可不需重出。**STYLE-SPEC-v2 原始产物链（sheet/cut/final/manifest）整条丢失**，B 类 verdict=pass 不可核验，规范精神固化在 `UIArt.cs:23-35` 注释+TestKitAssembly。
2. **"乱/没美感"落点（UI 审美席，E1 亲眼看 4 张真实帧）**：aesthetic-core 8 项★全 <4 未过线；**字号维触发否决**——车机 1920×720 下 `Home.prefab` `m_FontSize=15` 经 `UIRoot.cs:143 matchWidthOrHeight=1f` 实机仅 10px（<14px 硬线）；44 个 RectTransform 中 18 位置/29 尺寸非 8pt（`x=-163.70668`/`w=403.41336`）；**双真源漂移** 代码 `MainMenuScreen.cs:263 cardH=790` vs prefab `Card h=902` 差 112u；去 AI 感三件套齐（大圆角玻璃+糖果渐变+丁香色），竖排品牌字与孤立粉 P 标为模板残留；一屏 5 焦点。**重构目标态**：三带布局（顶带 y54..190 星沙/任务右对齐 chip176×40 gap16；中带 y208..728 左玻璃卡480×520@x208+右 CEO 定版插画640×640@x1120；底带 y760..1000 主CTA480×96@x208/y784+次钮3×112×56@y912）+8pt 网格（间距仅 4/8/16/24/32）+字号三级 56/28/16（比2.0/1.75）+配色 Cream#FFF8EC 60%/Ink#4C3D33 30%/Pink#FFB3C6 10%(唯一饱和色只给主CTA)+金#F3C56A 仅货币≤2+圆角24/12/6+阴影1层α≤0.14方向(0,-2)+玻璃只留卡片一层；验=出1920×720/1920×1080/2560×1080 三张实帧重打★项≥4。登录/HUD/结算大图 read_image 预检超时记 E3 未冒称 E1。
3. **代码审查纠正（代码审查席）**：最近 6 提交（effdaa97 等 PV B-9/B-4/C-8+FX-10 回写）**零 .cs 改动**，点名的 QA-5/6/FX-09/SY-07 实际在更早提交（2da38d70/f3d39ae2/02a36bde/e25e64a8）；逐项核查空引用/漏清状态位/Fake-null/Awake 先于赋值/域重载漏订阅/默认值漏传**未发现真 bug**。**勘正旧记忆"~20 个嵌套 MB 死桩"**：实测 14 个（`Kernel/PrefsFlush.cs:72` 是顶层类已排除），全仓 `*.prefab/*.unity` 中 `m_Script:{fileID:0}` 命中 **0**，14 宿主全是运行时 new GO、无死代码——是规范债非现存死桩，UIKit 下 3 个（LegacyLayerRebind/NumberRoll/FlyToTarget）属 art-seat 租约勿动。可立即落地前 3：①统一 QA-6 续时位关号守卫（App/Tests 复制 `ScriptedSuctionPilot.cs:201-204` 的 `_levelId` 过滤）②搬非 UIKit 的 11 个嵌套 MB 到顶层同名文件③把 CANON-v2 §105 变静态闸（嵌套 MB=0，UIKit 豁免）。
4. **门禁假绿（门禁走查席，另见 gate-integrity.md「假绿十形态」）**：10 条逐条反例，其中 4 条（S1 H4 租约恒OK/S2 H8 空审计印全部done/S5 H6 按 mtime 取首个 TESTSUMMARY 可被 999|0 假日志骗/S6 H5 age_h 只打印不设闸）命中 7x24 地基 `selfdrive_gate.py`，已派修复席带四条负控真跑验证。另 6 条在 PV 门禁（beam_check/clip_metrics 无条件 return 0、p2_audio 空窗当 0 与 voice 既分类又免检、p0_round2 短段静默丢弃、TestInLevelChoiceFlow 常量自证）。
5. **PV 音频闸已落地实证**：`Tools/pv/pv_audio_gate.py`（8763B）阈值 `from mix_v11 import TARGET_I,TP_CEIL` 单源、唯一新增判定 `abs(I-TARGET_I)<=0.5 and TP<=TP_CEIL`，复用 audio_probe/audio_measure/p2_audio_check；报告 `build/_log/pv_audio_gate.json` overall=PASS（I=-14.1/TP=-2.3），四条负控精确打红。观察项（非 gate 失败）：C10/C9′/C14/N7/N8 五镜贴顶 -2.3~-2.4dBFS、疑似爆音 8 处=听感缺陷待判。
6. **场景装配根因（场景架构席，解释"越修越乱"）**：`Assets/Scenes/Main.unity`（唯一入包场景）仅 1 个 GameObject「Main Camera」，无 Canvas/EventSystem/UI；整棵 UI 运行时由 `UIRoot.cs:93-176`(BeforeSceneLoad new UIRoot→Canvas→Scaler→Raycaster→SafeArea→CarLayout→EventSystem)+`ScreenRouter.cs:87-93`+三个 *Screens.cs 在 AfterSceneLoad 各 AddComponent 拼出——代码装配 209 `new GameObject`+328 `AddComponent`+161 `SetParent`，编辑器无 WYSIWYG 故对齐只能代码试错。双真源：`MainMenuScreen.cs:56-59` prefab/代码双分支+`456-487` 缺引用就 Destroy 子树递归 Awake 回退，`HomePrefabBinder.cs:24-50` 18 条节点路径回填、美术改 prefab 被回退路径抹掉。魔法数散落：181 处字号字面量、270 处 `new Color`、常用色跨 3-4 文件重复，屏注册靠 `case "MainMenuScreen"` 字符串 switch，MainMenuScreen 等被 partial 切 3-5 片+车机/竖屏双实现。14 嵌套 MB 中 6 个在 UI 链（SortingLayers/NumberRoll/FlyToTarget/HealthNoticeScreen/ParentKeyGuide 等），Home.unity:826,1084 有类名失配 MonoScript 桩（`m_ClassName: CarLayout/Xxx` vs 真顶层 `GimmeAll.UI.Xxx`），但全仓 `m_Script:{fileID:0}` 命中 0=是"不可序列化+类名失配"非字面空桩。**7 步重构**：①新建 `UIRoot.prefab` 权威根+Main.unity 只放实例，UIRoot.cs 收敛为找根校验（不改 Glass/**）②`ScreenRegistry.cs`(SO)+`ScreenRegistry.asset` 替代字符串 switch，删三个 *Screens.cs 合唯一 App/ScreenComposition.cs③`UILayout.cs` 锚点预设+LayoutGroup 构造器，坐标改读规格表④`UIWidgetFactory.cs` 吸收各屏私有小件⑤`UITheme.cs`+`UITheme.asset` 只读引用 Glass/LiquidGlassStyle 常量、分 3 批替换 181+270 魔法数⑥车机/竖屏各一份屏 spec asset⑦删债（LegacyLayerRebind/回退建树/partial 合并 Home.unity 失配桩要美术确认）。**标红禁区**：UIKit/Glass/**（art-seat 租约）、login 14 张（CEO 定版）、Home.prefab（CEO 验收快照，迁移期不得重生成）、桌面首页/logo 定版（只改引用排版不改图）。

**群审两席判 NEEDS-FIX（2026-12-06，第一波提交 875422a4，未合并）**：流程席+代码席独立交叉验证同一 P0——L3「扫」与灰团清理/过关入账脱钩：划14拍触发情绪爆点+彩屑但14团灰没清、关卡未完成，反过来真吸干净则情绪0/灰度1.0无演出（`GrayscaleDriver.cs:139-162`/`SuctionField.cs:664-672`/`GoalTracker.cs:105`）；数据上 L3 改成扫、玩家流程上仍吸，付费点情绪爆点可跳过。代码席额外：P1 恒真断言 `Test_05 failed==0`（从没建 LevelTimer、TimeLimit=0 不会倒计时）；P2 规格口径分裂（LEVEL-DESIGN-v2.md:49 仍 1.1u/动词吸、front3_check.py:220 仍断言 1.1 且白名单无 sweepVerb、GrayscaleDriver.cs:18 注释 +700 实为1400）；P2 曲线 10→11 件跳变 0.36；P2 ④号期望值自参照。**处置：不合并**，修复席带 TDD+负控修 P0/P1 并补「14拍↔14团真清除↔LevelCompleted」串联断言，代码席补充项已 send_message 注入避免第三轮返工。

**引擎版本假红判例（2026-12-06，跨项目复用）**：修复席报 `LiquidGlassBackdrop.cs:114 cam.AddComponent<T>()` 报 CS1061（称 t15 的 UnityEngine.Component 无 AddComponent）、想加「编译兼容扩展」hack。**核实=假红**：工程 `ProjectSettings/ProjectVersion.txt` 明确 m_EditorVersion=2022.3.62t19、m_TuanjieEditorVersion=1.11.2，本机装有 t15/t17/t19 三个引擎，修复席用了 t15 的 CoreModule.xml 查 API；该行一直存在且 t19 下 `qa06b-compile1.log`/`qa06-full-tests2.log` 均 Tundra build success、error CS=0。**铁律**：批处理引擎路径必须从 ProjectVersion.txt 读、不写死/不选错；遇 CS1061 先核对引擎版本与历史编译日志，别急着往禁区加 hack 掩盖版本问题（同族旧判例：feature_gate 默认 t17 而工程已 t19 导致路径过期）。

**前三关玩法重构第一波·群审闭环（2026-12-06，合 main HEAD 19ab9034，回执 HANDOFF §19 / 提交 aee9b6ae）**：这是"群审如何抓出作者自审+负控都漏掉的 P0"的完整实证，可复用流程。链条：实现席 875422a4（TDD 先红 1|5→全量 529|8、4 负控打红、自审全绿）→**两席独立群审交叉同一 P0**（L3「扫」与灰团清理/过关入账脱钩：划 14 拍触发情绪爆点+彩屑但灰团没清、关卡未完成，反过来真吸干净则情绪 0/灰度 1.0——数据上改成扫、玩家流程上仍吸，付费点可跳过；`GrayscaleDriver.cs:139-162`/`SuctionField.cs:664-672`/`GoalTracker.cs:105`）；代码席另抓恒真断言 `failed==0`（从没建 LevelTimer、TimeLimit=0 不倒计时）、规格口径分裂（文档 1.1u/checker 1.1/注释 +700 实 1400）。→修复席 774ddadc completed_partial（主判据 PASS 但败 12>8、2 负控没跑；**诚实报 partial 不谎报**）→收尾席 149f6a78（删误还原辅助断言、补 2 条 P0 负控 `Logs/negctl-p0-{1,2}.log` 打红+SHA256 还原、修真根因 `DustTarget.SweepModeBlocked` 静态位跨用例残留致 11 败→Cleanup 复位→532|8）→rebase 到 main 6df020a5（PV B-8 自动轮次提交，**消除 PV-STATE 假交集**：分支落后导致的"交集"靠 rebase 自动消失，不是真冲突）→ff-only 合 main。**可复用教训**：a) 作者自审+全绿负控≠可合并，两席独立审（代码席按文件行号找真 bug、流程席按玩家流程找卡点）才抓得出"数据改了流程没改"的 P0；b) 静态位/单例状态跨用例残留是 EditMode 测试假绿的隐蔽源，Cleanup 必须复位所有改过的静态位；c) worktree 与在飞件"交集"要先 rebase 到最新 main 再算，否则把主干新提交误判成冲突；d) 修复 agent 预算耗尽时如实报 partial 正确，收尾派工给明确遗留清单即可；e) 每波合 main 后 HANDOFF 留 §回执（定向 add，只 +19 行）+ 放租约（`release <id> --owner <席>`，别用 --session）。**16 项入册**：新增 `Front3VerbCatalog.cs` 真值源、六条 EditMode 断言 +「14 拍↔14 团↔LevelCompleted」串联断言、BinMissed 接 SfxFlow 真消费、L3 扫教学、曲线连续、规格口径 2.2u/扫/1400。UI 视觉重构目标态已出但 L1.uikit 租约被 art-seat 超期占用（2174m>480ttl），按并行纪律未碰待裁决。

## 九、2026-12-06 P4 W7 标定实测判例（窗口编辑器 Play，可复用于任何"跑一局取数"）

**① 计时必须用墙钟，禁用 `Time.unscaledDeltaTime` 累加。** `EditorApplication.update` 一帧里被调 12–15 次，每次累加同一个 delta → 时间放大 12–15 倍：本次实锚 20s 墙钟算出 `t=295`（假超时）、diag 自算 `fps=2.0`（真实 53.6–56.8）。判据：`frames / 墙钟秒` 与 `frames / 自算秒` 两值一比就知道有没有放大。

**② 中和 hit-stop 必须按档位，禁用 `HitStop.Reset()`。** 它无所有者/档位判定，`timeScale=0`（`DriveLockGate` 行车锁安全暂停）也会被解成 1，还会抹掉同帧 `Request` 的合并态。正法＝只中和 `HitStop.FrozenScale`(0.05)，并在注释写明「会掩盖 timeScale 卡死诊断、禁复用于回归/生产」。

**③ 比例量先验量纲。** 拿 `ActorDudu.WalkBounds`（1.3×0.8 world）当「框」算半径比 → 得到 4.4 的荒唐值；改用相机可见高（`orthographicSize*2`=15.0）才得到可解释的 0.209→0.293。写比例必须标清「半径/框高」还是「直径/框高」（差 2 倍），并打 `cam=ortho|persp|none` 区分降级。

**④ 「功能测不到」先做流程可达性走查，不要先怀疑实现。** 本次「AI 伙伴占比测不到」不是席位没建，是三叠因：`HealthNoticeScreen.cs:432/485`（`-autopilot` 下忠告屏 0.5s 自起关）→ `Bootstrap.cs:273`（起关公共通道无条件 `ConsumePartner()`，伙伴意图是**一次性静态位**）→ 续玩落 L3 而 L3 是扫动词关（`DustTarget.SuctionBlocked=SweepModeBlocked`，14 件全不可吸，分母 0）。可复用判律：**一次性意图静态位 + 单一公共起关通道 ＝ 意图必丢**；测量件要按「状态闸 + 指定可测关」起局，不要抢跑。

**⑤ 一个工程同时只能有一个编辑器。** 前一个窗口 Play 还在跑时再起 `-batchmode` 编译会直接崩（rc `0x40000015`）。编译前先 `Get-CimInstance Win32_Process -Filter "name like 'Tuanjie.exe'"` 确认清场。

**⑥ 窗口 Play 会把 `ProjectSettings/*`（`runInBackground` 等）与上百个 `.meta` 重写进工作区**（本次 154 文件噪声）：提交只按路径 `git add -- <本线文件>`，其余 `git checkout -- .` 丢掉；否则把别人的导入噪声与项目设置变更一起提交。

## 十、GP-14 行走带 / 场景导入契约（2026-12-07 自驱轮）

**事实（可复算）**
- 背板/行走带全由 `BackdropBoard.SceneBounds` 派生：`ShowLarge` 原尺寸落位 → `WalkBandFor` 得带
  （内缩 6% 宽、带顶=场景下方 60% 高再减 0.44×内缩）。场景图 PPU 错一档，行走带就整档错。
- 契约正身＝`App/SceneContract.cs`（Ppu=37.5、MaxTextureSize=1024、章节 20.48u / 站点 27.31u）。
  导入侧 `ArtImportRules` 与运行侧 `BackdropBoard` 同读它——禁止再写字面量。
- 正确读数：章节带 **18.02×10.52**、站点带 **24.03×6.86**（视野 21.7×15.0 实测 / 契约 20×15）。
  任何小于 ~12u 宽的带＝PPU 又掉了（1.32×0.77 = PPU512 的指纹）。
- 修复后 L1（46 件）驾驭仪：女宝中位 5.93s、男宝 8.09s、无技 10.88s（均 46/46 三星）；
  伙伴 AI 13/46=28.3%（cap 35%）。旧 W7 表整组作废（在小盒下测的）。

**判例（跨项目可复用）**
1. **目录改名后，AssetPostprocessor 里的 `Contains("旧/路径")` 谓词会静默失效**——症状不是报错，
   而是资产落进兜底档（PPU/尺寸/压缩全变），且只在「重新导入」时爆发；已有 meta 看着正常。
   体检法：`rg "Game/Art|UI/Art" Scripts` + 抽查一张 meta 的 PPU 是否等于契约。
2. **负控还原禁止全局替换**：为打红把 `37.5f→512f` 再换回来时，同一字面量在兜底行也命中，
   等于把全项目精灵放大 13.65×（只在下次重导爆发）。还原后必须 `git diff` 逐行确认，不只看测试绿。
3. **相机开始真实巡游后，一切「世界坐标假设相机在 (0,0)」的全屏元素都会坏**：灰幕（露底）、
   固定 y=7.5 的礼花（0.4s 寿命落不进画面）、围观者锚点（首帧 cam.aspect 还是全屏比例）——
   统一改成「相对 Camera.main 取景框」，参照实现=`AmbientLoopLayer.LateUpdate`。
4. **归一化会掩盖回归**：ShowLarge 把超宽母版压回契约宽后，尺寸断言仍绿；必须另锁导入产物
   （`texture.width ≤ 1024`）才算测到。
5. **Unity 在 maxSize 降采样时会保世界尺寸**（2048px→1024px 时 PPU 37.5→18.75，bounds 不变）：
   「钉 1024」只省显存，不改变世界尺寸；要改世界尺寸只能改源图或改 PPU。
