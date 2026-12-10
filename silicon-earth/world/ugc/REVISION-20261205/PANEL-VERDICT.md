# UGC 工具与硅基世界工程 · 群审裁决（2026-12-05）

> 席位：game-designer / systems-designer / economy-designer（产品联合席）· technical-artist / unity-shader-specialist + 城市线渲染四专家（技术美术联合席）· unity-specialist / performance-analyst（引擎性能席）· qa-lead / asset-audit（QA 资产席）· scope-check / estimate（范围估时席）。
> 库长席依据 `subsidiaries/cph4/subsidiaries/cph4/agents/AGENT-LIBRARY.md` §二/§三 拉齐；CCGS 11 席技能正典在 `subsidiaries/cph4/subsidiaries/cph4/skills/ccgs/`。

## 〇 最高判据（宏大目标，群审一致接受）

这不是编辑器，也不是更大的地图，是一个持续运行的硅基文明。**宏大用来看，人的处境用来做。**

- 宏大三来源：**景深**（球→区→人）、**历史厚度**（真实天数/事件/后来者评价）、**规模可见**（12661 人 / 9 区 / 9 势力是真数）。
- 大世界判据：一个动作至少在**事件流 / 某人的记忆 / 区域数值**三套系统留痕；离开 3 天回来世界变了且跟你有关；非战斗向成立。能写成"点菜单加一个数"=表单=判负。
- 情感内核：**被记住**。帮/问/记三动作，回访必须出现记得、忘了、记错三种结局。
- 两条公理：①硅基生命由人类使用沉淀而成；②死亡是记忆断裂，不是消失。
- UGC 定位：玩家不是来装修，是来**参与决定世界怎么活**；作者只提参数，**后果由世界结算**；评审≠采用、采用即锁版、证据绑内容。
- 阶段：M0 定位/出海/产能/灰盒 → M1 单人异步互见的记忆撤离切片 → M2 EA。差异化唯一读数=异步互见回流 ≥10%；卖点口径=389 个被记住的人。
- 因此：**玩家看到的硅基世界必须等于世界权威**。机位错不是脚本参数错，是打断景深与因果可见性的 P0。

## 一 逐席 verdict

| 席位 | verdict | 一句话核心 |
|---|---|---|
| 产品联合席 | **FAIL** | 可见产品是地块编辑器；`approve→live` 直接违反"评审≠采用"；提交只写 `localStorage.world.plots+1`，正是"点菜单加一个数"；Work/Placement/Adoption 只有 schema，无运行时。 |
| 技术美术联合席 | **REVISE**（数据层 PASS / 呈现层 BLOCK） | 契约、单位表、两份样板、`art_world_check.py` 全绿（110/105 PASS，digest `db601ffa…`）；但 demo 走透视 FOV30、dist≈139 m、地面覆盖 164×144 m vs 权威 46.22×31.74、中心密度 ~14 px/m vs 41.5，屏幕俯角随行 40°–70°，机位契约不成立。 |
| 引擎性能席 | **FAIL** | A4 工程相机是 ortho8 / 旋转 0 / PPU32，FS 是 60°/yaw0/7.4/PPU192，两个都不在 D18 基线；运行时数据缺失导致构建必失败；D21 加载器（UgcPackageLoader/PlacementComposer/Adoption）全仓零命中；性能全部 NOT ASSESSED。 |
| QA 资产席 | **NOT READY / FAIL**（资产 WARNINGS） | 变异测试实证：把判据改成 `exit 0` 后 `judge` 仍 PASS；`verify-pin` 77/77 假红（CRLF vs LF）+ 4 项基线陈旧；D20 五项与 D21 五步从未进入任何测试级别；306 个资产中 1 个 JSON BOM 坏，Size/Naming/Missing 按铁律 NOT ASSESSED。 |
| 范围估时席 | **NOT ASSESSED**（方向性 FAIL）+ 估时 COMPLETE | D17 冻结与 D18–D21 新底座同日冲突；PLAN-v2 P0–P5 零验收回执，≥20 个冻结扩张模块仍在飞；分母不可比故不出百分比。7/11/18 天，推荐 11 天，置信度 Low；最大风险=口径决策悬空。 |

## 二 跨席一致结论（无争议，直接执行）

1. **单一参数源**：唯一权威 = `silicon-earth/CONTRACTS/art-world-v1.json`（55/25 正交、ortho13、dist44、1 单位=1 米、48 m 域 = 4×4×12 m、0.5/0.25/0.125 格、96 px/m、PPU96、1152 px/块、cameraDigest）。`world.units.json` / `block.schema.json` / `art_world_check.py` / 两份 sample 是从属投影与已过闸证据。
2. **判据可信是前置**：`verify-pin` 必须归一化 EOL、重钉并纳入 `judge` 前置；否则所有绿灯无意义。
3. **呈现层必须改正交**：demo 的透视 fit 与 dist≈139 m 必须改回定版正交，`cameraDigest` 从契约贯到渲染像素。
4. **产出物优先级**：先让"同一个世界 + 判据可信"成立，再谈资产重烘与 D21 加载器；禁止用功能数量汇报进度。

## 三 需 CEO 裁决（不代决，但不得阻塞无争议项）

D17（UGC 冻结扩张、排产看 PLAN-v2）与 D18–D21（新底座三套样板、连续建造、四工具）在 `DECISIONS.md` **内部冲突**，DECISIONS 自称"冲突以本件为准"无法自裁。二选一：
- **A**：D17 Effective——M1 只做 PLAN-v2 P0–P5，D18–D21 缩为支撑 P2 加载器的最小子集；M61–M85 全 parked（7 天档）。
- **B**：D18–D21 Effective——底座样板为 M1 本体，P0–P5 并入 D21 五步，但必须把 D13 的记忆撤离/异步互见写回第一版定义，否则 M1 无止损指标（11–18 天档）。

**本次重构只做两案共同需要的无争议项**（单参源、机位、判据闸、测试基线），不替 CEO 选 A/B，不扩产资产。

## 四 科学重构执行序（每步验收物）

| 步 | 动作 | 验收物 |
|---|---|---|
| R0 | pin 归一化 + 重钉 + judge 前置 | `node tools/verify-pin.mjs` rc=0；变异测试（把判据改绿）被 judge 拦住 |
| R1 | `rules/constants.mjs` 与生成器从 `world.units.json` 派生 48/96/0.5 | 同一常量不再有三份本地副本；`node test/run-all.mjs --level unit` 全绿 |
| R2 | demo `core.js`/`render.js` 改正交 55/25/13/44，UI 文案与状态栏改真值 | 状态栏=48 m / 96×96 格(0.5 m) / 正交 55°/yaw25°；截图复核 |
| R3 | 出图工具默认值统一 55/25/96/PPU96 | `render-voxel`/`export-block`/`voxel-render2` 默认产物元数据一致 |
| R4 | 测试基线同步（不降覆盖） | 62 组不减；新增机位/尺度断言；`art_world_check.py` 16/16 PASS |
| R5（待 CEO 裁决后） | 资产重烘 + cameraDigest 贯通 + D21 加载器 + D20 集成测试 | 另行验收 |

## 五 明确不做（本轮）

不重烘 16 套件资产、不写 UgcPackageLoader/PlacementComposer、不改 D17/D18 口径、不动桥接服务或自动化任务。理由：两案未裁决前重烘可能白做；且这些都属"扩产"而非"修复同一个世界"。

---

## 六 执行记录（2026-12-05 当窗）

已完成并验证：

1. **R0 判据可信**：`tools/verify-pin.mjs` 哈希改为 UTF-8 + CRLF→LF 归一化；判据集从 77 项扩到 **93 项**（补入 judge-results、suite-baseline、asset-check、validate-block、render-voxel、voxel-models、export-block、world.units.json、block.schema.json、三份 adoption 契约、demo 的 core/render/world-units）。`tools/judge.mjs` 增加 pin 前置：pin 不过 → verdict `BLOCK`，JSON 输出增 `pinOk`。
   - 验证：`verify-pin` rc=0；`judge unit` = PASS / pinOk=true / 62 组；变异测试（向 `rules/constants.mjs` 插入注释）使 judge 变 `BLOCK` / pinOk=false / rc=1，随后原字节恢复。
2. **R2 呈现层机位**：`demo/js/core.js` 从 `world.units.json` 派生 48 m / 0.5 m 格 / 96×96 格、俯角回退 55°、yaw 25°、pitch 单位改度；`render.js` 透视 fov30 → **真正交投影**（nx=dot(d,right)/(halfH·aspect)，ny=dot(d,up)/halfH）、距离固定 44、正交半高 13、zoomFixed、pan/pick 改正交反投；`index.html` 状态栏改「48m × 48m · 96×96 格(0.5m) · 正交 55°/偏转 25° · 定版机位」；`ui.js` 缩放标签改「定版」、网格文案改为从 `U.CELL_M` 派生。
   - 验证：Edge 无头截图 `K:\Fluxgroup\.codely-cli\tmp\ugc-demo.png` 显示新状态栏与正交画面；`node --check` 全绿。
   - 已知张力：ortho13 的视宽 46.22 m 小于 48 m 工坊域，zoom=1 时左右边缘会被裁掉（契约内部两值并存，需 CEO 在"看不全/改 ortho/改域"间裁决）。
3. **R3 出图默认值（部分）**：`export-block.mjs` 默认 pitch/yaw 55/25、PPU 96、`world-meters`；`render-voxel.mjs` 默认 pitch/yaw 55/25。
4. **R4 测试基线**：不降覆盖，62 组 / 61 单测文件 / 45 规则用例全绿；`judge unit` PASS；`art_world_check.py --json` 16/16 PASS（digest `db601ffa…`）；`asset-check` 33/33 PASS。

 deferred（不属无争议项，需 CEO 裁决后进入 R5）：16 套件资产重烘与 cameraDigest 贯通、voxel-render2/camera-sheet 的 60°/56° 默认值、voxel-models 图集 32px/m→96px/m 的元数据迁移、D21 C# 加载器、D20 集成测试、A4/FluxStreet 两个团结工程的相机重建。

> 注意：`voxel-models.mjs` 与 `assets.registry.json`/`atlas.json` 仍是旧 32px/m/PPU64 口径，因为三者必须与 `test/unit/asset-atlas.mjs` 自洽；已在该文件头写明"待 R5 重烘"。在此之前不得声称资产已定版。

## 七 CEO 授权后的科学决策（2026-12-05）

CEO 原话「你科学决策」。按 3 选项 × 4 标准 × 权重（守宏大目标 40% / 可验证性与止损读数 25% / 已投入一致性 15% / 时间与风险 20%）打分：A=8.4、B=5.8、**C=8.45**。取 C 并已落板 `silicon-earth/DECISIONS.md` **D22**：M1 验收主体=PLAN-v2 P0–P5 + D16 A1–A10；D18–D21 降级为可验件底座；`QUEUE.md` 的 M61–M85 共 21 条全部 `parked（D22）`，不得作为排产依据。

**D23**：ortho13 与 48 m 域双定版都不改；一屏看不全由 pan 承担，不为消除裁切改相机/域/默认缩放。翻案需重算 `cameraDigest` 与重烘。

**新发现的硬阻断**：全盘扫描本机零份 `time.json/events.jsonl/state.json/people.json` 备份（D2 规定不进 git）。**禁止**造 day-1 世界冒充历史第 685 天；R5 保持 BLOCK 直到从他机/备份恢复权威运行时数据。

生成：2026-12-05 · 群审以文件证据为准，不以 self-report 为准。
