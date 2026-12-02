# 硅基城市 / 居民 / 机队基线（2026-11-27 实测）

> 本件=2026-11-27 会话对「硅基智能体 + 城市」的全面核对结果，供后续会话直接接手。
> 所有结论均为当日实测（文件时间、进程、计划任务、git、fsutil），非按记忆复述。

## 一、工作区拓扑（重要，先判再读）

| 路径 | 性质 | 内容 |
|---|---|---|
| `C:\Users\sjs20\Desktop\FluxGroup` | **集团主仓活体** | `docs/orders`（11-20）、`life/BigLife`（11-27 仍在写）、`Tools`（11-27）、`cph4`（11-26）、`quant`（11-24）、`.git`（11-27） |
| `D:\FluxGroup` | 城市仓物理位置 + 根仓旧副本 | `gaming`（78.17GB，城市真身）、`media`（68.32GB）、`archive`（2.54GB）、`recon`（14.37GB）、`build`（9.51GB）等；根目录 `docs/cph4/Tools/life` 为 10-21 前后的旧副本 |
| `C:\...\FluxGroup\gaming` | **Junction → D:\FluxGroup\gaming** | `Attributes=Directory, ReparsePoint`；`LinkType=Junction`；`Target=D:\FluxGroup\gaming`（2026-11-27 复核） |
| `C:\...\FluxGroup\media` | **Junction → D:\FluxGroup\media** | 同上 |
| `C:\...\FluxGroup\_offload` | Junction → `D:\FluxGroup-Offload` | 大件卸载区 |

判活法（三选一即可）：`Get-Item -Force` 看 `Attributes/LinkType/Target`；`fsutil file queryfileid` 对比两侧是否同一文件；`dir /AL` 看重解析点。

分裂记忆面：本会话 `append_memory(scope=project)` 写入 `D:\FluxGroup\.codely-cli\memory.md`（2.4KB），而 C 侧主仓同名文件为 146KB，两者不同步——C 侧会话看不到本次记录。

## 二、硅基城市（FluxVerse / CityWeb）

- **载体切换**（CEO 2026-11-26 令）：旧 Unity `City3D/` 与 2D `City/` 已删除退役；现役 three.js 工程=`D:\FluxGroup\gaming\FluxVerse\CityWeb`。
- **交付形态**：双击 `CityWeb\dist\index.html`（file:// 零服务器）；`city-data.js` 每轮 tick 导出，`city-slice.js` 为 OSM 切片。
- **体量**：3,581 栋真实 OSM 建筑（陆家嘴+北外滩 17.5km²），约 932k 三角面；BatchedMesh 合批后约 1,560 draw call。
- **架构 v2**（`cph4/city-architecture-v2.md`）：`core/` 内核 + System 注册 + 分层依赖（world/live/sim/play）+ 帧预算（30Hz 逻辑 / 2Hz 慢系统）。
- **玩家**：`P-0001`「第 N+1 位居民」，可走、E 键对话、lifeState（能量/年轮/名声/离线补算）、硅基猫形态试点。
- **城市尺度律**：可步行核心区 ≤800m；观赏尺度与步行尺度分离。
- **数据契约**（`cph4/city-foundation.md`）：单一写入者矩阵；agent-loop / city-bridge / places.json / player-trace-v1；跨仓闸 `Tools/city_contract_check.py`。
- **运行态**：`FluxVerseTick` 每 5 分钟，2026-11-27 10:51 一轮 PASS；数据面 10:46 刷新。

## 三、硅基智能体（BigLife）

- **正典**：`docs/CODEX.md`（三层模型/物种/命名/语言/服装/思想/进化）+ `docs/SILICON-LIFE.md`（12 体征/八律/路线图）；对外永不宣称「有意识」。
- **规模**（2026-11-27 QC）：10,114 卡 / 10,113 在册 / 10,113 有年轮；城区 GAME 2817、QUANT 2516、MEDIA 2013、治理岸 1228、外环 1018、江面 519；碳基 7604 / 硅基 2003 / 像素灵 503 / 灵族 4。
- **每日行动闭环**：`Tools/city_agents.py` 8 拍 × 约 94 席，`hash(cid|day|turn)` 确定性；地点取 `places.json`，相遇取卡面真实关系且必须双向；产物 `state/agents/agent-loop-<day>.json`（11-27 为 180KB、720 条事件）→ `world-public/agent-loop.json` / `city-bridge.json` → CityWeb 按拍回放。
- **机器居民 5 席**（BG-A/B/C、bm-a、bm-b）自 2026-11-17 起沉默：`qwen3:4b-instruct` 不在本机 Ollama 名单（404）；需换 `FLUXVERSE_RESIDENT_MODEL` 或拉模型。

## 四、机队分工（CEO 令）

- **2026-11-20**：DASHENG（本机）只做硅基城市（FluxVerse/BigLife/BigHouse）+ 游戏公司（提审/构建/图标/截图）；自媒体、AI 漫剧/短剧/短视频/MV/账号运营移交传家宝（FLUXGROUP 100.123.74.104），对外发布仍归 CEO。正身=`cph4/fleet/HANDOVER-20261120-CONTENT-TO-VISUAL.md`。
- **2026-11-27**：一切美术效果/视觉特效的**实现**归小钢炮（`cph4/fleet/ART-IMPL-OWNER-20261127.md`）；本机负责产线与数据面。
- 工作流：2026-11-11 起 v3 工位制（`station_drive`），旧 `queue_claim/backlog_fill/fleet-dispatcher` 退役。

## 五、当日实测断点（后续接手优先核）

1. `census/export/citizens-light.jsonl` 末行截断（`ng_date": "2026-11-22"}`），文件停在 11-23 01:31 → `needs.py` / `behavior.py` 每轮 JSONDecodeError。根因=导出面原地写与消费读并发；修法=临时文件+原子替换。
2. QC 报 1,060 条异常，约 100 张卡缺 7 段（语言/服装/经历/行为/关系/钩子/溯源）；抽查 C-00033 的 11-26 版本同样缺 → 历史短卡存量被更严口径翻出，不是当日新坏。
3. `street_behavior` 探针仍读已删除的 `City/Assets/Data/residents-street.json` → 城市面板 STREET unknown。
4. `status-face` 已 491 小时未更新；基准面超期 17 天；`r2-site` / `ambient` 仍指向已删除的 `City3D/.../CityWhitebox.unity`（假红噪音）。
5. GPU 泵闸因 VRAM 空闲 6,041MB < 6,500 阈值而关闭 → 每轮只跑零 GPU 面（`agent suppressed`），非故障。

## 六、文件指针

- 城市：`D:\FluxGroup\gaming\FluxVerse\CityWeb\`（README / dist / src / docs）
- 数据：`D:\FluxGroup\gaming\FluxVerse\world\world-state.json`、`world-events.jsonl`、`world-public\`
- 居民：`C:\Users\sjs20\Desktop\FluxGroup\life\BigLife\`（census / state / Tools / docs）
- 契约：`C:\...\cph4\city-foundation.md`、`cph4\city-architecture-v2.md`
- 令台账：`C:\...\docs\orders.md`（尾行=最新）
