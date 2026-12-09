<!-- 归档：仓库根 CODELY.md 2026-12-09 快照；原文件 CODELY.md；仅作历史检索，不作为现行规则 -->

## Codely Structured Memories

# CODELY 全局结构记忆 — 分层制 v3（2026-10-15 立·2026-10-18 记忆治理席 memory-curator 接管）
> 机制：注入面预算（预警 35KB/80 条·执法 50KB/120 条）·Tools/memory-budget-gate.py v2 每 4h 静默闸（S4U·快照零删除·法条自动保留+同题去重）；长文/状态/领域细节=memory/topics/（按需读·索引见 ### Reference）；>300 字新条目=先落主题文件再回写指针；跨机价值一律走 git 正典+L1（memory.md §8/§10·联合回灌已退役）；写入纪律正身=skill memory-curator（cph4/skills/）。

> **2026-12-03 CEO 令：总控=CEO 本人，没有总控电脑；本文件里所有「主控/总控」一律读作职责（当班机器/会话），不是某台机器。正身 `cph4/fleet/RULES.md` §〇。同日按「作废的，老旧的，错误的都干掉」删除 8 条错误/过期条目并重生成下方索引。**

### User
- [2026-11-20] **视觉参照要留，剪辑类不用**（原话「不行，我还是需要苹果系统的设计效果 我是美工」＋「剪辑 音色库等 不用了，壁纸用苹果系统自带的航拍景色什么的可以」）：①他本人是美工，macOS 原生观感是工作参照物——**禁关窗口动画、禁开降低透明度、禁关动态效果**，性能调优只准动电源/IO/调度（pmset、App Nap、I/O 节流）；②**壁纸保留苹果航拍**（`~/Library/Application Support/com.apple.wallpaper/aerials` 约 10G，删了会让观感缺失；已实测删后会按需自动重下）；③**剪辑类与音色库他不用**（iMovie / GarageBand / Logic 音色库 / Apple Loops）——2026-11-20 已删，别再装回，也不要把它们列入"要恢复的创意资产"；④其它设计工具（Canva/剪映/Obsidian/Keynote 等）删前必须问。
- [2026-09-23 14:49:30] Jason 的 CEO 运转模式（2026-09-23 宣言并已立法）：AI 赋能自治——他只做决策、发号施令、定方向，不碰执行细节；子公司由 OS 循环无人值守运作/运转/迭代。CEO 输入面=方向变更、P1 新方向署名、红线裁决、资源调配。向他的汇报应聚焦：待决策项+实况证据+一句话可选方案，不汇报过程细节。
- [2026-09-23 16:26:48] CEO 非常喜欢电影《超体》(Lucy, 2014·吕克·贝松)——2026-09-23 元宙讨论原话「好好理解一下超体这个电影，我非常喜欢」；FluxVerse「城即超体」概念本源，CPH4 Labs 命名即来自片中催化剂物质。未来 FluxVerse 美学/叙事与 BigStream 内容决策可向《超体》意象倾斜（蓝色蜕变光、细胞分裂、时空回溯、I AM EVERYWHERE、Pass it on）。
- [2026-11-11 11:34:50] CEO 明确要求：**不许用 bm-a/bm-b/bm-c/bm-d/bm-m 这类机位代号汇报**（原话「不要用abcd机位代号我看不懂」，已强调多次）。一律用机器名：公司生产力机（DASHENG，CEO 工作台式机）、小钢炮（BIGMONEY，8G 显卡）、传家宝（FLUXGROUP，16G 显卡）、算力大脑（3×V100，未入网）、MacBook（主控）。代码/配置/提交里可保留代号，但面向他的话必须换名字。

### Feedback
- [2026-09-23 15:26:40] CEO 批评「考虑的很不全面」（2026-09-23 元宙讨论）：单点线性推进不够，重大立项须先全盘系统思考再谈局部——全盘应含：操作闭环（元宙不止「看」，须「看→查→令」三态+CEO 四输入面[governance §4]的游戏化操作映射：方向变更=指挥核心改航道/P1署名=奇点签名/红线裁决=晶片层裁决/资源调配=拖拽无人机）、空间分层钻取（L0 集团宇宙→L1 分区内景→L2 实体事件流）、时间双模（直播+git 历史编年史回放）、行为可见性分级（L1 被动零改造 vs L2 行为总线需立法）、技术选型自洽（承建方技术栈/发布端/自己工作流三方一致——他贴 Tuanjie 场景 5000x5000 Ground 示意引擎内真 3D 大世界）。教训：先出全盘架构，再谈局部决策；「说满」的承诺（如零改造全可见）要诚实分级。
- [2026-09-23/24] CEO 常设令指针三则（全文=项目 .codely-cli\memory\，已随 git 分发）：直言谏议权（原话「我对你的要求有疑问或有错误直接提出来」）=mem-20260930-o-001.md；静默律（原话「ceo 命令，所有都是静默，不要弹窗到电脑上骚扰我！」）=mem-20260930-o-003.md；界面敏感面律（原话「K线图不要存在，我在公司不方便，替换一下」）=mem-20260930-o-006.md。
- [2026-10-23 11:57:20] CEO 方法论校正（原话「破解反编译是手段不是目的…快速复制方法论，快速产出」）：竞品拆解/逆向只是手段，考核只看**产物**——拆完 48h 内必须出可玩原型或可看样片；补文档、写规则、反复重做脚本一律不算交付。新任务先问「今天能出什么能玩/能看的」，工具够用即止，优先复用 GitHub 成熟项目，用原型验循环再一次性移植引擎。
- [2026-10-23 12:40:56] CEO 交付纪律（原话「以后没改好别给我看，哪怕我催」＋「一个个镜头过，写好计划修复」）：①中间版本一律不外发——即使 CEO 催促也只报"在做/卡在哪"，不交半成品，不出链接不自动打开播放器；②修任何问题前必须先出「逐镜体检+修复计划（问题→修法→验收判据）」，再动手；③感知问题要先归因再动手——「后段女主一致性崩了」实测是背身极暗不可辨，属"看不清"非"换人"，正法是提亮而非重拍（误判=白烧 18 分钟一条 take）；④转场禁用短视频语法（白闪/抖动故障/放大缩小/贴纸花字），只用 MV/电影语法（动作/视线/图形匹配、物质过场），且转场必须由画面内元素接得上。
- [2026-10-24 00:33:06] 玩法方向（CEO 原话「前面特别单调没有意思…前三个关卡一定要有付费下载的欲望，把最好最强的都放在前面…爽点放前面，后面越往后越无所谓」）：前 3 关必须三种不同强情绪且零门槛，禁止三关同一个「打扫」动词；允许用当下梗（班味/情绪价值/断舍离/垃圾分类）做情感钩子；付费点=第 3 关的情绪爆点，不是数值墙。以后设计关卡先回答「这一关让人产生哪种情绪」，三关内情绪不许重复；爽感判定看「半径大了拉力有没有同步变大」「吐偏了会不会白玩」这两类假爽。
- [2026-10-24 10:57:25] CEO 修片红线补记（原话「转场不要用抖音那些手法，好好研究mv如何转场」「有的加速镜头调整的不好看，很多镜头运镜有问题」）：①**禁 1.34x 推近取景冒充修复**——为让重复镜「不一样」做的裁切放大，被认定为抖音式放大，已全部撤回；重复镜只能用重烧或换素材解决。②转场只准 MV/电影语法，禁白闪/放大缩小/抖动故障/贴纸花字。③全片 34 镜带 0.85–0.90 减速，未做 minterpolate 的减速会顿——变速必须逐镜设计并插值。④「女主一致性崩了」多次实锚都是**看不清**（暗/头发挡脸）而非换人：正法是提亮+局部光，不是重拍。
- [2026-10-24 11:26:11] CEO 划定车机游戏条线职责边界（原话「你只管市场调研立项和研发，其他放那里我会做」）：BU 只负责市场调研、立项、研发、以及对内备好的对外材料；**样机采购、版号主体/ICP/软著/出版单位、账号开通、OEM 商务对接与合同谈判、差旅采购全部归 CEO**。执行纪律=不自行下单、不自行注册对外账号、不自行对外承诺商务条件、材料备好即交不催办。
- [2026-10-24 23:06:19] 吸嘟嘟商业模式判断（CEO 问「如何差异化、前面爽玩然后引导付费」后结论）：**锁关系不锁关卡**——付费点从"解锁下一关"改为"解锁本局生成的家庭明信片"（含操作数据/日期/贴纸，可存/可打印/可投中控）。家长对回忆的付费意愿高于对关卡内容；商品结构=买断 ¥28（首发）/家庭包 ¥58/皮肤 ¥6-18，绝不卖关卡钥匙、体力、抽卡、广告。三条设计铁律=不做失败（孩子在车里哭=产品死）、不做长局（60-90 秒）、不做数值成长（做收藏）。To verify：付费墙 A/B、协作键使用率 ≥2 次/局、首个"哇"点 ≤5 秒到达率 ≥8/10。
- [2026-10-25 11:31:16] CEO 分工令（原话「你不用管，把内容做好做合规 回到研发条线来」）：引擎授权/商业化谈判不进研发会话——研发只负责内容质量与合规，商务归 CEO。内容侧=明信片册（每局结算生成一张卡、localStorage 留存、菜单可翻册）；合规侧=`Tools/family_compliance_check.py` 为产线第 9 段+docs/family/CONTENT-COMPLIANCE.md（AIGC 标识+零真人脸+品牌规避+儿童场景四条）。被问引擎/商务，答一句边界就回到内容与合规。
- [2026-10-25/10-27] 闸工程铁律合订（原文=home .codely-cli\memory\topics\mem-20261102-l1-slim-sink.md）：扫描类闸必须打印扫描对象数量与解析后的真实路径（数量异常先查路径，不要先怀疑内容）；违禁词命中须否定语境识别（前 6 字含 无/不/禁/零/避免/杜绝/没有 即跳过）+负向注入测试；OPPOSE 必须用整幅位移（相位相关）不能用主体光流方向；冻结阈值取 0.02；重复镜判定先排除 <1s 闪切碎片再用镜号白名单；新增任何视觉闸先用「应通过/应拒绝」两组样例反向验证再上生产。
- [2026-10-31 16:58:16] 【复记·曾被外部改写删除】CEO 硬边界（原话「这个机器不要干重度生产的活，他主要是调度，监督和运行常驻轻量模型，agent之类的，他主控是第一任务」「主控不止调度，也是监督，也是协调，也是解决问题」）：①bm-m 只做调度/监督/协调/解题+常驻轻量模型（4B，≤8GB，5m 短租），禁 i2v/KF/渲染/批量转码/回测与 deep 档业务件（一律 ROUTED 给 bm-a 夜窗或 bm-d）；②对外的活只出草稿不代发（平台账号与发言权在 CEO）；被问「是不是 AI 制作」「创作者身份经历」、引战/广告一律不代答（实锚：4B 曾编「不是AI做的」=对自己作品的假话，已加确定性否决闸）。Why=32GB 统一内存是模型与 CEO 办公应用共用的同一池子。
- [2026-11-01 22:40:24] CEO「榨干算力但不许造假活、不许硬扛 swap」（原话）：主控与机队产出必须落在磁盘事实（交付物文件+最新 mtime），不得用回执/心跳/自述冒充产出；内存不足时宁可让活排队或 ROUTED，也不许把 22GB 模型塞进 32GB 统一内存换 swap 假装在跑（实锚=35B-A3B 驻留即 swap+2GB，mem_gate 判 DOWNGRADE）。CEO 的考核面只有可看/可玩的产物，假绿比空转更糟。
- [2026-11-01 22:40:31] CEO 最高规则（原话「所有的你们都可以按以前制定的规则和方案自我决策和推进，不要等我…不能因为等我而不去推进，这是最高的规则，所有的流程都要按这个打造」＋「你做的门槛太多了，经常出现闲置等的情况」）：①任何环节禁以「等 CEO/等授权/等签核/等确认」为由停工——按既有规则自行决策推进，CEO 只在偶尔巡视时提返工/优化；②流程设计反门槛：默认自动放行，闸只保留「不可逆/对外发布/花钱超限」三类；③凡机器/agent/条线闲置而队列有活，即判流程缺陷并当场改流程，不得解释为「在等」。How=新写或改任何环节，先问「这一步会不会让人停下来等」，会就改成默认继续+事后复核。
- [2026-11-01 23:09:36] CEO 对大脑的四条标准（原话「你做为大脑要及时，准确，创新，严格等，毕竟你有32g」）：①**及时**——事实一变就动，不许等下一轮巡视；②**准确**——每个结论要有证据指针（文件/回执/命令输出），不靠印象；③**创新**——不只修流程与补文档，要给新东西（新产物/新做法）；④**严格**——对自己和对机队同一把尺，宣称必须可核验，绿必须带产物。汇报先给结论再给证据指针；每轮把「当前最重要的一个决策」写在最前面；不拿过程当产出。
- [2026-11-02 14:37:13] CEO 换挡令（2026-11-02 原话「彻底的且全面的换挡，把以前不科学的全部改掉…真正的机队正常自动化运转，具备自我革新等能力，本地和云端大模型合理应用，各司其职…未来业务拓展的时候也非常有序」）：五个验收面=①自动化真转（不是进程活着）②自革新闭环（规则只许变瘦）③本地/云端分工固定（先本地后云端、全走网关、日成本上限）④模块各司其职（契约而非 import）⑤扩张有序（recipe+准入五关+kill_criteria）。Why：此前系统控制面极发达而生产面几乎为空；How：改结构优先于补规则，每半天必须有可验收产物。
- [2026-11-02 14:55:53] CEO 要的汇报形式（2026-11-02 原话「我说了列表简单清晰让我看到，我看到不对的会指出」）：一律用编号列表、短句、大白话，能扫读；不要长段落和表格堆叠；他会直接报"序号不对"，改正即可，不要辩解也不要重复解释。Why：他要的是快速核对，不是阅读理解。
- [2026-11-03 11:36:22] CEO 两次纠正「漫剧到底怎么做」（2026-11-03，原话「屁啊 就和mv一样走图生视频，剪辑 配音等，怎么还不理解」）：**漫剧=关键帧→图生视频(i2v)→剪辑→配音配乐→字幕，就是 MV 那条链**。我先把它理解成"静图推拉/Ken Burns"（被判"什么年代了"），又自作聪明改判成"走 3D 漫剧用团结引擎实时渲染"（同被否）。两条都是错的，不要再犯：①禁把漫剧做成会动的 PPT（推拉/缩放/纯位移），②禁把漫剧改道去引擎渲染或建模，③正确做法=复用 MV 现有产线（ComfyUI krea2 出 KF、h3/seedance 级 i2v 出动态、ffmpeg 剪辑、TTS 配音、ASS 烧字幕、四闸验收）。Why：漫剧的成本与速度优势全在"图生视频"，改道引擎就丢掉这个优势；CEO 判断的是品类基准，不是工具偏好。How：任何"这条线怎么做"的问题，先对照 MV 产线的现成工序，不要另发明一条。
- [2026-11-03 14:36:54] [2026-11-03] CEO 长期要求（原话「以后都是 你要考虑的比我全面和科学 不是我说哪里弄哪里」）：任何一次「这里弄一下」都不许只修被点名的那一处——先把这个请求所在的**领域整面**列全（已知项/已测/未测/失效条件），再决定改哪些，改完把新发现的项入册。Why：他连问三次（本地算力→MLX→不同系统）我三次只做被点的一项，说明这不是理解问题而是工作方式问题；他真正要的是「我提一个点，你交回一整个面」。How：①每次接到点状指令，5 分钟内先产出该领域的「面清单」（≥8 项，含状态与触发条件），再动手；②面清单落盘成机读件（不只写在回复里），下一轮由工具报告未决项；③汇报先给"这个面我扫了 N 项、改了 Tools/asset_index.py 项、N-M 项带触发条件"，再给被点的那一项的结果。
- [2026-11-04 14:32:19] CEO 重申主控职责边界（2026-11-04 原话「你主要的职责还是调度和监控，主控 懂吗？」）：①主控产出只能是**卡、裁决、告警、一屏**，生产产物必须落在执行机的交付物路径上；②禁主控自己写生产链/出图/渲染/装配/回测，也禁长时间亲自做 git 收口占用主控节拍——事故走「报警→派修复卡→监督回执」，只在无人可派时亲自动手；③允许的"自己参与"只有轻量任务（本地模型分类/摘要/打分、一屏摘要、账目核对），且结论一律规则复核。Why：这几轮我把大量回合花在自写工具与 git 手术上，越界成了生产者。

- [2026-11-03 14:36:54] [2026-11-03] CEO 长期要求（原话「以后都是 你要考虑的比我全面和科学 不是我说哪里弄哪里」）：任何一次「这里弄一下」都不许只修被点名的那一处——先把这个请求所在的**领域整面**列全（已知项/已测/未测/失效条件），再决定改哪些，改完把新发现的项入册。Why：他连问三次（本地算力→MLX→不同系统）我三次只做被点的一项，说明这不是理解问题而是工作方式问题；他真正要的是「我提一个点，你交回一整个面」。How：①每次接到点状指令，5 分钟内先产出该领域的「面清单」（≥8 项，含状态与触发条件），再动手；②面清单落盘成机读件（不只写在回复里），下一轮由工具报告未决项；③汇报先给"这个面我扫了 N 项、改了 M 项、N-M 项带触发条件"，再给被点的那一项的结果。
- [2026-11-07 00:02:03] [2026-11-07 00:02] 排查机队故障前先读机器自己写的 CEO 令台账（docs/orders.md 当一个执行面，不只是一份文档）：bm-a 全任务 Disabled 被我判成"静默脚本乱禁用"，实际是 CEO 2026-11-06 11:46 让路令（原话「我在工作」）——按令暂停是合规状态，把它"修好"等于拿 CEO 桌面跑生产。Why：一次误判会让我在 CEO 正在用的机器上重新拉起 17 个任务。How：任何"机器停了/任务被禁"的结论，先在各机自己的 pending 分支与 docs/orders.md 里找当天的 CEO 令，再谈根因；并在配置里落 paused_by_ceo + 派单硬过滤，别只写在回复里。
- [2026-11-11 13:31:06] 4B 写中文"语感糟糕"的根因与修法（2026-11-11 实测，可复用到任何本地小模型文案）：**不是模型不会写字，是提示词把它逼成客服**——旧提示词写"不能答就说明会确认"这类约束，4B 直接翻译成官话：编造"已整理在置顶笔记中"、公文腔"需进一步确认后提供准确信息"、病句"是否真人为后续确认中"、反问用户"具体哪一集？"。正法三件=①好样本 few-shot 直接进 prompt（语感靠样本不靠形容词）②硬判据闸拦句式（客服腔/公文腔/AI腔/编造指向/空承诺/反问/事实类下结论）③不过则带命中项重写一次、仍不过留空交人。四个当场踩到的坑：a) `complaint` 不能并进 ESCALATE——挑刺是关系机会，给一句承认的草稿+人工确认即可；b) 「真人/本人/是不是真的」必须进 AI 红线词表，否则"女主是真人吗"会被当普通夸奖作答；c) 事实类问句要用正则（"叫什么名字"里没有"歌名"三个字，词表必漏）；d) 同批草稿共用 6 字以上同一句尾＝模板，要用最长公共子串检测，否则违反"每条独写无模板"的验收。
- [2026-11-11 17:20:11] 工具体系必须防"互相调用递归"：2026-11-11 实测事故——fleet_doc 渲染文档时调 quality_score.compute()，而 quality_score 的验证维又会跑 `fleet_doc.py --self-test`，形成无限递归，瞬间堆出一串进程（靠 pkill 清掉）。两条硬规则：①渲染/展示类工具只**读**上一轮结果文件（如 state/quality-score.json），绝不反过来触发评测；②任何会被别处调用的评测器，在 _run 子进程里注入 QC_CHILD=1，并在 compute() 入口检测到该变量就短路返回（本次已加，验证 QC_CHILD=1 时输出 0.0 而非递归）。Why：这类递归不是报错而是"越跑越慢+进程堆积"，症状像机器卡，排查成本极高。
- [2026-11-23 r2010 bm-c] 「买不到」不是一件事，是两件：**墙**（钱没了）和**慢**（钱晚到）——任何把「没成交」记成零仓的归因面，都在免费领走一笔它没付的价格。正法=给每个不可成交的名字 slack 天去打开、从**真正成交那天**的开盘价起算持有期，判词由「等回来之后还剩多少」决定；且**必须同时印绝对收益**，否则会把「资金闲置」卖成「执行改进」（实锚=`astock_veto_fill_wait`：等待买回 r2008 报告执行成本的 **64%**，但两臂绝对年化各降 0.18pp / 0.08pp）。姊妹面=r2008 的 4.5% 统一门槛对「封没封涨停」有 **64% 假阳性**（301 只被等的名字里只有 107 只真封在该板块当日涨停价上）。正身=knowledge/METHODOLOGY_ASSETS.md E-20261123-r2010

### Project
- [2026-09-23] 集团法条指针（复述禁令·正身在各正典件）：治理闭环律=docs/governance.md（docs/orders.md=集团令统一台账·CEO 唯一审计面；无人值守轮轮首脏禁 git add -A 只定向 add；T0/T1 改动必注明 CEO 令来源，无溯源=假令=T0 最高违规）；AI 诚实律五律三防线=docs/governance.md §10（证据对/新鲜验证/宣称分级/原话锚定/存疑即标+Tools/selfaudit.ps1）；git 提交规范四层=cph4/versioning.md §4.3（标题≤50 字带溯源指针/正文≤200 硬顶 500/一 commit 一意图/无人值守强制 [via 机器代号]）；CEO 物理件提醒面=docs/orders.md「CEO 待办物理件」区常设（如实呈报不催办）。
- [2026-10-30 13:23:53] bm-a NATS 总线铁律（原文=10-30 orders 行+commit 6af4db78）：NATS 四件（FluxGroup-NatsBus/NatsClockHub/NatsHB/FleetAgent）+HQ-ProductionClaim=**全机队基础设施**（hub=100.110.185.62:4222，Mac 主控同读路径），停 bm-a 调度面时必须保留；Mac 连不上排查序=tailscale status→netstat :4222→Get-ScheduledTask FluxGroup-Nats*；bm-a 卡死合并/落后分叉收口=git reset --mixed origin/main+定向 checkout（主控文件以 origin 为准）+台账行在 origin 最新版上重提。
- [2026-11-02 14:56:04] 顶层三岔口定案（2026-11-02·CEO 授权"你科学做吧"→取推荐项，后续以"算了我科学做"再授权自决）：①产品线收敛（原判两条，经 CEO 纠正后为三条：内容/策略/游戏）②机队只干确定性重复活（配音/装配/质检/闸/批处理），重 GPU 活按项目租或云，不为"满负荷"造活 ③治理砍成三类决策（机器判有断言、人判48h有SLA、CEO裁方向/红线/花钱），取消七席名义投票。硬约束：开新线须答"谁买/谁判/哪台机干/第一件产物"；线连续7天无产物自动挂起；对外一切只出草稿签名权在CEO。
- [2026-11-03 00:25:21] [2026-11-03 凌晨] 吸嘟嘟夜批全链收口判例合订：①batchmode 构建铁律=必须 `-batchmode -nographics -quit`（无 -nographics 两连崩于 Application::InitializeProject，加参即愈；伴生 licensing『Access token unavailable』为噪声非根因）；②PS 后台工具壳『settlement 脱管』形态=wrapper 提前断开、打印空退出码/日志看似缺失，原生进程实际还在跑——判长构建真相只认三件：进程活否/日志存在否/产物 mtime，禁信包装层退出码（tuanjie exit 空≠失败）；③Unity 生成 csproj 不含新建 .cs（编辑器未重导入）——headless 编译验证须手工补 `<Compile Include>` 行（csproj=生成物不入库）；④源级门禁全文扫描含注释——注释禁引退役字面量/键名原文（写「名键」不写 vh.family.name），门禁字面量可编码封装意图（private/public 之争以无外部调用者判）；⑤夜总收：新前三关+新手流程+付费屏全部 Build succeeded（215MB/519 文件）+全套门禁绿+队列 done 27/59（构建产物=Build\Win64\吸嘟嘟V0.10.18\）。
- [2026-11-03 立 · 2026-11-20 校订] 本地模型每日雷达机制：正身=`Tools/fleet/model_radar.py`（scan/bench/decide/run/status），策略机器面=`cph4/fleet/LOCAL-MODEL-POLICY.json`（现役 v2-20261114：resident=qwen3.5:4b-mlx、alternative=qwen3:4b、embedding=qwen3-embedding:0.6b、big/longform=qwen3.5:9b-mlx、triage=qwen3.5:2b；**qwen3:8b 已退役、deepseek-r1:14b 本机禁跑，两者 2026-11-15 已从盘上删除**）。三条测量铁律=用 manifest 自身 digest 比版本（不用 config.digest）、评测必须 `think=false`、速度只认解码段并取中位。换档两条路（质量更高且速度≥现役 90%，或质量持平且速度≥105%），质量更低一律不换；自动拉档只拉同家族≤6GB 新品且每天≤2。**结论级事实：4B 级算术不可靠，机队所有数字由规则算、不交 4B**。细节=topics/local-inference.md。
- [2026-11-07 00:26:02] [2026-11-07 00:3x] CEO 需求总账 v1 已立并可自动核验（CEO「纵览我所有命令，自动化做到极致」）：31 条需求/10 域（自治·主控边界·机队满负荷·本地模型·产物真实·同步分发·素材资产·内容质量·汇报形式·边界合规），每条带原话锚点+判据；正身=`cph4/fleet/CEO-DEMAND-LEDGER-v1.json`，核验器=`Tools/fleet/demand_audit.py`（23 个机检探针，已接每日脉，rc=1=有缺口）；人读=`cph4/fleet/AUTOMATION-MAX-v1.md`，一屏=`CEO-DEMAND-BOARD.md`。首跑实况=18 条机检通过 / 1 条物理缺口（移动盘未挂）/ 12 条人判（内容质量与对外边界，故意不机检以免假绿）。**探针四次误报的教训**：主控只判得了自己盘上的东西——Windows 绝对路径、`C:/` 正斜杠盘符、子仓路径（quant/ 等）、`state/` 运行时产物，都必须判"远端待查"而不是"缺失"，否则把别机正常交付报成 48/15/6 张假完成。同轮真修=取消一张重复劳动卡（bm-b 与 bm-m 撞同一交付物，去重闸只在派单时生效、claim 后无人拦，记缺口 DUP-AT-CLAIM）。
- [2026-11-07 22:57:06] [2026-11-07 22:5x] 复盘席建成（CEO「也要复盘总结并推广经验的智能体」）：核心一条铁律=**推广≠写在报告里**，每条经验必须挂机器可核验落点，四类 rg断点/symbol码里判据/doc正身件/card卡模板。正身=Tools/fleet/retro.py + RETRO-SPEC-v1.json（判据数据）+ LESSONS-SEED-v1.json（人工署名种子）+ LESSONS-LEDGER.jsonl（台账）+ RETRO.md（屏），接脉 43200s。返回码三态=0 全落点 / 1 有"待落点"（不算已推广）/ 2 声称有落点却核验不到（假绿，最严重）。抽取来源=失败卡 error_class 与 cancel_reason 前缀的重复簇（min_occurrences=2）；去重按 (class, 症状前24字)；`also_matches` 让派生候选归到已落点条目下，落盘时把被覆盖的旧台账行剪掉（否则同一件事永远挂在"没推广"）。实测 19 条经验全落点、1 条诚实待落点（E-CONTRACT 重复2次）。RG-19 用三态负控守它（空落点/不存在的 asserción/真断言）。
- [2026-11-07 立 · 2026-11-20 压缩] 「堵点」五类形态（CEO「我说过很多次不要有卡点堵点」）：堵点多为**制度缝隙**不是故障——①去重去错（night_plan 把历史 DONE 当"已在册"，当天再也不派）②同一事实两处判据打架（心跳 vs 车道文件）③坏卡死循环（声明 cmd 与工具 usage 不符）④把远端子仓产物判成本地缺失⑤取样错位（试片当成品、道具图当美术图）。总则：任何环节先问「这一步会不会让人或机器停下来等」，会就改成默认继续；判据单点化，远端一律判"远端待查+定责持有机器"。正身细节=cph4/fleet/BLOCKER-TAXONOMY-v1.json。
- [2026-11-07 立 · 2026-11-20 压缩] 堵/坏/卡点闭环 16 类：正身=`BLOCKER-TAXONOMY-v1.json`+`blocker_loop.py`+台账 `state/blocker-ledger.jsonl`（同 (class,key) 只记一次、重复只加 strikes）。铁律=每类四件套（detect/resolve/every_s/escalate_after）缺一件 RG-23 就红，且带"摘掉一个检测器必须被 coverage 抓到"的负控。16 类=供给断供·声明未派·坏卡循环·卡契约坏·节点取不到卡·同步落后·阶段不跑·假红定性·队列漂移·假完成·永久UNVERIFIED·无主活卡·节奏漂移·质量不达·卷未挂载·备份不新鲜。**闭环必须走快批**（放慢批会被 300s 卡住＝假承诺）；自动解只许确定性可逆动作，不许改阈值/删数据/对外。
- [2026-11-11 立 · 2026-11-19 校订] 本机自启白名单：CEO 令「都记录在案然后全部暂停，等我梳理工作流」→ 44 个用户级 LaunchAgent 与 9 个登录项曾整体停用（plist 移入 `~/Library/LaunchAgents/disabled/20261111-pause/`，未删）；**现行=恒定 4 项白名单**（pulse / console / ollamamodel / llmgateway），验证三件=plist 恒为 4、`launchctl print` 的 runs 不增长、日志每轮打印 skip 原因。**停用顺序有讲究：先停守护类**（serviceguard/watchdog/selfwatch/resilience/toolwatch/loadwatch/modelwatch/usefulload/resourcegov），否则它们会把已停的重新拉起。恢复=`bash Tools/restore-startup.sh`；留档=STARTUP-INVENTORY-20261111.{json,md}。
- [2026-11-11 14:24:20] 两条机队级定案（CEO 连续三令）：①**机器完全自驱**（原话「机器没活自己找，自己全链路解决」）＝`AUTONOMY-V3.md`+`station_drive.py`（SENSE→SUPPLY→CLAIM→RUN→VERIFY→RECORD+HANDOFF）；主控不再造卡、原 supply 降为兜底，只有三件事上报=要模型/工位不在线/对外花钱不可逆；四条边界=不对外、不自封人判、无产物契约不建卡、无 cmd 判 NEED-CMD 不假跑。②**算力大脑=机队本地模型中心**＝`MODEL-COMPUTE.json` 端点阶梯（显式 OLLAMA_URL > gateways 按 order 探活 > 本机 11434），Agent 算力/批量文本/剧本文案一律走 brain、Mac 禁批量生成；任务颗粒度=`TAXONOMY-v1.json`（45 类型+59 工序），校验器 `work_matrix.py`。
- [2026-11-11 16:58:44] [2026-11-11] 跨系统事实正身已立（cph4/fleet/OS-MATRIX-v1.json + Tools/fleet/os_matrix.py 13/13，提交 da2a98bb0）：主控=darwin（bm-m-1，python3/zsh/fcntl/launchd）；公司生产力机·传家宝·小钢炮=windows（python/powershell/msvcrt/任务计划程序，路径 C:\ 与 K:\）；**算力大脑 OS 未验证**——原 STATIONS 写 windows 只是假设，已改 os=unverified + candidates[ubuntu,windows]，按规则 OS-7 回填前不得排卡。审计结果：304 个工具 cross 273 / dual 6 / mac_only 17（其中 13 个是主控守护类，已在 control_plane_only 声明）/ win_only 8。七条铁律=解释器名随 OS（python3 在 Windows 必 rc=9009）、路径盘符、fcntl vs msvcrt、launchd vs 任务计划、编码换行、系统专属命令双实现、未验证 OS 不排卡。另清 5 处 /Volumes/ 死默认值（artifact_status/asset_gap_audit/asset_incoming_verify/demand_gen/mac_farm）改用新 Tools/fleet/vault.py（env FLUX_VAULT > ASSET-VAULT.json > 空/报错）；mac_farm 原在导入期 SystemExit（vault.path=null 时连 --help 都跑不了），已修。

### Reference
- [2026-11-11 18:06:37] [2026-11-11] 环境条件矩阵=`Tools/fleet/condition_matrix.py`（提交 d0ba55dae，自检 5/5）：把"不同机器 × 不同环境偏差"做成 80 格可复算断言，并支持 --rounds 循环（每轮打乱顺序、不同种子）。三面=①系统面 15 格（mac/win/未验证 OS 下 mac_only·win_only·cross 工具可否跑，未核实 OS 一律拒）②版本面 44 格（5 台 × 11 类偏差：python 过低/ollama 过旧/ffmpeg 缺失/torch 过旧/聊天模型缺失/digest 被换/缺向量/未设 KEEP_ALIVE/探针 48h 陈旧/无探针）③核力面 10 格（大脑无 AVX2 不接 ASR、转码走降速档 1 并行、回测只在大脑 2 并行、白天份额压到 0）。铁律：**期望值独立写死**，不拿工具自身结果当答案；self-test 含"篡改一格必须判红"负控。首轮 15 格失败暴露两类问题：用例写错 12 格（脑无档位应判未定档、CPU 用例把类名按 '-' 切坏）、真规格缺口 3 格（Windows 三台未钉 digest→权重被换检不出，已在 AI-ENV-SPEC 登记 pinned_digest_note）。全量入口 run_all_tests.py 现 28 层、160 秒、28/28 全绿；评分验证维并入 24 套自检。

- [memory-gate] 记忆分层主题索引（按需读·2026-12-03 清退后由脚本重生成·69 份）：
- agent-ownership-mechanism.md（0 条）=.codely-cli/memory/topics/agent-ownership-mechanism.md
- art-craft-pixar-dudu-20261130-1203.md（84 条）=.codely-cli/memory/topics/art-craft-pixar-dudu-20261130-1203.md
- bigloom-agents-20261125.md（0 条）=.codely-cli/memory/topics/bigloom-agents-20261125.md
- bili-benchmarks.md（0 条）=.codely-cli/memory/topics/bili-benchmarks.md
- bili-run-20261128.md（0 条）=.codely-cli/memory/topics/bili-run-20261128.md
- compute-scheduling-time-slicing.md（0 条）=.codely-cli/memory/topics/compute-scheduling-time-slicing.md
- fact-supply-20261129.md（0 条）=.codely-cli/memory/topics/fact-supply-20261129.md
- fleet-dispatcher.md（110 条）=.codely-cli/memory/topics/fleet-dispatcher.md
- fleet-narrative-log.md（8 条）=.codely-cli/memory/topics/fleet-narrative-log.md
- fleet-repo-governance-20261130-1203.md（23 条）=.codely-cli/memory/topics/fleet-repo-governance-20261130-1203.md
- fleet-revive-runbook-20261115.md（0 条）=.codely-cli/memory/topics/fleet-revive-runbook-20261115.md
- game-dev.md（60 条）=.codely-cli/memory/topics/game-dev.md
- gate-integrity.md（12 条）=.codely-cli/memory/topics/gate-integrity.md
- git-surgery.md（19 条）=.codely-cli/memory/topics/git-surgery.md
- governance-council.md（5 条）=.codely-cli/memory/topics/governance-council.md
- gpu-squeeze-ceiling-20261118.md（0 条）=.codely-cli/memory/topics/gpu-squeeze-ceiling-20261118.md
- gzh-compute-20261127.md（0 条）=.codely-cli/memory/topics/gzh-compute-20261127.md
- gzh-content-system-20261124.md（0 条）=.codely-cli/memory/topics/gzh-content-system-20261124.md
- gzh-craft-recipe-20261202.md（0 条）=.codely-cli/memory/topics/gzh-craft-recipe-20261202.md
- gzh-images-20261201.md（0 条）=.codely-cli/memory/topics/gzh-images-20261201.md
- gzh-persona-20261124.md（0 条）=.codely-cli/memory/topics/gzh-persona-20261124.md
- gzh-polish-layer-20261202.md（0 条）=.codely-cli/memory/topics/gzh-polish-layer-20261202.md
- gzh-prose-psych-20261202.md（0 条）=.codely-cli/memory/topics/gzh-prose-psych-20261202.md
- gzh-refactor-20261201.md（0 条）=.codely-cli/memory/topics/gzh-refactor-20261201.md
- gzh-stock-panel-20261128.md（0 条）=.codely-cli/memory/topics/gzh-stock-panel-20261128.md
- gzh-thesis-and-gates-20261129.md（0 条）=.codely-cli/memory/topics/gzh-thesis-and-gates-20261129.md
- gzh-topic-judgment-20261124.md（0 条）=.codely-cli/memory/topics/gzh-topic-judgment-20261124.md
- gzh-wechat-20261123.md（0 条）=.codely-cli/memory/topics/gzh-wechat-20261123.md
- hardware-procurement.md（7 条）=.codely-cli/memory/topics/hardware-procurement.md
- housing-scrape.md（0 条）=.codely-cli/memory/topics/housing-scrape.md
- local-inference.md（14 条）=.codely-cli/memory/topics/local-inference.md
- local-lanes-20261127.md（0 条）=.codely-cli/memory/topics/local-lanes-20261127.md
- lora-nan-window-starvation-20261120.md（0 条）=.codely-cli/memory/topics/lora-nan-window-starvation-20261120.md
- lora-train-quality-20261118.md（0 条）=.codely-cli/memory/topics/lora-train-quality-20261118.md
- macbook-social-seat.md（0 条）=.codely-cli/memory/topics/macbook-social-seat.md
- machine-tuning-20261119.md（0 条）=.codely-cli/memory/topics/machine-tuning-20261119.md
- mem-20261113-drawing-set.md（0 条）=.codely-cli/memory/topics/mem-20261113-drawing-set.md
- mem-20261115-lora-training-fixes.md（0 条）=.codely-cli/memory/topics/mem-20261115-lora-training-fixes.md
- mem-20261117-local-model-vram.md（3 条）=.codely-cli/memory/topics/mem-20261117-local-model-vram.md
- mem-20261117-resident-content-quality.md（4 条）=.codely-cli/memory/topics/mem-20261117-resident-content-quality.md
- mem-20261118-resident-persona-integrity.md（0 条）=.codely-cli/memory/topics/mem-20261118-resident-persona-integrity.md
- mem-20261119-lora-product-gate.md（0 条）=.codely-cli/memory/topics/mem-20261119-lora-product-gate.md
- mem-20261121-persona-gates.md（0 条）=.codely-cli/memory/topics/mem-20261121-persona-gates.md
- mem-20261123-android-device-login.md（0 条）=.codely-cli/memory/topics/mem-20261123-android-device-login.md
- mem-20261123-fleet-tailnet-orders.md（0 条）=.codely-cli/memory/topics/mem-20261123-fleet-tailnet-orders.md
- mem-20261127-fleet-net-naming.md（0 条）=.codely-cli/memory/topics/mem-20261127-fleet-net-naming.md
- mem-20261127-github-tree-incident.md（0 条）=.codely-cli/memory/topics/mem-20261127-github-tree-incident.md
- multi-account-fengxia-20261120.md（0 条）=.codely-cli/memory/topics/multi-account-fengxia-20261120.md
- platform-login-state.md（0 条）=.codely-cli/memory/topics/platform-login-state.md
- quant-backtest.md（25 条）=.codely-cli/memory/topics/quant-backtest.md
- remote-exec-channel-20261119.md（0 条）=.codely-cli/memory/topics/remote-exec-channel-20261119.md
- repo-audit-sync-20261125.md（0 条）=.codely-cli/memory/topics/repo-audit-sync-20261125.md
- res-arbitration-20261123.md（0 条）=.codely-cli/memory/topics/res-arbitration-20261123.md
- session-archaeology.md（0 条）=.codely-cli/memory/topics/session-archaeology.md
- shortvideo-bili.md（9 条）=.codely-cli/memory/topics/shortvideo-bili.md
- silicon-world-canon-20261203.md（0 条）=.codely-cli/memory/topics/silicon-world-canon-20261203.md
- social-bili-20261122.md（0 条）=.codely-cli/memory/topics/social-bili-20261122.md
- social-loop-20261126.md（0 条）=.codely-cli/memory/topics/social-loop-20261126.md
- social-loop-20261127.md（0 条）=.codely-cli/memory/topics/social-loop-20261127.md
- social-loop-conductor-20261120.md（0 条）=.codely-cli/memory/topics/social-loop-conductor-20261120.md
- social-practice-20261118.md（0 条）=.codely-cli/memory/topics/social-practice-20261118.md
- social-publish-verify-chain.md（0 条）=.codely-cli/memory/topics/social-publish-verify-chain.md
- social-reply-20261124.md（0 条）=.codely-cli/memory/topics/social-reply-20261124.md
- tool-pitfalls-bma-20261127-1203.md（25 条）=.codely-cli/memory/topics/tool-pitfalls-bma-20261127-1203.md
- tool-pitfalls.md（54 条）=.codely-cli/memory/topics/tool-pitfalls.md
- train-concurrency-segment-acceptance.md（0 条）=.codely-cli/memory/topics/train-concurrency-segment-acceptance.md
- training-verdict-noise-and-power.md（0 条）=.codely-cli/memory/topics/training-verdict-noise-and-power.md
- wechat-gzh-20261124.md（0 条）=.codely-cli/memory/topics/wechat-gzh-20261124.md
- xidudu-cognition-20261203.md（0 条）=.codely-cli/memory/topics/xidudu-cognition-20261203.md
