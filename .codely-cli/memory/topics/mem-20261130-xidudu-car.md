# 吸嘟嘟·车机版（GimmeAll CAR）项目全景 — 2026-11-30 实测摸底

> 用途：新会话接手该项目时的第一份事实底稿。所有结论来自当日工具实测与仓内正典；易漂移项（进度/关卡数）以仓内 git 与 docs 为准。

## 1. 三版本拓扑（最大的坑：投影树不是正本）

| 版本 | 名字/包名 | 位置 | 性质 |
|---|---|---|---|
| 车机版【正本】 | 吸嘟嘟（车机版）/ `com.fluxgroup.gimmeall.car` | `D:\FluxGroup\gaming\MiniGame\09_吸嘟嘟_GimmeAll_CAR\GimmeAll` | 活代码，唯一可改处 |
| 微信小游戏版 | 吸嘟嘟（小游戏版）/ `com.fluxgroup.gimmeall.wx` | `09_吸嘟嘟_GimmeAll_WX` | 只读镜像，禁止改代码 |
| 构建投影树 | `.variant=CAR` | `D:\FluxGroup\FamilyBuild_CAR` | 从正本镜像出包用，禁手改，会被覆盖 |

依据 = `docs/fleet-notices/OB-20261104-1435-GIMMEALL-NAMING.md`（含六条工程规则：构建前强制同步正本、名/包名单点写、提交前跑 `Tools/unity_conventions_check.py` 等）。

正本仓已模块化：`Assets/_Project/{App, AudioKit, EditorTools, F1.Capture, F2.Progression, F3.Car, F5.Monetization, F6.Replay, F6.Social, Kernel, UIKit, Tests}`（旧 Ads/Gameplay/Levels/UI 目录名已不在）。

## 2. 产品定位（现行口径）

- premium 亲子家庭座舱游戏：买断（国内 ¥38/首发 ¥28，海外 $9.99–14.99）+ 家庭包 ¥58 + 皮肤 ¥6–18 + 章节扩展；覆盖 2 台设备。
- 明确不做：广告/IAA/订阅/月卡/战令/抽卡/内购货币/体力/签到/每日任务/离线收益。
- 版号：任何付费都触发，最快 9–12 个月；版号前国内零付费入口，车机先给 OEM 免费 demo。
- 世界观正典 = `docs/family/WORLD-CANON-v1.md`：嘟嘟=「把日子吸亮的那只手」，胸前金沙漩涡是不可改的身份锚；尘/灰/光三族；治愈、无失败、锁关系不锁关卡；明信片=「我们真的在这儿待过」的物证。
- 两条内容腿：正册=「去哪儿玩」（原 18 章×5=90 关）；车机站点=「什么时候玩」（A 充电小站/B 放学路/C 服务区/D 泡泡浴/E 家门口/F 归家，情绪六字 满·暖·野·得·快·圆）。

## 3. 内容重构（11-27 CEO「现在是重构了」）

- `docs/family/REFACTOR-MAP-v1.md`：旧 18 章/90 关 → 新 **7 族 33 关**；搬 4 章、改 14 章、**15 关（45%）必须新做**；`study` 族旧内容完全不存在（5 关从零）。
- 代码实况：旧战役 90 关在册（`ContentCatalog.PlayableCount=30`）；站点目录 Station1=5、A=5、B=5、C=5、D=5、E=2、F=5 → **32 关**，另挑战带 9 关容量 → 与 33 关方案基本对齐。
- 招牌件换皮 5 件中已完成 2（`sig_rollfuzz`、`sig_blanketknot`），余 3 待出图。

## 4. 玩法（`MODES-DESIGN-v2.2` + `GAMEPLAY-CORE-ADAPT-v1`，2026-11-30）

- 手感不动（按住吸）；两种关卡形态：探索关（单人，大场景+相机跟随）与**竞技场关**（一屏 14.4×10.8u、相机固定）——多人只在竞技场。
- 席位模型：Seat0–3 四色嘟嘟，SuctionField/ComboTracker/SneezeSystem/计分全部按席位拆；当前代码 `SuctionField` 仍是静态单例，拆实例是多人地基（影响 461 个测试，未评估）。
- **多人主线 = 手机扫码当手柄**：车机起 HTTP+WebSocket（局域网），大屏出二维码，手机开 H5 触控板；覆盖 100% 车型、可不依赖 OEM 屏输入。
- 模式：合作 C1 一起吸 / C2 接力吸 / C3 指挥官；对抗 V1 圈地 / V2 拔河 / V3 抢收；团队 T1 家庭杯。对抗败方零惩罚，赢家多一顶纸皇冠。
- 分期：P0 网络可行性 → P1 单人时限改造 + SuctionField 拆实例 → P2 PhoneLink + C1/V3 → P3 其余 → P4 行驶中后排局。

## 5. 车机技术铁律

- **玩法区永远 4:3**：`playfieldAspect = clamp(screenAspect, 0.75, 1.3333)`；16:10（2560×1600）→ 玩法区 2133×1600、双翼各 213px；超宽只做只读侧翼，禁位图拉伸。生产母版 = **2880×2160**。
- 触摸：单键 ≥360px（2880 宽口径）、正文 ≥24sp、主文本 ≥32sp、深底高对比、夜间不闪白。
- 车机模块 `Assets/_Project/F3.Car/`：`CarAppLifecycle`（前后台/音频/60 帧唯一写入点）、`CarCabinBridge`（多屏推图）、`CarCabinMock`、`CarPerfProbe`、`DriveLockGate`（P 挡行驶锁 + AudioListener.pause）。
- 构建：ARM64/IL2CPP（`scriptingBackend.Android=1`）；**HMI Android 授权已于 11-05 在 t17 编辑器上生效**（构建日志 productName "Hmi Android"），但日志报 `Native extension for HMIAndroid target not found`，且构建常被「编辑器同工程占用」阻断（`BUILD-VERIFY BLOCKED editor-open`）。

## 6. 产物与性能（截至 2026-11-30）

- APK：`Build/android/GimmeAll.apk`，132.9MB，**2026-11-05 23:21**（已落后代码约 3.5 周，只能当"能跑"证据）。
- Win64：`Build/Win64/吸嘟嘟V0.10.20`（11-24）。
- 性能：桌面 3840×2160 代理测 59.4fps / p95 16.67ms（`docs/car/PERF-REPORT-20261124-235250.md` 自注"不是 8295 实测"）。
- 车机适配闸：kit 按键 208px→360px 重出后 `car_adapt_check` 由 144 红转 **PASS**（60 条 TIGHT=零余量）。
- PV：`Tools/pv/dudu_pv_2560x1600.mp4`(62.7MB)/`dudu_pv_1920x1080.mp4`(29.4MB)，另有实机高光 `reel.mp4`(33.1MB)。规格正身=30s、五段结构、实机 ≥80%、AI 镜≤2 条；旧 37s 全 AI 版已判负退役。

## 7. 卡点（按优先级）

1. **手机手柄 P0 未验**：车机热点能否开、第三方 App 能否监听端口、热点是否 AP 客户端隔离 —— 每家 OEM 不同，必须真车/车机盒子半天实测；不通则多人主线降级为同屏多指。
2. **无 8295 真机**：4K/60/CPU·GPU≤30% 硬门无法验收。
3. APK 落后 3.5 周 + 构建被编辑器占用阻塞。
4. 单人时限压力未实装（设计自述"单人不好玩，多人全白搭"）。
5. 33 关里 15 关要新做；图鉴 17 只按族重贴未做。

## 8. 关键文档索引（均在正本仓内）

- 方向：`docs/FAMILY-EDITION-MASTER-20261023.md`（已被 11-27 车机优先令部分覆盖）
- 车机计划：`production/reports/CAR-EDITION-PLAN-20261127.md`、`production/reports/KICKOFF-20261127.md`
- 车机规格：`docs/car/CAR-ADAPT-MATRIX-20261024.md`、`docs/car/car-screen-profiles.json`（10 档）
- 玩法：`docs/family/MODES-DESIGN-v2-20261130.md`、`GAMEPLAY-CORE-ADAPT-v1-20261130.md`、`GAMEPLAY-COOP-DESIGN-v2-20261130.md`
- 内容：`docs/family/REFACTOR-MAP-v1.md`、`WORLD-CANON-v1.md`
- PV：`Tools/pv/`（RETRO-PV-20261130 / AGENT-POLICY / PROMPT-PACK-v1 / pv_beat_probe.py / reel_highlight.py）

## 9. UI 资产与草稿管线（2026-11-30 建）

- **loading 单张成品**在 `Assets/_Project/UIKit/Art/Raw/loading-v2/`（`loading_cozy_*` / `loading_home_*` / `loading_brand_wordmark_*`，2048×1280=16:10 整比，可无损铺 2560×1600）；`Resources/loading/loading_final_0X.jpg` 是**候选拼版**不是单张，别当背景用。
- **kit 件**在 `Assets/_Project/UIKit/Art/Resources/kit/`：`kit_panel_blank_xl`（奶油托盘）、`kit_cta_swirl_xl`（珊瑚 CTA）、`kit_toggle_on/off`、`kit_sparkle_gold_xs`、`kit_btn_*`（360 档已重出）。根目录另有 `logo_mark/logo_horizontal/logo_cn_wordmark` 与 `ui_car_*` 车机毛毡套件。
- **字体**：`Assets/Resources/Fonts/` 只有 `CNFont.ttf` 与 `ZCOOLKuaiLe.ttf`（无衬线/无宋体，做"高级感"只能靠留白与字号层级）。
- **UI 快速评审管线**（不等编辑器、不进 Assets）：`Tools/ui-drafts/<页名>/` = HTML + 复制进 `assets/` 的素材副本 + Playwright 截图。
  渲染命令：`python -c` 起 `sync_playwright`，viewport 2560×1600，`page.evaluate('document.fonts.ready')` 后截图；中文路径用 `pathlib.as_uri()`。
  本次产物：`Tools/ui-drafts/login-v1/`（`login-v3.html` 正稿=首屏#title + 登录#login 两态；`v3-title-2560x1600.png`、`v3-login-2560x1600.png`；`SPEC.md`）；v1（卡片式）、v2（电影字幕式）保留作 A/B 反例。

## 10. 启动链 + 门禁验证管线（2026-11-30 建）

**平台事实（已核）**：AAOS 质量规范 DD-2 = 游戏类行驶中不可启动、UI 不可见、音频必须停且不可恢复；`CarUxRestrictionsManager` = 行车时只有 distraction-optimized 的 Activity 可显示，前台非 DO 会被**系统停止**。国内 OEM 无统一 API，须自建兜底。

**决策（正典=`docs/family/LAUNCH-GATE-DECISION-v1.md`）**：行驶锁按构建档 `CAR_OEM_BUILD` 默认开、桌面档默认关；判定只在**启动/回前台各一次**，不做运行中轮询（遵 CEO 11-26「不要检测行驶锁，留接口」）。启动链正典=`docs/family/LAUNCH-FLOW-v1.md`（三态 Parked/Driving/NeedsConfirm，无通道走一键确认）。

**验证管线（关键：不用关用户开着的编辑器）**：
1. 正本跑 `python Tools/family_line.py --sync-only` → 镜像到 `D:\FluxGroup\FamilyBuild_CAR`（robocopy rc 3/1 属正常，看 `pass`/`missing_cs`）；
2. 在该投影树跑 `Tuanjie.exe -batchmode -nographics -projectPath D:\FluxGroup\FamilyBuild_CAR -executeMethod GimmeAll.Tests.HeadlessRunner.RunAll -logFile <log>`；
3. 单轮约 70s；取 `TESTSUMMARY|pass|fail` 与 `error CS` 计数。
**时序坑（判例）**：新增 `.cs` 首次进 batchmode 会「先编译后导入」→ 报 `CS0234 类型不存在`，同一命令**连跑第二次即干净**；别当回归。

**当前基线**：`TESTSUMMARY|470|9`，9 条全是 11-27 重构后的**资产缺件**（`companion_*.png`×24、`scene_room_thumb`、`dudu_idle` 图集只剩 1 slice、`wc_pill` PPU=512 期望 100、`font-glyph-set.txt` 未随 Assets 同步、`icon_share`/宝箱铸件）。看到 9 红先查这串，不是新回归。

**已落地代码**：`F3.Car/DriveLockGate.cs`（`OemGateDefault` + `-nolock`）、`Kernel/BootTrace.cs`（`[BOOT] interactive@x.xxs`）、`F2.Progression/HealthNoticeScreen.Show()` 打点、`Kernel/LaunchParkingPolicy.cs` + `Tests/Editor/TestLaunchParking.cs`（4/4 绿）。程序集关系：Kernel 程序集名 `GimmeAll.Kernel`、命名空间 `GimmeAll.Core`；F2.Progression 引用 Kernel 与 UIKit。

## 11. 玩家包首屏不出（2026-11-30 实锤·最重要的一条）

**症状**：Win64 玩家包启动后世界在跑、嘟嘟在、背景在，但**忠告屏/菜单/任何 UI 都不出现**；左侧还有一列溢出乱字。同一份代码在编辑器里正常。

**根因**：`ScreenRouter.ApplyState(Boot)` 只在 `GameStateChanged` 事件里执行；启动时状态本来就是 `Boot`，`Set(Boot)` 同态不广播 → 永远不会出示首屏。唯一兜底是 `#if UNITY_EDITOR` 的 `EditorBootTest`，所以编辑器正常、玩家包全白。

**修法**：`ScreenRouter` 加 `public void ApplyCurrentState() => ApplyState(GameStateMachine.Current);`，并在 `ProgressionScreens.Register()` 末尾调用一次。验证：`[BOOT] interactive@0.11s` 出现、忠告屏实帧可见。

**姊妹坑（首启判定）**：只靠新加的 `vh.boot.played` 会把**老存档误判成首启**（老档没有这个键）。正确判据 = `bootPlayed != 0 || 任一带清除位 != 0`（`MetaStore.LevelClearBits(0..3)`）。实锤日志：`firstUncleared=11|lcA=0x7E0001F` 却走了首启分支。

**架构口径（CEO 批「启动流程一塌糊涂」后定）**：**屏只报事件，路由唯一拥有者=组合根 Bootstrap**。禁在屏里 `GameStateMachine.Set(...)` 决定去向——每加一个条件就会多一个分叉，这是流程失控的结构性原因。

**出包与验证命令**：
- 出包：`python Tools/family_line.py --stage build --project D:\FluxGroup\FamilyBuild_CAR --platform win64`（**必须带 `--project`**，否则报「未给有效独立工程副本」）；产物 `D:\FluxGroup\build\output\GimmeAll.exe`，增量 7–23s。
- 玩家日志：`%USERPROFILE%\AppData\LocalLow\FluxGroup\吸嘟嘟（车机版）\Player.log`。
- 免窗口验证：`GimmeAll.exe -autopilot -logFile <log>`，看 `[BOOT]`、`[Game] Boot|src=…`、`PILOT|t=…|captured=…`。
- 物理点击不可靠：`desktop_focus_window`/`SetForegroundWindow` 会被系统拦；多实例时极易点错窗口（本次两个实例并存导致点到了浏览器）。验证优先走 autopilot 日志。

## 12. 首启/登录屏：资产、坑与版式铁律（2026-12-01）

**资产落位（已入工程）**：男女宝登录图各 5 张 `Resources/login/{female|male}/login_{camp|cloud|field|purple|sea}.png`（露营=camp 云端=cloud 花野/林间=field 紫梦=purple 海边=sea）；CEO 指定玻璃拟态设计稿五图 `Resources/login/scene/*.jpg`（源 `C:\Users\sjs20\Doubao\chats\2026-12-01\new-chat\login-design\`，深色玻璃 rgba(34,36,58,.40)/blur34/saturate165%/radius32/白边26%/樱粉#ffb3c6）；PV 粗稿 `Assets/StreamingAssets/pv_firstrun.mp4`；令牌唯一来源 `Assets/_Project/UIKit/GlassTokens.cs`。

**硬坑（实锤）**：①**`VideoPlayer` 不可用**——本工程程序集缺 `UnityEngine.VideoModule`（CS1069），PV 必须先启用模块；②**首启双条件** `everPlayed = vh.boot.played≠0 || 任一 LevelClearBits(0..3)≠0`，只删前者不生效，开发期用 `DevForceFirstRun=true`（`#if UNITY_EDITOR || DEVELOPMENT_BUILD`）强制每次首启；③改 .cs 前必须 `read_file`（会话级守卫）。

**版式铁律（本会话连续踩三次）**：禁任何**跨全宽色块压在插画上**（1920 宽底部条带会把角色从腰切断，实帧判负）；文字只放画面空白区，放前先确认该区有无主体；一屏一焦点（角色），主键不与主体重叠、版本号不压按钮；字级只用 56/40/32/24；一屏可点元素 ≤3。

**当前链**：忠告 → `FirstRunFlow` 选男宝/女宝 → `ContinueRequested` 进关；登录屏本体未实现。

## 13. 12-02 归档事故与恢复（**「资产全没了」的第一时间处置法**）

**现象**：正本目录只剩 `Assets\_Project` 空壳 + Library，`.git`/Tools/docs/production 全无，投影树 `FamilyBuild_CAR` 也消失。**不是删除**。

**真相**：`D:\FluxGroup\_attic\retired\FluxGroup-RETIRED-20261130\` 是整体退役归档，吸嘟嘟连 `.git`、全部资产、几天内的改动一起被搬进去了；原位被重建为空壳。

**判据（哪份是正本）**：`09_吸嘟嘟_GimmeAll_CAR` 有 `.git`（HEAD `bb4776ff`）+ `FirstRunFlow.cs` + 10 张登录图 → 正本；`吸嘟嘟_车机版_主工程` 无 `.git`、无新文件 → 旧副本，已隔离到 `_attic\retired\`。空壳改名 `..._EMPTY_20261202`。

**处置法（下次照做）**：发现"资产不见"先查 `_attic\retired\` 与 `_attic\trash\`，再谈删除；恢复只搬目标项目、同盘 Move 秒级；投影树用 `family_line.py --sync-only` 重建。

**batchmode 三个实锤坑**：①恢复后首次 `-executeMethod` 报 `class could not be found`（脚本库还没编译）→ 必须先跑一次不带 `-executeMethod` 的批处理；②`another Tuanjie instance is running with this project open` → 先关编辑器；③两者叠加时进程几秒就退，日志里只有 Fatal Error，别误当代码问题。

**字体（已闭环）**：阿里普惠体 Regular 从 GitHub 镜像 `liruifengv/alibaba-puhuiti` 的 `alibabaFont/zh-cn/Alibaba-PuHuiTi-Regular.otf` 下载，落到 `Resources/Fonts/ui_primary.otf`（**必须保留 .otf 后缀**，套 .ttf 会导错）。字体槽位设计=只认文件名 `ui_primary/ui_title/ui_number`，换字体只需覆盖同名文件，代码零改动。图标：`Assets/_Project/App/Art/app_icon.png`（1024×1024）。

**软著**：CEO 令暂不管，整套移到 `_attic\trash\20261202\软著申请材料`（46MB，可恢复）。
