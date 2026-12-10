# R-20261017-drama-ep-qc-batch2-01 — 批二（EP011-020）抽检+定向重摇处置收官

> 溯源：drama-001 量产线批二交付面；承 R-20261017-drama-ep-qc-anchorfix-01（CLIP 预算层新管线全量重烧后的首个新批次抽检）。抽检律=三代表系+重点面（锚人物/画风统一/字幕字卡）；处置律=问题解决后才准呈现。
> 验证声明：全部帧验=2026-10-17 03:0x-03:3x 多模态中性描述对照 EP JSON spec 自判（抽检工作律执法）；变体筛=8 seed 对照板格裁。

## 一、抽检设计（三代表系·12 帧）
- **EP013**（五角色全阵=XIONGWEI 无框眼镜/XIONG 50 岁年龄锚最佳考场）
- **EP014**（54 字全剧最长字幕+30 字长卡=折行裁切考场）
- **EP011**（RED+CH 双人柜台=双人错位考场）
- 另取 EP016_01/EP020_01/EP020_25（卡/风格点）+ 五帧画风板（EP011/013/014/016 跨集）

## 二、轮一判读（装配 v3 双补丁面=全过）
| 面 | 判 |
|---|---|
| **字幕** | 7/7 全过：48 字 4 行/54 字 5 行全在框零裁切（wrap_sub 递归折行实测扛住全剧最长句） |
| **字卡** | 4/4 全过：21/26/30/7 字卡逐行折行居中零裁切（EP014_20 30 字折 7 短行=碎片化观感·无裁切·记为排版微瑕） |
| **画风** | 大面统一（90s 少年漫画系·板上四帧同源）；两处轻漂（EP014_18 单色化/EP013_18 红漩涡底偏现代） |
| **人物锚** | **9 镜 8 命中问题**（详下）——anything-v3 文本锚遵从天花板，v1.0 系统性弱面 |

轮一人物锚问题清单：EP011_02 缺 CH（双人变单人）/EP011_06 满仓**性别翻**（女装花裙）/EP013_18 主体翻（屏幕镜变肖像）/EP013_19 熊天成**年龄翻**（青年脸）/EP014_18 三人剪影变两人洗衣房/EP020_01 CH 被乱链拖走（watch chain 误读=长发锁链人）/EP016_01 部分分（酱料在杯中搅而非桌上画线）/EP013_17 部分（眼镜有但非无框）。

## 三、定向重摇处置（variants3·7 靶×8 seed·正向锚补强·与主线队列 FIFO 交织零停车）
手法=批一 variants 范式：变体 seed=92000000+ep*100+n+k*1000；补强仅正向词（双人=facing each other across the counter/满仓=fat cheerful young man + hawaiian shirt open over white tank/XIONG=early fifties + silver-gray temples + deep expression lines/三人=three figures stand in a row at the rooftop edge）；EP013_18 按 spec「熊伟（画外）」撤人物锚改纯 CRT 屏。逐 job 重试自愈=与 runner v2.3 复活咬合实证（v5 撞车道杀 comfy→候拍复活续烧成功）。

**裁决胜果（回填 6 镜·原帧备份 eps-kf-variants3/orig/）**：
| 镜 | 冠军 | 终验 |
|---|---|---|
| EP011_02 | v1 | 双人柜台齐（RED 马尾套装+CH 深西装白衫对峙）✓字幕 4 行零裁 |
| EP011_06 | v4 | **胖男花衫回归**（性别翻根治·抱瓜代奶茶托=道具微漂）✓ |
| EP013_18 | v6 | CRT 红框屏正主（主体翻根治）✓ |
| EP014_18 | v5 | 三人天台+城市线（组合根治·**顺带治愈单色漂移**=彩色渲染）✓5 行字幕零裁 |
| EP016_01 | v7 | 桌面酱料走势图可读（部分分→及格）✓ |
| EP020_01 | v0 | 短黑发白衬衫+红金大板（锁链怪根治·板字=风格化伪字属可接受）✓ |

**全灭 1 靶（v1.1 最强证据）**：EP013_19 熊天成——补强锚（early fifties/silver-gray temples/deep expression lines）+8 seed **全数年轻脸**（最多做到深红领带）→ **anything-v3 无法渲染 50 岁男人=底模能力硬伤，文本锚与 seed 均不可达，LoRA/换模唯一解**。原帧保留（office+牛皮纸报告场景保真最高）。

## 四、残留清单（呈 CEO 面·v1.1 升级证据链）
1. XIONG 50 岁年龄不可达（本件 §三）——v1.1 LoRA 优先级最高实证
2. 满仓/双人/三人等组合镜偶错位——重摇可救但每批消耗（v1.0 打补丁式·v1.1 视觉锁根治）
3. 卡排版微瑕（30 字卡 7 短行碎片化）——后续可调 card_lines 断句策略（标点优先切）
4. 画风 98% 统一·偶发单帧渲染偏移（EP014_18 已治愈·机制=seed 换血）

## 五、运维面增补（本窗批二收口中的产线执法·判例⑧前奏）
- **runner v2.2**（起服后 45s 探活·死则当拍重生）+ **v2.3**（拍中被杀→时间预算内复活+第二程烧制）：今晚车道杀 comfy 节奏加密（起后 30s-3min 即亡·整拍报废实锚），v2.3 后拍利用率回升；v2.1 原版已归档 archive\drama-runner-v2.1-archive-20261017.ps1
- **释放阀泄漏补完**：ollama 守护进程（10-16 21:03 起）未被原阀杀——消费方（BM 轮/BiliReply）一调用即拉起 GPU runner（02:52:02 实锚 3.7G 与烧制争 VRAM）→ 本窗已杀守护+runner（VRAM 4407→830MiB）；**恢复三件照旧**（删 pause+enable 双任务=Serve 任务自动重启守护）
- **滚动守望在役**（watch_assemble_rolling.py）：批 3-6 齐图自动装配+全 60 收官自动执行 Ollama 恢复三件（恢复义务机械化）
- **PS 新坑**：PowerShell 变量名**大小写不敏感**——$V 被 $v 覆写=路径串成相对路径整批失败（零损伤·换名重做即愈）；与函数名撞别名坑同族
- **仓卫生待诊**：FluxGroup 仓 git 维护任务连报 `empty filename in tree entry`（fsck 定位坏树=e4ac4f6b9b17ed746661c81730a9b55b4dfe9593·badTree 不可解析）；push/fetch/ls-tree 全畅通=非阻塞；坏树挂靠 ref 定位=rev-list 全量扫描在飞（疑 fleet pusher Git Data API 树手术坏件）

## 六、交付
- 批二成片=C:\Fluxgroup\FluxGroup\subsidiaries\media\drama-eps\EP011.mp4 … EP020.mp4（10/10·重摇版）
- 证据目录=subsidiaries\media\drama-eps\qc-frames4\（12 抽检帧+画风板）+ eps-kf-variants3\（56 变体+对照板+orig 备份）
- 下一批：EP021-030 烧制中（滚动守望自动装配）→ 批三抽检同律
