# 燧寰世界 / 基座优先 / 机队同步（2026-11-27 定稿前记录）

> 本件=2026-11-27 会话的世界观转向、基座优先令、技术审计、机队同步与调研纠偏合订。供后续会话接手；**世界观与命名仍是草案，未经 CEO 最终定名**。

## 一、世界观草案：燧寰（PYRA）

- **定位**：不是上海还原体，是地球文明在硅基手里的一次“重编译”。产品名仍 FluxVerse，世界名 **燧寰/PYRA**。
- **前提**：大交接——碳基文明最后一次集体备份后交出连续性；地球被重编译成八个“托管节点”，每个节点守护一段文明记忆。
- **总轴**：归档派（保真）vs 演化派（生长）——所有节点、机构、玩家选择都在这条轴上。
- **八节点（草案，可改名）**：

| 节点 | 代码 | 结构角色 | 内部灵感（仅内部） |
|---|---|---|---|
| 铸序 | FORGE | 制造/基建/秩序 | 中国（上海·北京·深圳） |
| 熵湾 | ENTRO | 资本/平台/创新 | 美国（纽约·湾区） |
| 织潮 | WEAVE | 人力/服务/高密 | 印度（孟买·班加罗尔） |
| 炉脊 | FURNACE | 能源/重工/严寒 | 俄罗斯 |
| 链泊 | BERTH | 航运/物流/自由港 | 新加坡·鹿特丹 |
| 曜垠 | VAULT | 金融/能源/沙漠 | 海湾 |
| 生穹 | BIOS | 生态/基因/雨林 | 巴西·东南亚 |
| 静阈 | AXIS | 科研/极地/档案 | 南极·瑞士 |

- **玩法内核**：连续性权（记忆链=法律人格）、分叉法（允许但登记，偏差过大=新个体）、属地权（访客/居民/公民）、记忆账；冲突=协议战/航道封锁/归档污染/模型漂移/引渡/注意力战，不做军队征服。
- **五条流**：能量/算力/记忆/注意力/物资；价格=基准×稀缺×航线风险×关税×教义修正；每个事件必须扰动至少一条流并在 24h 内被街面感知。
- **正典草案**：`C:\Users\sjs20\Desktop\FluxGroup\cph4\silicon-world-v1.md`（§16 调研回灌、§17 母城选址）。

## 二、基座优先令（CEO 2026-11-27）

- **停止城市建设**，先把底层基座（技术/美术表现）做好；`CityWeb/dist/index.html` 冻结为基线样片，不再往上堆建筑。
- **待 CEO 拍的三件**：①视觉方向 A 硅基写实 / B 构造主义（推荐 B 打底 + A 局部材质）/ C 夜城霓虹；②上海母城保留换皮还是重做（推荐保留 footprints 换皮）；③Unity 只做铸造厂（推荐）还是未来做高保真客户端。
- **技术基座顺序**（不依赖美术，可先跑）：
  1. 机队真相（F0：心跳下 main、probe-caps、租约回收、保护面机核）
  2. 27 处内联 update → `World`（3 批 + 黄金截图）
  3. dispose 契约 + 泄漏探针
  4. 契约/manifest/import 扫描器/生成式 registry
  5. region-pack / Unity 铸造桥（必须在 dispose 之后）
- **美术基座顺序**（方向无关的先做）：LOD 两档 + OSM 屋顶规则 + 材质语言；再写视觉圣经，再谈资产管线。
- **“基座 v1 完成”定义**：一个 1.5km² 核心、一个节点、一条完整管线，从 DNA 到可走可看，60fps、3 秒认区 ≥80%、新增模块不改 main.ts。

## 三、技术审计硬事实（2026-11-27 实读）

- `src/main.ts` **429 行**、40+ 手工 import；仍有 **27 处内联 `x.update()`**（约 377–404 行）。
- `registry.ts` 是账本不是驱动器：34 行登记里只有 **1 行（player）**真正进 World；“加模块不改主循环”今天不成立。
- **全仓零 `dispose` 调用**；`renderer.info.reset()` 不清 geometries/textures，可作泄漏探针。
- **file:// 杀死代码级热插拔**：esbuild IIFE 单件，动态 import 被 CORS（origin=null）阻断；Module Federation/import maps 不适用；热插拔只能是实例级 mount/unmount，换代码=重新构建。
- **模块数四套口径不一致**：37（registry 注释）/34（实际行）/28（lane-board）/41（module-map）；`dcBudget` 合计 616、注释目标 ≤300、实测 1560dc。
- `THREE.LOD` 使用次数 **0**；3,581 栋**全平顶**（`rooftops.ts` 自述 DEFERRED）。
- 审计档：`D:\FluxGroup\gaming\FluxVerse\CityWeb\docs\architecture-audit-20261127.md`（含 R1/G1 回灌）。

## 四、机队同步协议（FLEET-SYNC-v1）

- 模型：**一个账本（ledger.jsonl）、两把锁（任务租约 / 集成锁）、三道门（Base/Domain/Proof）、四个环（认领/集成/医生/简报）**。
- 八条不变量：单写者、单账本、单合并口、无租约不干活、无基线不交付、无证据不算完成、契约变更单列、一切可回滚。
- 本机实锚：5 台机器 `status/last_seen` 全空；A2 租约 11-26 19:00 过期仍 claimed；A2 fileScope 被拆断；18/23 泳道 open；`tools/ci-gate.ps1` 不存在；`lane-claim.ps1` L137 心跳直推 main（5 机×10min≈720 commit/天）；bm-c 本地 main 与 origin 分叉 231/41。
- 选型结论：任务租约抄 etcd lease+单调 revision（fencing）语义，不部署 etcd；合并队列无现成轮子，自研 ≤90 行；esbuild 不做缓存；Tier0 内容键复用 + Tier1 自托管 Turborepo；sccache 只给原生工具链；Buildbarn/Bazel 不适用；Nomad/Consul 是 BUSL、Ansible 是 GPL，均不采用。
- 协议档：`C:\Users\sjs20\Desktop\FluxGroup\cph4\fleet\FLEET-SYNC-v1.md`（§14 F0、§15 R4、§16 G3）。

## 五、调研纠偏（可直接用于实现）

- **密度**：三区并集 **14.949 km²**、整体 **239.6 栋/km²**（不是 205/17.5）；最密 2km² **514.5 栋/km²**（2.15× 整体，不是 ×6）；到 800 需 **+571 栋**（切地块）。数量核心在**北外滩南—外滩北**，陆家嘴 183.6 是高度核心/天际线锚。
- **高度/门面**：80.4% 高度是默认档；门牌覆盖率仅 15.6%，门面/100m 全城 0.11、核心 0.37（父报告 1.7 不可复现）；但 85% 建筑 12m 内临街（核心），街墙几何已存在，差距是“门/可进入物”。
- **GTA6**：30fps 是 CPU 取舍；资产流送本身吃 CPU → 我们单页全内存是主动减债；通缉 heat 必须绑“描述是否仍匹配”；“50m/8-12 人”是我方自定预算，需本地压测。
- **天际线**：预算粒度 1%、`L=(B/10)²`、100% 才是效率最优；税率 1–29%、默认 9%、抗议线 13–14%；现金 <−1 万触发 5 万 bailout。
- **L4D 导演**：强度标量→四态机（BuildUp/SustainPeak/PeakFade/Relax），peak 保持 3–5s、Relax 30–45s；强度源要换成城市压力；大事件免疫节拍器；系数均为自定值。
- **许可**：hyperfy GPL-3.0、citygen NOASSERTION、webaverse 无许可、threebox 归档 5 年——不进闭源链路；streets-gl 0 个 three 依赖，无法作为库引入；drei 对本项目零收益。

## 六、未决与下一步

- 等 CEO 定：视觉 A/B/C、上海换皮或重做、Unity 铸造厂。
- 可先做：F0 机队止血（心跳下 main/probe-caps/租约回收/保护面）、LOD 两档、屋顶规则。
- 记忆面提醒：本条写在 `D:\FluxGroup\.codely-cli\memory.md`，C 侧主仓 memory 未同步，C 会话看不到；跨工作区需在 C 侧重记或经 CEO 同意写 global。

## 七、G2 回灌（模块/契约工具，2026-11-27）

- **三件套 adopt**：`dependency-cruiser`（禁跨模块 import / 依赖环 / 死木，原生读 tsconfig 别名）+ `zod`（manifest/契约校验）+ `vitest`（projects 分 node/jsdom）。
- **avoid**：nx/turborepo/rush（monorepo 机器，单包无收益）、pact（要 broker+FFI，无消费方）、bitecs/miniplex/ecsy（ECS；ecsy 已归档）、biome 当边界工具（无按元素放行）。
- **生成式 registry 没有 drop-in**：Vite `import.meta.glob` 仅 dev、unplugin 虚拟模块只算机制；最小自研约 130 行（manifest.json → zod → 查重/导出名实存 → 按 layer/order 排序 → 写 `registry.generated.ts` + `--check`）。
- **真正的债在接线形状**：`registry.ts` 实测 **34 行**（不是 37）；`main.ts` **428 行 / 44 import / 38 次 build 调用**；registry 的 `build`/`update` 是**自由文本**（如 `"(dt,elapsed via messengers)"`），机器无法校验——这是边界/契约失守的根因。
- **改造三步**：①manifest zod schema（`entry` + `update.args` 枚举）→ `registry.generated.ts`；②`main.ts` 428→~120，按 registry 驱动 mount，ctx 注入 scene/camera/world/bus/frame；③闸门（depcruise 先 `--ignore-known` 建基线再逐条清零，挂 `check:arch`/`check:gen`）。
- 未解：playwright 加载 file:// 未验；37 vs 34 口径差；three.js 单测环境切分；esbuild IIFE 下 `import()` 的内联/树摇影响需一次构建实测。
