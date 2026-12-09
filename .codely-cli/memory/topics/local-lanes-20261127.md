# 本机「一线一进程 / 一线一模型 / 一线一算力槽」（2026-11-27 立）

> 令源：CEO 2026-11-27「先把本机自动化任务和算力分配都停了，然后规划好，每条线给一个专用的，
> 比如 b 站的给一条，公众号给一条，好好测试」＋「每条线专用一个模型和一块算力资源 不要重叠，
> 当然如果本地不够同时运行的时候就可以排队」。
> 正身：`cph4/fleet/LOCAL-LANES-v1.json`（机读）/ `.md`（人读）

## 一、结构（当前在跑）

- 5 条线：bili（B站双号）、gzh（公众号）、collect（纯 HTTP 采集）、train（烘焙+训练+评测）、ops（只读体检+一屏）。
- 3 个底座：`com.fluxgroup.base.browserd`(8791)、`com.fluxgroup.model.bili`(8788)、`com.fluxgroup.model.gzh`(8789)。
- 执行体：`Tools/fleet/line_runner.py --lane <线>`；安装/卸载/踢一拍：`Tools/fleet/lane_install.py --install/--uninstall/--kick`。
- 算力槽：`Tools/fleet/compute_broker.py`（flock 原子租约 + pid 存活 + TTL + queue.jsonl 先来先得）。
- 一屏：`cph4/fleet/LANES-BOARD.md`（含"算力槽：持有者/排队"行与"最近实跑（含失败）"列）。
- 总开关：`.codely-cli/state/LANES-PAUSED`；状态：`.codely-cli/state/lanes/<线>.json|.jsonl`。
- 旧 35 项归档：`~/Library/LaunchAgents/disabled/20261127-ceo-stop/`；停机清单 `STOP-INVENTORY-20261127.json`。

## 二、为什么要重建（旧形态的病灶）

- 35 个 LaunchAgent 里养号 9 个调度器、训练 6 个、体检 6 个，互相抢同一个 browser profile。
- `res_alloc.may()` 的"平台时段轮转"让公众号给 B 站让位，gzh 台账里 68 拍空转。
- 判据看"台账有没有长"，于是「入库 0 篇、失败 38 次」也记 OK（假绿）。
- 专用车道（`FLUX_LANE`）现在只受容量闸，不受轮转；轮转只留给无车道的临时调用。

## 三、踩到并修掉的五个坑（都可复用）

1. `res_alloc.train_running()` 只 grep `mlx_lm` → 把 8788 推理服务当训练，训练线永远让路、一屏永远说"训练在跑"。正法=按真实训练命令行匹配（train_build/train_forever/mlx_lm lora），并加纯函数负控。
2. `user_agent.py` 的 `coin/fav/follow` 走 `_with_video → sc._launch` 冷启动；常驻 browserd 握着 profile 锁时必超时抛错，整场会话 rc=1。正法=单步兜异常、记失败继续（"任何一步失败不中断整场"）。
3. `forum_comments.py --books N` 先切片再过滤"已采过"→ 前 N 本采过就天天采 0 本。正法=每拍采 N 本**没采过的**。
4. `news_comments.py` 无单拍上限，列表页带出上百篇 → 一拍跑十几分钟。正法=`--max-docs`；采集器 `rc=3` 语义=本轮无新内容（判 SKIP，不是故障）。
5. 自检写生产路径：`--self-test` 里调 `h_ops` 写真实一屏、调 `tick` 写真实状态，把"表外作业 com.fluxgroup.rogue"写进了生产面板。正法=tick 加 `persist=False`、一屏路径与 launchctl 读取都可注入、自检只写临时文件。

## 四、判据纪律（写死）

- 只认产出：gzh 看 style_pool/articles/industry/train_rows/struct_n 增长（`pool_todo` 变小可能是清死链，不算）；bili 看窗口内真实动作且无 need_login；collect 看语料行数真的涨。
- 一屏要留失败：单独一列"最近实跑（含失败）"，不让 10 分钟后的 SKIP 把失败盖住。
- 坏号先停：某号 need_login 之后再无成功动作就不排它，另一个号顶上；登录后有成功动作自动恢复。
- 排队是正常状态：QUEUED 不算失败，下一拍再来；任何"偷偷并行"都必须能被 `compute_broker --self-test` 打红。

## 五、实测数字（2026-11-27 夜）

- 两模型各 RSS ≈ 2.9GB；加第二个后 swap 仍 2866.5MB（未涨）。
- 并发租约：bili granted 22:42:03 / released 22:42:11 / gzh granted 22:42:12（零重叠）。
- 采集四子任务：news +472、music +27、forum +106、industry +50；语料 117,958 → 119,179 行。
- 自检：line_runner 33/33、compute_broker 9/9、res_alloc 22/22（均含负控）。
- 已知阻塞：B站 acct1 登录失效（需扫码）；公众号风格池只剩死链（需新种子或修 chejiahao 解析）。

## 六、2026-11-27 夜补记（B 站登录与整场跑通）

- acct1 重新扫码登录成功：mid 388497033（大喵没鱼吃），profile `~/.fluxgroup/browser-bilibili`。
- 整场会话首次跑通（rc=0）：4 条观看、2 次点赞、1 条弹幕被"与 11-22 那条太像"去重拦下、落 session 行。
- 又修四个坑：①`social_comment.browse_video` 收尾调用从未定义的 `release_profile_lock` → 每条视频看完就 NameError 崩整场；②投币/收藏/关注走冷启动抢不到常驻 profile 锁（白等 180s）→ 接进 browser_daemon；③收藏请求体漏 `csrf` → code -111；④browserd 等锁压到 `FLUX_PROFILE_WAIT=25`，避免一个长占锁请求把单线程服务器卡死。
- 实测：coin/fav/follow 经常驻浏览器全部 code=0；like 早已走 daemon。
- 跨线冲突实锚：另一条线的 `measure`（outcome_harvest --days 7）会长时间占 B 站 profile，单次上限 900s；B 站线在它退出后立刻恢复。

## 七、养号配额放开（2026-11-27 第二道令：两号轮着实战）

CEO 原话「你2个账号轮着去实战，放开点，不要这么保守」。落到代码的数值（勿擅自回退）：

- 会话密度：`social_session.make_plan` 6-9 → **8-11 场/天（夜尾加 0-1）**，全天铺开、晚间 19-23 加权，间隔 ≥25 分钟，2-6 点仍静默。
- 单场：8-32 分钟；动手预算 0-3/场，全天封顶 **14**。
- 单场比例：点赞 ≤70%（原 60%）、说话 ≤45%（原 35%）、投币 25%、收藏 18%、关注 ≤2/场。
- 每号每日：赞 **50**、弹幕 **12**、评论 **6**、投币 **8**、收藏 **6**、关注 **3**（`AGENT_LIMITS`）。
- 轮号：上一场是谁这场换另一个；只有 need_login 的号才跳过（`pick_account(last, rows)` + `account_health`）。
- 边界不动：同视频 7 天 ≤1 条、两号动作错开 ≥10 分钟、导流/引战/硬广一律拒、夜间静默。
- 自检断言随令更新（不是放宽后不测）：`user_agent --self-test` 22/22、`social_session --self-test` 6/6；配额断言改为读 `AGENT_LIMITS`，并保留"未到配额不误拦"负控。

## 八、评论实战为什么是 0，以及怎么修通的（2026-11-27 深夜）

三条独立冲突叠在一起，任何一条都能让评论整晚为 0：

1. **退步段误判**：`_seg_skip_no_base` 只要"车道名不是基座"就拒；而基座车道是 Ollama（已停），
   回落到 8788 后被判"用了更差的适配器"。修法：`serving_adapter()` 先看进程真参数
   （`live_adapter()` 从 `ps` 里取 `--adapter-path`，没有就是 base），取不到才信 `ACTIVE.json`。
   实锚：ACTIVE 被一次失败的 route 写成 ckpt300，进程其实跑基座，只看指针会得出反的结论。
2. **字数带没有交集**：shallow 段分段带 10-20，D 臂闸 21-90 → 生成端永远写不到、闸端永远拒。
   修法：生成带与 `arm_probe.ARMS[arm]` 求交集，无交集以闸带为准并留 `band-vs-arm` 台账。
3. **贴题闸靠碰运气**：闸按"标题 2-4 字滑窗"判，提示词没要求 → 12 条里 6 条死在"与本视频无关"。
   修法：从标题取前 3 个 2-3 字词，提示词要求"自然带上其中一个"。

修完实测：acct3 于 23:53 真发出一条评论（rpid 325325783936，视频 BV1c9RjBXE9U，
"那个莫愁乡突然就是莫愁乡转场，这识别度直接拉满 [doge]"）；6 条候选过 1 条（其余死在
repeat_gate / smell_gate / 编造称呼，属正常质量闸）。

节拍：bili 线 300 秒一拍、8-23 点全时段、每天 8-11 场（两号轮），train 线只在 1-6 点（7 点留给早场）。

## 九、2026-11-28 早间事故：自己的底座挡住自己的线

**症状**：计划里 08:39 与 10:08 两个窗口，B 站线一拍都没开，全天连跑 0 场。
日志同一句：`已有 2 个浏览器 profile 在跑（上限 2）`。

**根因两层**：
1. `browser_daemon` 只在"同一个 profile 下次被用到"时才关空闲上下文；没人用的上下文就一直挂着，
   两个号的浏览器从昨夜挂到早上，profile 锁与进程都在。
2. 容量闸把"浏览器进程数"当并行风险；但独占线（bili/gzh）本来就被 `compute_broker` 串行，
   再用数量拦等于自己挡自己。

**修法**：
- 底座每次请求前 `sweep_idle()` 清扫超过 `FLUX_BROWSERD_IDLE_S` 的上下文（必须在服务线程里关，Playwright sync 有线程亲和）。
- 容量闸：`compute.exclusive=true` 的线不看浏览器数量；非独占线上限 2→3。
- 自检固化：`line_runner` 34/34（新增"独占线不看浏览器数"与"非独占 3 个必拒"）。

**通用教训**：闸的判据要区分"资源被占用"与"资源被自己占用"。闲置的常驻上下文不是并发，
把它算成并发会让生产线的窗口全部静默丢失——而 SKIP 不报错，只看一屏会以为"没到点"。

## 十、开一条新线的完整工序（2026-11-29 加懂车帝时踩出来的，五道，少一道就静默坏）

1. **配置**：往 `LOCAL-LANES-v1.json` 的 `lanes` 加一项（id/label/every_s/hours/needs/
   entry/entry_args/timeout_s/acceptance/kill_criteria/compute）。
2. **注册 handler（最容易漏）**：`line_runner.py` 底部有 `HANDLERS = {...}` 字典。
   只加配置不加 handler，`tick()` 立刻 `KeyError`，launchd 每拍崩一次，
   而一屏看不出原因（状态文件压根不生成）。**自检里要有一条覆盖它。**
3. **返回码语义**：handler 靠子进程 rc 判状态。约定 0=OK / 2=待条件(如 NEED-LOGIN) /
   3=EMPTY(采到0) / 4=DEFER(资源排队) / 5=按纪律不出稿 / 其他=FAIL。
   这几档必须能分开：把"排队"记成 FAIL 会让人去查浏览器，把"待登录"记成 OK 会让人以为能发。
4. **plist 单装**：`lane_install.py --install` 会重装全部线（会 bootout 正在跑的 train/browserd）。
   只加一条时，直接调 `write_plist()` + `bootstrap`，不动其他线。
5. **跑一次完整链路**：手动跑 `dcd_loop.py` 不算通，必须跑 `line_runner.py --lane <id>`——
   它才会写 `.codely-cli/state/lanes/<id>.json`，一屏才从 `NEW` 变 `FRESH`。

**另一处静默坏**：一屏表格单元格里若带 `\n`（why 多行），整张表会被撑断，
后续行全跑到表格外。渲染时必须压平（`" ".join(str(s).split())`）。

**第三处静默坏（2026-11-29）**：卡死判据 `STALE = 3×every_s` 会把**正在干活的长任务**
判成卡死，而自愈会 kickstart 踢进程——闸自己打断生产。实锚：bili 的 `every_s=300`
但 `timeout_s=2400`，一场养号会话跑 12 分钟被判 STALE 并踢一次，会话白跑。
正法：`limit = max(3×every_s, 1.5×timeout_s)`。任何"每 N 秒一拍"但"单拍可能跑很久"
的线都要按这条算，否则间隔越短越容易被自己踢死。

## 十一、职责表写的活没人干：让体检线按 cad 接管（2026-11-29）

**症状**：`duties_audit.py` 报 STALE 7 项，证据停在 5 天前。执行体都在、表也在写，
但**没有任何调度**——CEO 停用 pulse/drive 之后，这批职责就成了"纸上有、实际没人干"。

**为什么不能每项开一个 launchd**：作业数已经 11 个，再加 7 个会让"表外作业"闸和运维
成本一起涨；它们的周期都是 T360/T1440，没必要常驻。

**正法**：`h_ops` 里加一份白名单，按证据龄期补跑：

| 职责 | 执行体 | cad |
|---|---|---|
| F04 磁盘分级 | storage_curator.py | T360 |
| D03/B06 假完成+阻塞 | improve_drive.py --scan | T360（同一证据，一次解决两个） |
| E06 情况台账 | situation_audit.py --write | T1440 |
| D01 抽检 | master_patrol.py | T1440（rc=1 是"有发现"不是故障） |
| C02 产品交付缺口 | game_submit_pack.py | T1440 |
| A04 模型版本雷达 | model_radar.py scan | T1440（约 70s） |
| B02 群控 | fleet_control.py **--status** | T15 |

**边界（比机制本身更重要）**：白名单只收**只读/生成报告**类。
`fleet_control.py --poke/--sync/--task` 会向别的机器下发命令，
**永不进自动表**——体检线可以看，不可以命令机队。
判"能不能自动跑"的问法：**这个动作会不会让另一台机器改变状态？** 会，就必须有人决定。

实测：STALE 7→0，OK 16→23，36 项 = 23 OK + 12 PAUSED-BY-CEO + 1 IDLE。

**姊妹教训（闸扫源码时）**：源码扫描型闸（如 RG-15 扫"整文件覆盖写队列"）
必须**不扫自己**——闸自己的文件里必然有正则与探针字面量，扫自己只会自证违规
（同族事故：判据器把自己列进自检清单导致 881 进程）。另：`globals()["QUEUE"]`
这种间接写法是"自检把路径重定向到 mkdtemp"的标准形态，不该算违规；
但真正的 `open(QUEUE, "w")` 必须仍被抓，所以排除时要配一条负控断言。

