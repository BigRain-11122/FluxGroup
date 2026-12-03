# 吸嘟嘟 · 我的认知正本（2026-12-03 立，覆盖此前所有零散记忆）

> CEO 令「你好好梳理一下认知和记忆，不要再来这些傻逼错误了」。
> 本文是我在这个项目上的**唯一行为准则**。与此冲突的旧记忆、旧文档，一律以本文为准。
> 每次开工先读本文，再读 `docs/CANON-v2.md`。

## 一、这个项目是什么（一句话）

车机与 Steam 上的**纯 2D** 治愈系「吸东西」游戏；玩家带一只吸嘟嘟，把场景一点点吸干净。
首发两端：车机 Android（HMI，16:10，主力）与 Steam（Windows64）。

## 二、谁干什么（边界，别越界）

| 我干 | CEO 干 |
|---|---|
| 代码、场景/预制件、资源导入设置、门禁、构建脚本、实帧取证 | 美术定稿、玩法拍板、商业与服务器（物理件）、最终眼感验收 |
| 把东西摆好、能跑、有证据 | 说"不对/难看/重做"，我改 |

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

## 五、正典索引（只读这些）

| 主题 | 文件 |
|---|---|
| 唯一索引 | `docs/CANON-v2.md` |
| 2D 官方规约（我必守） | `docs/architecture/2D-OFFICIAL-RULES-v1.md` |
| 重构纲领（含分包） | `docs/architecture/REBUILD-2D-PLATFORM-v1.md` |
| 目录规范 | `docs/architecture/REPO-LAYOUT-v2.md` |
| 屏幕与场景 + 模式设计 | `docs/family/SCREEN-MAP-v1.md` |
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
| 构建场景只有 `Main.unity`（仅 Main Camera）；UI **100% 运行时代码装配**；`Home.prefab` 是孤儿（零代码引用） | ❌ S1 尾段未完成——这是"CEO 要可视化编辑"的最大阻塞 |
| `com.unity.textmeshpro` 已装但 `Assets/TextMesh Pro` 未导入、零使用（仍 legacy `Text`） | ⚠️ 待定：导 Essentials 或撤包 |
| `module_lint` 既有债：F6.social / App 带 `Wx` 禁用依赖；`K0.contracts` 目录缺失 | ❌ 未动 |
| 测试 473 过 / 9 败（资产缺件：companion×24 / scene_room_thumb / dudu_idle 图集 / wc_pill PPU / font-glyph-set / icon_share） | ❌ 未动 |

**两个工具坑（当天实踩）**：
- GUI exe（`Tuanjie.exe`）用 PS `&` 直调不等待，后台壳 0.8s 退出即 job-object 连坐杀编辑器（日志都没来得及写）——无头编译一律 `Start-Process -FilePath … -ArgumentList … -PassThru -Wait`。
- `git commit --amend -- <paths>` 把路径折进的是 **HEAD**（当时是 pv 提交），不是你以为的那个提交——分组提交后要 `git show --stat` 核对每个提交的文件归属。
