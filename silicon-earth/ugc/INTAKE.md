# silicon-earth/ugc · UGC 线接入说明（INTAKE）

> 来源：小钢炮（BIGMONEY）UGC 产线。首次接入 2026-12-04（集成席，CEO 令「尽早把他们做的合理接入总工程」）；
> 同一日按 CEO 令「把仓库的 UGC 分支拉到本地来，管理好目录」做了**全量对齐 + 目录治理**（见 §一/§三）。
> **所有权**：本目录本体归 小钢炮 UGC 线；集成席只做「拉取 → 校验 → 落库」，不改内容。日常瞭望走 `python tools/intake_watch.py`。

## 一 上游分支与本地形态（2026-12-04 对齐后）

| 分支 | HEAD | 日期 | 关系 | 本地处置 |
|---|---|---|---|---|
| `codex/ugc-import` | `6265dc18a` | 12-04 12:46 | **最新超集**（含 v2 全部 + 16 套件 8 通道渲染 146 文件） | 其 `silicon-earth/world/ugc/` 覆盖本目录本体 |
| `codex/ugc-import-v2` | `6c8aa424e` | 12-03 20:33 | `ugc-import` 的祖先（M53 块契约 / 13 层 / 单位表） | 已被上者包含；保留跟踪分支备查，不再单独落库 |
| `codex/ugc-a1-hd` | `12132c84f` | 12-03 17:06 | 4K 档载荷（12m / 96px/m / PPU192；tile 1152px、atlas 3456px） | 落到 `modules/m-a1-tile/data/voxel/tile12m-hd/`（19 件，独立目录） |

三个分支都已在本地建跟踪分支（`git branch --track codex/ugc-import origin/codex/ugc-import` 等）。
**不做 git merge**：上游树根是 `world/`、`world-public/`、`research/`，与本仓路径体系不同，合并只会把另一套根目录糊进来；一律按路径覆盖。

### 目录地图（谁放在哪，为什么）

| 位置 | 内容 | 规矩 |
|---|---|---|
| `silicon-earth/ugc/`（本体） | 上游 `silicon-earth/world/ugc/` 的完整镜像：`assets/ contracts/ test/ tools/ tuanjie/ work/ rules/ cli/ demo/ examples/ gen/ tmp/` + 根级 schema/工具脚本 | 上游说了算；集成席只覆盖不改写 |
| `silicon-earth/ugc/INTAKE.md`（本页） | 集成席判断与同步配方 | **本目录唯一的本地文件**，同步时不被覆盖 |
| `silicon-earth/ugc/upstream/` | 不落产线的参考件：`world-subsidiaries/cph4/docs/`（6 篇世界层文档）、`research-silicon-city/`（20 篇调研）、`world-public/city-plots.json`、`BRANCH-README.md` + 索引 `README.md` | 只读参考，不作正典，不从这里 import |
| `modules/m-a1-tile/data/voxel/tile12m/` | 384px @ 32px/m 基线（19 件） | 装配基线（`SILICON-EARTH-ALIGNMENT-v1`） |
| `modules/m-a1-tile/data/voxel/tile12m-hd/` | 1152px @ 96px/m 4K 变体（19 件，含 `SPEC-4K.json`/`atlas.json`） | **独立载荷**：近景/UI/出图用，不参与 12m 拼接装配 |

## 二 集成席判断（D21，2026-12-04）——不是照单全收
- **采纳**：地块工坊（编辑器/规则引擎/测试）、块契约 `flux.block/1`（引擎最小贴片单元）、12m 体素 tile、4K 变体载荷、"体素草模→固定机位多通道→AI 上皮"的资产管线技术、创作需求对接（世界告诉创作者缺什么，T23）。
- **不采纳为产品方向**：其北极星的"3A 高清、世界会呼吸（实时重打光/天气/风）、每栋楼可打碎、真 3D 碎块"——与 D12（固定俯视 2D 预烘焙、不引第二渲染栈）和 CEO 美术定案（疯狂动物城质感，不是写实 3A）冲突；归入"资产研发实验"，不进首发范围。
- **过期对接**：`INTEGRATION-SILICON-WORLD-v1.md` 仍指向已退役的 FluxVerse/CityWeb 与 subsidiaries/gaming/subsidiaries/quant/media 分区，以 `SILICON-EARTH-ALIGNMENT-v1.md` 与本页为准。

## 三 同步配方（集成席，2026-12-04 实测：45/45 全过）

```bat
git fetch origin
python tools\intake_watch.py                     :: 先看远端有没有新提交；没有就别动

:: 1 落 tar（禁 PowerShell 管道传二进制）
git archive --format=tar -o %TEMP%\ugc.tar origin/codex/ugc-import silicon-earth/world/ugc
if exist %TEMP%\ugc-x rmdir /s /q %TEMP%\ugc-x
mkdir %TEMP%\ugc-x && tar -x -f %TEMP%\ugc.tar -C %TEMP%\ugc-x
:: 2 覆盖落库（/E 只覆盖与新增，不删本地独有文件——INTAKE.md 因此得以保留）
robocopy %TEMP%\ugc-x\world\ugc silicon-earth\ugc /E
:: 3 验收门：45 个用例全过才算接入成功
cd silicon-earth\ugc && node test\run-tests.mjs
```

- 4K 载荷单独同步：`git archive ... origin/codex/ugc-a1-hd` → 覆盖 `modules/m-a1-tile/data/voxel/tile12m-hd/`（同样 19 件、同目录名，勿改名）。
- 参考件同步：`world/*.md` → `ugc/upstream/world-subsidiaries/cph4/docs/`；`research/silicon-city/` → `ugc/upstream/research-silicon-city/`；`README.md` → `ugc/upstream/BRANCH-README.md`。
- 落库后跑一次 `python tools/world_ops.py validate`（含 `ugc_package_check`），再提交。

### 重复文件规矩（2026-12-04 清点结果）
- 根级 `block.schema.json / plot.schema.json / world.layers.json / world.units.json / validate-plot.mjs / m42-*.mjs` **上游也有同名同位置**，同步后内容即上游版本，不再另存副本（避免"同一份契约两个版本各自漂移"）。
- 本地独有的只有 `INTAKE.md`；`upstream/` 下三份为参考件、不改名、不与本体同名。

## 四 契约映射（待双方定稿）
- `flux.block/1`（块）= 引擎可消费的最小贴片单元 → 对应 `ugc-package.schema.json` 里 `entry` 指向的资产；一个 UGC 包可含多块。
- 地块工坊导出的 plot → 走 `ugc_package_check`（包清单）+ 沙箱证据，再由世界权威采用（D18）。
- 事件协议（GATE_PASS/DEPLOY/LINE_OPEN/COMMIT）→ 映射到世界事件 `adopt`（随 B27）；不新增事件族。

## 五 未接入（按 D17 节律排队）
着色器清单（Flux/SpriteRelight 等 9 个）→ 表现链 S4/S5；plot.schema/rules → m-f1-contracts 契约评审；区域生成器 → m-a3-scene。
`tuanjie/`（149 文件，上游自己的团结工程 FluxStreet）→ 与地基工程 `modules/m-a4-engine/project` 是两套工程，**不合并**；只作地块工坊的渲染实验参照，等 B27 第二步（Addressables）时再定是否吸收其 Relight 脚本。
