# S2 产品质量席 ·「95% 好评率」可验证质量门（2026-12-06）

> 席位：S2 产品质量席。授权边界：**只做调研 + 写报告**；未改代码、工具、契约、裁决或其他文件；唯一写入 = 本件。
> 目标来源：D26 §5（CEO 新令，内部裁决）、D13、D22、`WORLD-CLASS-BARS-v1.md`、`ROADMAP-7X24.md`、`WORLD-CLASS-STYLE-BENCH.md`（W4）。
> 证据口径：`[公开]` = 带 URL 的页面/报道快照，抓取日 2026-12-06；`[内部]` = 本仓文档的“最后一次实测”记录；`[假设]` = 未标定，只作提示；`NOT ASSESSED` = 无实测/无回执，不等于 FAIL 也不等于 PASS。
> 本轮复跑声明：本席只做了**只读文件存在性检查**（见 §5.2），**未复跑任何门禁命令**。下文内部状态均为文档记录，需 QA 席复跑并带 commit 才算证据。
> 数值纪律：所有 Steam 数字带来源链接；D26 的数字标 `[内部]`；未标定的数字一律标 `[假设]`，不进 GO/NO-GO 判决。本件不写“碾压”“世界级”等不可验词。

---

## 0. 结论先行

1. **95% 是标签门槛，不是质量本体。** Steam 的“压倒性好评（Overwhelmingly Positive）”条件是评测数 ≥500 且好评率 ≥95%–100%；85%+ 且 ≥50 为“特别好评”，80%+ 且 ≥10 为“好评”。来源：[Steam 社区百分比表](https://steamcommunity.com/discussions/forum/0/1744483505466407549)、[Game World Observer](https://gameworldobserver.com/2022/08/30/terraria-1-million-reviews-steam-overwhelmingly-positive)、[Pirate PR](https://piratepr.com/treasure-trove/how-to-get-overwhelmingly-positive-steam-reviews)。CEO 的“95% 以上”因此可拆成**一个结果指标 + 十个前置质量门**；结果指标本身不可直接控制。
2. **对标头部在 95% 线附近并不宽裕。** 六款同类标杆中，4 款总评 97%–98%，Palworld 总评恰为 95%，**Valheim 总评 94%（Very Positive，未达 95%）**但近 30 天 97%。说明大体量长尾维持 95% 是持续成本，不是上线一次性达标。数据见 §1.2。
3. **当前不具备任何“95% 已可验证”的条件。** D26 §5 自身记“当前做不到”；本仓 A1–A10 无正式回执、无 build、无 Profiler、无 netcode/后端/分片/运维。壳层门禁有文档记录的 PASS（judge 63 组、asset-check 33/33、art_world_check 16/16），但那是对**判据与资产底座**的 PASS，不是对崩溃/性能/延迟/留存/退款的 PASS。
4. **三处标定冲突必须先裁决，否则闸会误杀或误放**（详见各门）：
   - 退款 <2%（D26）vs 公开开发者调研中位 9.5%（约 150 名开发者）——相差 4.75 倍，分母定义不同。
   - D7 ≥25%（D26）vs 移动游戏公开基准中位 3.4%–3.9%、前 25% 6%–7%、前 10% 11%–12%——相差约 6.4 倍，且买断制与免费-install 分母不同。
   - 崩溃免会话 ≥99.9%（D26）vs 游戏类公开目标 98.5%–99.2%（移动）/ PC 期望 99.7% ——来源平台不同，不能跨口径照搬。

---

## 1. 公开事实台账（调研结果）

### 1.1 评测口径

- Steam 商店页在英文 locale 下显示的是 **English Reviews** 子集；第三方聚合站（SteamDB / Steam250 / Steambase）使用全语言并按各自公式排名，**数字不可混用**。本件对标表统一取 Steam 商店页英文评测快照，避免分母混淆。
- Steam 标签阈值：≥500 评测且 ≥95% 为“压倒性好评”；来源同上。
- 评测可被开发者官方回复，Steamworks 明确“回复会显示在该评测下方并标记为开发者官方回复”，同时警告“不是每条评测都需要回复”“不要与评测者争辩”。来源：[Steamworks · User Reviews](https://partner.steamgames.com/doc/store/reviews)。
- 改评操纵是被禁止的：Steamworks 原文“Don't attempt to abuse or artificially manipulate the review system”“Don't solicit reviews in exchange for any games, DLC, money, or other rewards”“Don't ask customers to review your product from within your application”。来源同上。
- 退款官方条件：14 天内且游戏时长 <2 小时；抢先体验/预购的游玩时长计入 2 小时，14 天窗口从正式发售起算。来源：[Steam Refunds](https://store.steampowered.com/steam_refunds)。

### 1.2 头部同类标杆（Steam 商店页，抓取 2026-12-06）

| 游戏 | 类别 | 总评测（英文） | 总好评率 | 近 30 天（评测数） | 发售日 | 来源 |
|---|---|---:|---:|---:|---|---|
| Stardew Valley | 2D / 生活模拟 | 398,841 | 98% 压倒性好评 | 98%（6,820） | 2016-02-26 | [Steam app/413150](https://store.steampowered.com/app/413150/Stardew_Valley/) |
| Terraria | 2D / 生存建造 | 607,041 | 97% 压倒性好评 | 96%（5,773） | 2011-05-16 | [Steam app/105600](https://store.steampowered.com/app/105600/Terraria/) |
| Palworld | 2.5D/3D / 生存建造 | 191,286 | **95% 压倒性好评** | 99%（14,244） | 2026-07-09（EA 2024-01-18） | [Steam app/1623730](https://store.steampowered.com/app/1623730/Palworld/) |
| Valheim | 生存建造 | 277,084 | **94% 特别好评（未达 95%）** | 97%（26,759） | 2026-09-09 | [Steam app/892970](https://store.steampowered.com/app/892970/Valheim/) |
| Vampire Survivors | 2D | 129,315 | 98% 压倒性好评 | 98%（1,906） | 2022-10-20 | [Steam app/1794680](https://store.steampowered.com/app/1794680/Vampire_Survivors/) |
| RimWorld | 2D / 模拟 | 121,140 | 97% 压倒性好评 | 97%（1,920） | 2018-10-17 | [Steam app/294100](https://store.steampowered.com/app/294100/RimWorld/) |

补充：SteamDB 排名用带样本量修正的公式，与 Steam 原生百分比不同；[CBR 对公式的说明](https://www.cbr.com/steam-games-best-reviews-steamdb)。Steam250 当前 Top 250 中 Palworld 9.74、Valheim 9.71、Fields of Mistria 9.49、Timberborn 9.43、Subnautica 2 9.40（[steam250.com/top250](https://steam250.com/top250)，抓取 2026-12-06）；该站不公开同一页面的百分比，故本件只引排名分数，不自行反推好评率。

### 1.3 玩家量（仅作规模参照，不是本作承诺）

| 游戏 | 同时在线事实 | 来源与口径 |
|---|---|---|
| Stardew Valley | 历史峰值 236,614（2024-03-24，1.6 更新后）；近 30 日月度峰值 91,255 | [Steam Charts](https://steamcharts.com/app/413150)；月度表同源 |
| Terraria | 历史峰值 489,886（2020-05-16，SteamDB）/ 486,918（Steam Charts）——两家数值不同，各自保留 | [SteamDB 引用](https://icon-era.com/statistics/terraria)、[Steam Charts](https://steamcharts.com/app/105600) |
| Palworld | EA 期 2,010,117（2024-01-24）；1.0 发售期峰值 855,525 | [Windows Central](https://www.windowscentral.com/subsidiaries/gaming/palworld-rockets-onto-steams-top-10-most-played-games-list)、[GosuGamers](https://www.gosugamers.net/entertainment/news/78781-palworld-celebrates-850-000-concurrent-steam-players-after-1-0-launch) |
| Valheim | 1.0 发售数小时内 115,362（SteamDB 引述）；2026-09 月度峰值 307,757（SteamCharts）——窗口不同，不可互代 | [vgkami 汇总](https://vgkami.com/valheim-1-0-crossed-100000-steam-players-within-hours-what-the-numbers-mean) |

> D26 的“全球几十万玩家同时在线”是愿景口径；上表说明 95% 好评的同类产品确实存在 20 万–200 万 CCU 量级，但**首发即达到**与**长尾维持**是两件事，本件不为其设时间承诺。

### 1.4 常见差评主题（作为 G7 分类法的种子，不作为本作实测）

| 主题 | 公开证据 | 证据强度 |
|---|---|---|
| 引导不足 / 机制 poorly explained | VaporLens 对 Terraria 的评测主题抽取：“Lack of clear guidance”“Frustrating and unfair mechanics”；该站同时报 91% 正面情绪，与 Steam 97% 不同源，只取主题不取数值 | [VaporLens](https://vaporlens.app/app/105600/terraria) |
| 过度刷取 / 进度缓慢 | 同上：“Excessive grinding”；Solace Crafting 玩家评测中的资源分层、背包扩容 grind、内存泄漏 | [Steam 社区评测](https://steamcommunity.com/app/670260/reviews?browsefilter=toprated) |
| 存档损坏 / 崩溃 / 断线 | Palworld 上线后 v0.1.1.x 修存档损坏与大崩溃，v0.1.4.1 修约 7,000 Pals 导致存档崩溃 | [玩家时间线整理（二手）](https://www.reddit.com/r/Palworld/comments/1nuys6j/havent_touched_palworld_in_a_while_heres_a_full) |
| 作弊 / 客户端权威 | Pocketpair 承认官方服务器作弊并道歉，v0.1.3.0 加入反作弊；开发者称“无法立刻彻底杜绝”；第三方分析称“client authoritative” | [IGN](https://www.ign.com/articles/palworld-dev-apologises-as-cheats-ramp-up-warns-it-will-be-difficult-to-eradicate-immediately) |
| 区域网络质量 | 二手来源称中国区 91%、差评常提服务器稳定与连接，上海玩家 300ms ping | [Terabox 视图（二手，仅作线索，不进数值判决）](https://views.terabox.com/hub/why-palworld-suddenly-jumped-to-overwhelmingly-positive-reviews-on-steam) |
| 宣传与交付不符 | No Man's Sky 上线被指缺少预告承诺功能、PC 掉帧与崩溃；ASA 对虚假宣传展开调查 | [GameSpot](https://www.gamespot.com/articles/no-mans-sky-dev-responds-to-pc-issues-steam-review/1100-6442599)、[IBTimes](https://www.ibtimes.co.uk/no-mans-sky-now-one-lowest-rated-games-steam-overwhelmingly-negative-reviews-1585800) |
| 引导玩家删差评 | Outbound 开发者就要求玩家删除负评道歉 | [Dynasage（二手）](https://blog.dynasage.com/2026/05/dev-behind-van-life-cozy-sim-with-15.html) |

### 1.5 首发成败案例（用于 G6/G9/G10 的反例集）

| 案例 | 可核事实 | 对应门 |
|---|---|---|
| No Man's Sky（2016） | 上线“压倒性差评”，玩家要求退款、Steam 同时在线跌破 1,000；8 年后才到“特别好评”，其中“上线→Mixed”用 2 年、“Mixed→多半好评”再用 3 年 | [TechSpot](https://www.techspot.com/news/105754-no-man-sky-hits-positive-steam-rating-eight.html)、[IGN](https://www.ign.com/articles/no-mans-sky-dev-hello-games-hails-very-positive-steam-rating-8-years-after-overwhelmingly-negative-launch) → G9/G10 |
| Cyberpunk 2077（2020） | 旧主机版性能、崩溃、卡顿引发道歉与退款；Sony 下架并提供退款 | [CNBC](https://www.cnbc.com/2020/12/14/cyberpunk-2077-cd-projekt-red-offers-refunds-after-console-game-bugs.html)、[BBC](https://www.bbc.com/news/newsbeat-55364935) → G1/G2/G6 |
| The Day Before（2023） | 服务器过载、完成度不足；上线 3 天开发商停止运营，Steam 破例对超过 2 小时玩家退款 | [TechPowerUp](https://www.techpowerup.com/316634/the-day-before-developer-ceases-operations-3-days-into-game-release-steam-steps-in-with-refunds?cp=2) → G3/G6/G9 |
| Palworld（2024 EA / 2026 1.0） | 高开后先修存档/崩溃/作弊，长期更新后总评维持 95%、近 30 天 99% | [IGN](https://www.ign.com/articles/palworld-dev-apologises-as-cheats-ramp-up-warns-it-will-be-difficult-to-eradicate-immediately)、[Steam app/1623730](https://store.steampowered.com/app/1623730/Palworld/) → G1/G7/G10 |
| Stardew Valley 1.6（2024） | 单次大更新后 Steam 同时在线创 236,614 峰值 | [Steam Charts](https://steamcharts.com/app/413150) → G9 |

---

## 2. 十道质量门

### 2.0 唯一常量表（数值只在此处定义，D26 §5 是内部数值正身，本件不改写）

| 常量 | 值 | 归属 |
|---|---|---|
| 崩溃免会话率 | ≥99.9% | [内部] D26 §5 |
| p95 端到端延迟 | ≤120 ms（区域化口径另定） | [内部] D26 §5 |
| 新手首小时完成率 | ≥70% | [内部] D26 §5 |
| D7 留存 | ≥25% | [内部] D26 §5 |
| 退款率 | <2% | [内部] D26 §5 |
| 严重 bug 遗留 | 0 | [内部] D26 §5 |
| 帧时间 | 60 fps 预算需 Profiler 实测 | [内部] WORLD-CLASS-BARS §5 |
| 评价标签 | ≥95% 且 ≥500 评测 | [公开] 见 §1.1 |
| 其余新增阈值 | 未标定 | [假设]，仅提示项 |

### G1 崩溃

- **目标**：崩溃免会话率 ≥99.9% `[内部 D26]`；S1 起每阶段门必须带分母（会话数）与窗口。
- **标定依据**：`[公开]` 移动游戏类 crash-free 目标 98.5%–99.2%（[BugsPulse](https://bugspulse.com/blog/mobile-app-crash-rate-benchmarks-industry-2026)）；另一来源给 PC 期望 99.7%、移动 99%（[Bugnet](https://bugnet.io/blog/how-to-track-player-session-crashes-across-versions)）；高评分 App 中位 99.95%（[Luciq](https://www.luciq.ai/blog/benchmarking-crash-free-sessions-for-mobile-apps-whats-a-good-crash-free-rate)）。三者平台不同且互相不一致 → D26 的 99.9% 在本作平台上的分位**未标定**。
- **当前状态**：**NOT ASSESSED**。`build/win64/` 不存在；无崩溃上报 SDK、无会话分母。W7 §五记“无 Profiler 采样、无 build、无实机会话”。
- **证据命令/数据渠道**：客户端崩溃上报（会话开始/结束事件 + 未捕获异常/信号）+ Steamworks 每版本稳定性报表；反例构建必须能被同一管道捕获。仓库侧前置：`node tools/judge.mjs --json --level unit`（文档记录 PASS，非崩溃证据）。
- **负控**：注入一个必崩构建，管道必须判 FAIL；当前**无负控记录**。
- **能力边界**：无打包、无上报、无 Steamworks 权限时判不了，不得用单测 PASS 顶替。
- **失效条件**：分母未定义（会话=进程启动还是账号登录）、窗口跨版本混合、崩溃定义不含无响应/存档损坏时，本门不算数。
- **验证记录**：无。文档只有“T 门 BLOCK / 无 build”。

### G2 性能

- **目标**：60 fps 预算有 Profiler 实测，不靠估算 `[内部 WORLD-CLASS-BARS §5]`；外部参照为 Steam Deck Verified 的默认配置 800p 30 fps 底线 `[公开，非本作目标]`（[说明](https://steamgamer.com/articles/deck/steam-deck-fps-charts-explained)）。
- **标定依据**：W7 §五给出捕获方案（预热 60 s、连续 300 s、三次取中位数、16:9、ortho13/55°/25°/PPU96），但**尚无样本与分位** → 阈值/分位未标定；30.2 s/1152² 是生图耗时，不是帧时间，禁止换算。
- **当前状态**：**NOT ASSESSED**。W7 §五原文结论“NOT ASSESSED”；缺 `subsidiaries/cph4/docs/engine-reference/unity/VERSION.md`、缺采样、缺构建；STATUS.md 亦记“性能 NOT ASSESSED”。
- **证据命令或数据渠道**：按 W7 §五导出的 `.data` + 截图 + 构建 SHA + 采样时间窗；记录平均/P95/P99 帧时间、GPU 时间、draw calls、GC 峰值；两侧场景（32 块全载 / 12 m 块卸载重载）分开陈列。
- **负控**：已知超预算场景（32 块全载）必须在同一采集脚本下判 FAIL；当前无。
- **能力边界**：判不了未编译工程的帧时间；不判美术审美（归 W4）。
- **失效条件**：换机位（应重算 `cameraDigest`）、换分辨率、用测试运行耗时代替帧时间时失效。
- **验证记录**：无实测数字。仅有仓库文件存在性检查（§5.2）。

### G3 延迟

- **目标**：p95 端到端延迟 ≤120 ms，区域化口径另定 `[内部 D26 §5]`。
- **标定依据**：D26 S2 要求“跨片事件延迟有 p95 数据”，但 p95 数字的标定样本/分位**未给**。公开线索只有 Palworld 区域 ping 300 ms 与差评相关的二手报道（§1.4），不足以标定。
- **当前状态**：**NOT ASSESSED**。D26 记无 netcode/后端/分片/运维；S1–S5 均未启动。
- **证据命令或数据渠道**：命令路由到所属分片的打点日志 → p50/p95/p99 按时延桶导出；断线重连与命令幂等测试（D26 S1）；快照签名校验。数据渠道为自研分片网关 + 压测报告。
- **负控**：注入 ≥300 ms 的区域链路，p95 门必须红；当前无。
- **能力边界**：无 netcode 时无法测端到端；本地进程内 RTT 不等于玩家端到端。
- **失效条件**：把客户端渲染帧时间混进 E2E；跨区未分桶就合并 p95；快照未签名仍计入“互见成功”。
- **验证记录**：无。

### G4 教程 / 首小时

- **目标**：新手首小时完成率 ≥70% `[内部 D26 §5]`；完成的定义需在埋点方案里固定（建议：首个“三处留痕 + 一次离线后果 + 一件作品采用”闭环，属 `[假设]`）。
- **标定依据**：`[公开]` 差评主题“缺乏清晰引导”在 Terraria 被抽取（§1.4）；但**没有公开的首小时完成率分位基准**，70% 未标定。
- **当前状态**：**NOT ASSESSED**。A1–A10 无正式回执；STATUS.md 记 A1–A10 仍 7 MISSING / 3 NOT_ASSESSED（W7 §四）。无真人试玩埋点。
- **证据命令或数据渠道**：新建会话漏斗埋点（启动→首个动作→三处留痕→离线回访→采用）+ 首次会话时长分桶；配合 `node tools/session.mjs --script scripts/three-visits.json` 的回执（文件存在，见 §5.2；本轮未复跑）。
- **负控**：强制跳过引导的队列必须显示可测的完成率差异；当前无。
- **能力边界**：数据层 PASS 不等于玩家看得懂；本门判不了审美与叙事（W4/Director 席另判）。
- **失效条件**：把“打开游戏 1 小时”当完成；把内部脚本回放当真人首小时；埋点缺会话 id。
- **验证记录**：无真人数据。

### G5 留存

- **目标**：D7 ≥25% `[内部 D26 §5]`。
- **标定依据**：`[公开]` GameAnalytics 2025 基准（2024 数据，11,600 款）移动游戏中位 D7 约 3.4%–3.9%，前 25% 约 6%–7%，前 10% 约 11%–12%（[Interactive Catalyst](https://interactive-catalyst.com/blog/mobile-game-retention-benchmarks)、[GGA](https://gamegrowthadvisor.com/blog/2026-03-17-mobile-game-retention-strategies-2026)）；头部休闲 D7 15.2%（Sensor Tower 汇总，[Innovecs](https://www.innovecsgames.com/blog/mobile-game-retention-benchmarks)）。D26 的 25% 约为中位 3.9% 的 6.4 倍，且买断制“购买者 D7”与免费游戏“安装者 D7”分母不同 → **标定冲突，未解决前只作提示项**。
- **当前状态**：**NOT ASSESSED**。无上线、无玩家、无 D7 观测窗口。
- **证据命令或数据渠道**：自有埋点 cohort（按首次会话日分桶，D7 = 第 7 自然日回访购买者占比）+ Steamworks 活跃数据交叉；渠道需能导出 cohort 表与原始事件。
- **负控**：已知低质 cohort（例如仅领取奖励未进入世界）必须在该口径下显著低于目标；当前无。
- **能力边界**：无上线无 D7；30 天内数据不可称 D7。
- **失效条件**：分母改为安装/愿望单/评测数；把 CCU 当留存；跨版本混合 cohort。
- **验证记录**：无。

### G6 退款

- **目标**：退款率 <2% `[内部 D26 §5]`；窗口与 Steam 官方一致（14 天 / <2 小时）`[公开]`（[Steam Refunds](https://store.steampowered.com/steam_refunds)）。
- **标定依据**：`[公开]` GameDiscoverCo 对近 150 名开发者的调研：单位退款中位 **9.5%**、平均 **10.8%**（[Simon Carless 原帖](https://www.linkedin.com/posts/simoncarless_what-refund-percentage-should-you-expect-activity-7292618901681491968-6mI3)）；另有从业者称 Steam 平均约 10%、EA 约 12%（[Indie Game Joe](https://x.com/IndieGameJoe/article/2074608931486519430)）。D26 的 2% 是中位的约 1/4.75 → **必须澄清分母**（全部退款 vs 缺陷导致的退款）；未澄清前不进判决。
- **当前状态**：**NOT ASSESSED**。无 Steamworks 权限、无销售、无退款报表。
- **证据命令或数据渠道**：Steamworks 财务/退款报表按月导出 + 退款原因编码（技术缺陷 / 预期不符 / 误购）；与差评主题表（G7）交叉。
- **负控**：已知缺陷版本（如存档损坏）必须在退款口径上显著变差；当前无。
- **能力边界**：判不了尚未发售的产品；无法从商店页评测数反推退款率。
- **失效条件**：只统计“技术原因”退款却标成“总退款率”；跨币种/跨地区未归一化；EA 与 1.0 混算（官方退款窗口口径不同，见 §1.1）。
- **验证记录**：无。

### G7 差评主题

- **目标**：结果指标“好评率 ≥95% 且评测数 ≥500”`[公开口径]`；过程指标建议为“负评主题分布中任一技术类主题占比不高于预设上限”——**上限值未标定，标 `[假设]`，只作提示**。
- **标定依据**：`[公开]` §1.4 的主题清单可作分类法种子；VaporLens 与 Steam 的同作好评率不一致（91% vs 97%），证明**主题抽取不能代替官方评测计数**。
- **当前状态**：**NOT ASSESSED**。无 appid、无评测样本、无人工编码记录。
- **证据命令或数据渠道**：Steamworks 评测 API（文档说明可按日期/条件程序化取评测，[Steamworks](https://partner.steamgames.com/doc/store/reviews)）；按固定 taxonomy 编码 ≥100 条负评，给出主题占比与 Wilson 95% 区间；与 G1/G2/G3/G4/G6 的实测时间对齐。
- **负控**：用 §1.4 的已知差评样本跑一遍编码，必须被归入对应主题；当前**无标注集**。
- **能力边界**：判不了“为什么喜欢”；主题编码含人工判断，弱化证据只提示不进判决（承 gate-rigor 强弱证据分离）。
- **失效条件**：样本只取英文/只取 helpful；把评测轰炸当常态分布；由开发者在应用内索评（Steamworks 禁止，见 §1.1）。
- **验证记录**：无。

### G8 付费公平

- **目标**：付费不卖权力（D26 §5，承 BigDomain 红线）`[内部]`；不索评、不在应用内索评、不提供评测奖励 `[公开 Steamworks]`。
- **标定依据**：D26 为方向裁决，未给可机检的 SKU 清单或判定样例；**未标定**。
- **当前状态**：**NOT ASSESSED**。仓库无商店页 SKU 表、无货币化规格；本轮未找到可判定的定价/权益清单。
- **证据命令或数据渠道**：SKU 清单逐项标注“是否影响世界结算/采用权/记忆可见性”；商店页文案与 changelog diff；评测索评文案扫描；Steamworks 违规事件日志。
- **负控**：构造一个“付费获得世界裁决权”的样例 SKU，检查表必须判 FAIL；当前无。
- **能力边界**：判不了尚未实现的经济系统；判不了玩家主观“值不值”。
- **失效条件**：把装饰性付费与结算性付费合并统计；只审文案不审实际效果字段。
- **验证记录**：无。

### G9 内容节奏

- **目标**：公开承诺与已发布内容一一对应，未兑现承诺数 = 0；每次更新有 changelog 与回滚方案（本件定义，`[假设]`）。更新频率的具体天数**未标定**，不设数。
- **标定依据**：`[公开]` No Man's Sky 从“压倒性差评”到“特别好评”用 8 年，其中前 2 年才到 Mixed（`[TechSpot](https://www.techspot.com/news/105754-no-man-sky-hits-positive-steam-rating-eight.html)`）；Stardew 1.6 更新对应 236,614 CCU 峰值（Steam Charts）；The Day Before 上线 3 天停运（TechPowerUp）。这些是结果案例，不是频率分位。
- **当前状态**：**NOT ASSESSED**。ROADMAP-7X24 §4 已把多人共管、云端工坊、跨区等延后；M1 只到 P0–P5 + A1–A10；无公开承诺台账。
- **证据命令或数据渠道**：承诺台账（来源 URL/日期/原话）↔ 已发布 changelog（版本/日期/构建 SHA）逐条 join，输出未兑现清单；节奏数字从 join 结果计算，不预设。
- **负控**：放入一条已知未兑现的公开承诺（如 No Man's Sky 上线预告功能），台账必须列出；当前无标注集。
- **能力边界**：判不了“更新是否好玩”；不审美术风格（W4）。
- **失效条件**：把内部计划当公开承诺；用功能数量代替承诺兑现数；changelog 无构建 SHA 不可复算。
- **验证记录**：无。

### G10 社区响应

- **目标**：`[假设]` 高影响负评/工单在 24 h 内有官方状态回复并带下一步；官方回复只走 Steamworks 官方回复口，不争辩、不索评、不要求删评。具体时长未标定。
- **标定依据**：`[公开]` Steamworks 提供官方回复功能并明确“回复会被标记、可见于所有能看到该评测的人”“不要回复每一条”“不要与评测者争辩”（[Steamworks](https://partner.steamgames.com/doc/store/reviews)）；Valve 支持页显示退款请求 24 h 提交 257,233、典型响应 50 分钟–1 小时 34.7 分钟（[Steam Support Stats](https://store.steampowered.com/charts/support)）——这是 Valve 的支持能力，**不是对本作的目标标定**。Outbound 要求删评事件为反例（§1.4）。
- **当前状态**：**NOT ASSESSED**。无 Steamworks 权限、无社区渠道、无响应日志。
- **证据命令或数据渠道**：Steamworks 官方回复记录（评测 id、时间、正文、关联修复 commit）+ 工单系统时间戳；输出首响时长 p50/p95 与未回复清单。
- **负控**：构造一条已超时的高影响工单，看板必须显示未回复；当前无。
- **能力边界**：判不了社区情绪好坏；本门只判“是否回应且有可追踪下一步”。
- **失效条件**：用普通评论冒充官方回复；回复无 commit/版本关联；把删评当作已解决。
- **验证记录**：无。

### 2.1 总判定

**95% 可验证状态：NOT ASSESSED。** 十门中没有任何一门有本作实测数据；D26 §5 给出的六个数字均为内部目标，不是实测；其余阈值多为 `[假设]`。按 gate-rigor 规则，未标定且无负控的阈值只能作提示项，不能进 GO/NO-GO 判决。

---

## 3. 造闸六问逐门审计

| 门 | ①标定依据 | ②负控 | ③能力边界 | ④唯一判据 | ⑤失效条件 | ⑥验证记录 |
|---|---|---|---|---|---|---|
| G1 崩溃 | GAP：平台口径冲突 | GAP：无注入实验 | 已写 | PASS：仅 D26 一处 | 已写 | GAP：无数字 |
| G2 性能 | GAP：无样本/分位 | GAP：无超预算样例 | 已写 | PASS：WORLD-CLASS-BARS §5 | 已写 | GAP：无 `.data` |
| G3 延迟 | GAP：无标定样本 | GAP：无 300 ms 注入 | 已写 | PASS：D26 §5 一处 | 已写 | GAP：无 p95 |
| G4 教程 | GAP：无公开分位 | GAP：无跳过队列 | 已写 | GAP：“完成”定义未锁 | 已写 | GAP：无真人数据 |
| G5 留存 | GAP：分母与公开基准冲突 | GAP | 已写 | PASS：D26 §5 | 已写 | GAP |
| G6 退款 | GAP：与中位 9.5% 差 4.75× | GAP | 已写 | GAP：分母未定义 | 已写 | GAP |
| G7 差评主题 | GAP：上限未标定 | GAP：无标注集 | 已写 | GAP：taxonomy 未锁 | 已写 | GAP |
| G8 付费公平 | GAP：无 SKU 清单 | GAP | 已写 | PASS：D26 红线 | 已写 | GAP |
| G9 内容节奏 | GAP：频率未标定 | GAP | 已写 | GAP：承诺台账未建 | 已写 | GAP |
| G10 社区响应 | GAP：24 h 为假设 | GAP | 已写 | GAP：回复口径未锁 | 已写 | GAP |

**结论**：十门均未完成“标定 + 负控 + 验证记录”三问，因此本件交付的是**门的定义与证据渠道**，不是已生效的判决闸。按 `gate-rigor` 的纪律，本轮不把任何内部 PASS 换算成 95% 的达成度。

---

## 4. 停线条件与需 CEO 裁决项

### 4.1 触发即停（承 ROADMAP-7X24 §5.3 与 D26 §6）

- 任一门连续两轮不过；或 G1/G2/G3 无实测却宣称达标 → 停。
- 判据被改绿（`judge pinOk=false` 或变异判据仍 PASS）→ 全线停，先修 G0（ROADMAP S1）。
- 无命令/无输出/无 digest/无 commit 的产物计入完成 → 该车道停（ROADMAP S6）。
- 用功能数量或单测 PASS 汇报“95% 进度” → 看板作废（ROADMAP S9）。
- 在应用内索评、以奖励换评测、要求删差评 → G8/G10 停（Steamworks 规则，§1.1）。

### 4.2 需 CEO 一句话（本席不代决）

1. **G6 退款 <2% 的分母**：是全部退款，还是缺陷导致的退款？若为全部退款，需确认它比公开中位 9.5% 严格 4.75 倍，并给出预算/定价依据。
2. **G5 D7 ≥25% 的分母**：购买者 cohort 还是活跃玩家？与移动基准不可直接比，需重标定或降为 stretch。
3. **G1 ≥99.9% 的平台口径**：PC 与移动基准冲突，需选定 crash-free 定义（会话 vs 用户）。
4. 在 G1–G10 任一门有实测前，是否允许对外使用“95% 好评”表述？本席建议：**不允许**，因结果指标未测。

---

## 5. 证据索引

### 5.1 本仓输入（均已读；未改）

- `silicon-earth/docs/DECISIONS.md` §D13（L112–）、§D26（L289–）
- `silicon-earth/docs/DECISION-LOG.md`（D13/D22/D23/D24/D25 指针；W4=job16）
- `silicon-earth/docs/WORLD-CLASS-BARS-v1.md`（§0 总门槛、§5 性能、§8 QA）
- `silicon-earth/world/ugc/REVISION-20261205/ROADMAP-7X24.md`（§三证据链、§5.3 停线 S1–S10、§六边界）
- `silicon-earth/world/ugc/REVISION-20261205/WORLD-CLASS-STYLE-BENCH.md`（W4；A0–A9，50% 缩略 NOT ASSESSED）
- `silicon-earth/world/ugc/REVISION-20261205/W7-QA-PERF.md`（§五性能 NOT ASSESSED；§四 A1–A10 全缺）
- `silicon-earth/docs/STATUS.md`（门禁快照：judge PASS / 63 组；integration 30 PASS / 0 FAIL / 12 NOT ASSESSED / 8 MISSING；性能 NOT ASSESSED）

### 5.2 本轮只读文件存在性检查（PowerShell `Test-Path`，未复跑命令）

| 路径 | 结果 |
|---|---|
| `silicon-earth/world/ugc/tools/{verify-pin,judge,checkpoint,pkg-check,asset-check,session}.mjs` | EXISTS |
| `silicon-earth/world/ugc/test/integration/` | EXISTS |
| `silicon-earth/world/ugc/build/win64/` | MISSING |
| `silicon-earth/tools/art_world_check.py` | EXISTS |
| `silicon-earth/Tools/gate_rigor_check.py` | MISSING（故本轮未跑 `--all` 六问机检，改用本件 §3 人工审计） |

> `tools/session.mjs` 存在性与 ROADMAP-7X24 §三“缺 session.mjs”的旧记录不一致；以 STATUS.md 的较新快照为准，但 A1–A10 仍无正式回执，本件维持 NOT ASSESSED。

### 5.3 公开来源清单

见 §1.1–§1.5 各行内链；均为 2026-12-06 抓取/检索结果。SteamDB 页面（`https://steamdb.info/stats/best_reviews/`）本轮直连返回 403，故未把 SteamDB 排名数字写入本件；涉及 SteamDB 的玩家峰值均通过带明确引述的第三方报道给出，并标注引述方。

---

## 6. 边界声明

- 本件**只研究与写报告**，未改任何代码、工具、契约、裁决、`STATUS.md` 或其他文件；唯一写入文件为本件。
- 本件**未复跑**门禁命令，未取得崩溃/帧时间/延迟/留存/退款/评测主题的任何本作实测值；所有对应门为 NOT ASSESSED。
- 公开数字只代表来源页面在 2026-12-06 的快照；Steam 商店页显示英文评测子集，第三方站点口径不同，已逐项标注，未混算。
- `[假设]` 阈值不得被下游当作 CEO 承诺；D26 §5 的数值是内部目标而非实测。
- 未测写 NOT ASSESSED 是纪律，不是拖延：按 ROADMAP-7X24 §六与 D26 §6，缺证据时推进等于跳门。

生成：2026-12-06 · S2 产品质量席（只调研与写报告）
