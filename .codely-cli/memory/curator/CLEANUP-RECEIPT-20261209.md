# 记忆面清理回执 · 2026-12-09

执令：CEO「全面理解现在的情况，梳理已有记忆，清理错误和过时的」
执席：memory-curator（会话接令手动执行，4h 闸与日班已停）

---

## 一、结果（全部为磁盘实测值）

1. 项目 `memory.md`：281,755 → **273,334** 字节（-8,421）；381 → **373** 行；298 → **289** 条
2. 项目 `CODELY.md`：40,460 → **33,635** 字节（-6,825）；128 → **59** 行（过期主题索引块 70 行 → 2 行指针）
3. 全局 `CODELY.md` / 全局 `memory.md`：**未改动**（两处失效指针待 CEO 授权）
4. L2 topics：项目 97 → **100** 份；`_INDEX.md` 覆盖 **100%**（`nowhere=0` / `proj_not_indexed=0` / `glob_not_indexed=0`）
5. 归档 **3** 件（删除走「快照 + 归档」双通道，非清除）
6. 快照 **7** 件，全程可回滚

---

## 二、删除明细（12 条）

1. **仅存档后删除 3 条**（结论已失效，全文留在 topics）
2. **错误注入机制 1 条**（「平台每会话自动注入 memory.md 前 11–16KB」——实测 memory.md 根本不进注入）
3. **玻璃 GUI 8 条**（证据目录 `build\qa\glass` 已整目录删除；设计正身仍在 `GimmeAll/docs/architecture/`，故改为归档全文 + 留一条指针，未整条抹除）

条数核验：298 - 12（删）+ 2（插入）+ 1（并发会话新增）= **289** ✓
行数核验：381 - 12 + 2 + 1 + 1（并发带入空行）= **373** ✓

---

## 三、改写明细（28 处）

1. **PV 现行正本**（L9 整行重写）：`PV-MASTER-PLAN-v2` → `v3`、`STORYBOARD-PV-v2` → `v3`；v2 的 §〇 质量口径与 §四 铁律仍有效，单独标明
2. **额度口径勘正**：「每日 100 任务·零点重置」→ 账户级 80,000 积分/滚动 24h，非零点重置（12-09 实测撞满后次日 00:05 仍未恢复）
3. **夜班死机制**：`DuduPV-Produce` 计划任务实测已不存在（12-07 删 125 个任务时一并删除）
4. **modules 路径前缀 14 处**：`modules/` → `engine/SiliconEarth/modules/`
5. **错盘符 2 处**：`G:\Tools\pv\...` → 工程根下 D 盘绝对路径（现 G 盘符残留 **0** 处）
6. **资产位置 4 处**：COZY → `Assets/ThirdParty/VFX/COZY`、SW2 → `Assets/ThirdParty/Water/StylizedWater2`；MK-Toon → `engine/Assets/_Reference/MK-Toon/...`
7. **fleet 失效指针 2 处**：`AUTOMATION-MAX-v1.md` / `CEO-DEMAND-BOARD.md` 标注「已不在盘」
8. **索引块**：proj-CODELY 70 行过期主题清单 → 2 行指针指向 `_INDEX.md`（省约 6KB 注入成本）
9. **记忆面现状条目**：由瞬时计数改为量级表述 + 指向审计脚本（见判例 1）

---

## 四、本轮新判例（此前未入册）

1. **记忆面禁止记瞬时计数**：多会话并发写入下，「288 条」写进去 10 秒后就被并发 append 推翻成 289。正法=只写量级（约 270KB/近 290 条），精确值交给 `pointer-audit-20261209.py` 现场算。
2. **后检锚点必须用长前缀**：同一时间戳可对应多条（`[2026-12-04 11:51:28]` 两条）。短锚点做 `gone` 判据会撞到保留条目，造成假红。锚点宽度取到「prepatch 内唯一」为止（本例 width=60）。
3. **切行只用 `split("\n")`，禁用 `splitlines`**：后者会在 `\u2028` / `\x0c` / `\x85` 处额外断行，与 dump 行号错位并破坏往返字节。
4. **`.codely-cli` 被 `.gitignore` 忽略**：`search_file_content` / `glob` 对该目录静默返回空结果，**不代表文件不存在**。核验 memory.md 结构必须用 `read_file` 或 Python。
5. **PowerShell `Select-String` 对反斜杠路径零命中**：排查路径指针必须用 Python 兜底，不能凭它的空结果下结论。
6. **并发写检测法**：比对复核与落盘之间的行号漂移 + 快照 delta。本轮靠此发现另一会话 11:24:23 写入的条目，并确认补丁未覆盖丢失（写入前快照已含该条，delta=+19 字节恰为 4 处替换净增）。
7. **新增 topic 后必须重跑索引**：并发会话新增 `silicon-full-district-shoot-20261209.md` 导致审计报 `proj_not_indexed=1`，重跑 `gen-topic-index.py` 后归零。已写成铁律 ④。

---

## 五、归档与快照

**归档（topics/）**
- `xidudu-gui-glass-lessons.md` 9,856 B — 玻璃 GUI 八条全文
- `mac-startup-whitelist-retired-20261111.md` 1,214 B — Mac 自启白名单（已退役）
- `silicon-voxel-3a-direction-20261207.md` 11,564 B — 追加「禁 LOD」归档

**快照（`D:\FluxGroup-store\backups\memory-snapshot-20261209\`）**
- `prepatch-memory.md` 281,755 · `prepatch-CODELY.md` 40,460
- `proj-memory.md` · `proj-CODELY.md` · `glob-CODELY.md` 9,494 · `glob-memory.md` 19,650
- `postpatch2-memory.md` 273,069 · `prepatch3-memory.md` 273,088

---

## 六、补丁与回执（可复算）

- `patch-20261209.py` — 39 操作（del/sub/repl/ins 四原语，fail-closed）· 回执 `patch-receipt-20261209.txt`
- `patch2-20261209.py` — 4 处数字修正 · 回执 `patch2-receipt-20261209.txt`（后检 EXIT=0）
- `patch3-20261209.py` — 瞬时计数改量级 · 回执 `patch3-receipt-20261209.txt`（后检 EXIT=0）
- `postcheck-20261209.py` — 独立只读复核
- `pointer-audit-20261209.py` — 四文件指针审计 → `pointer-audit-20261209.json`
- `gen-topic-index.py` — `_INDEX.md` 生成器（proj=100 glob=35）

---

## 七、待 CEO 裁决

1. **全局面两处失效指针**（global 范围写入须先确认，本次未动）
   - 全局 `CODELY.md` L4 / L42 → 指向不存在的 `D:\FluxGroup-store\backups\memory-retired-20261203\`
   - 全局 `memory.md` L8 → 指向不存在的 `C:\Users\sjs20\Desktop\FluxGroup\.codely-cli\memory\topics\mem-20261120-pipeline-change-discipline.md`
2. **29 份未入库 topic 是否 `git add`**（git 跟踪 71 / 磁盘 100）
3. **proj-memory 仍 266.9KB / 289 条**（L1 预算 ≤40KB / ≤60 条），本轮只清理未瘦身——是否启动瘦身

---

## 八、未处置项（须说明）

- `ptr_missing=163`（proj-memory）/ 18（proj-CODELY）含相对路径、python 模块名、运行时产物等已知噪声，本轮未逐条定性
- 全局面 2 处失效指针（见上）
- `Tools/memory-budget-gate.py` 在盘但无人调度（12-07 删 125 个计划任务后停摆）——**同日已恢复，见第二部分**

---

# 第二部分：瘦身 + 闸恢复（CEO 授权「压 23 条超长摘要 / 合并同题多版 / 先定口径 / 恢复闸调度」）

## 九、瘦身结果

1. 项目 `memory.md`：273,738 → **243,938** 字节（再省 29,800）；367 行；**282** 条
2. 全程累计：281,755 → 243,938 字节（**-37,817，-13.4%**）；381 → 366 行；298 → 282 条
3. 超长条目（>1500B）：23 → **2**
4. 失效指针 `ptr_missing`：163 → **133**

## 十、三把刀分别砍了多少

1. **同题合并（patch5，省 18,159B）**
   - PV 判例库 4→1（L41/L162/L169/L170 全指向 `pv-master-ref-drift-20261207.md`）
   - PBR/卡通地表 6→2（工艺 4→1、判据假绿 2→1）
   - 删 7 条（全文归档）、重写 3 条为摘要（1083/865/992B）
2. **摘要化（patch6，省 11,641B）**
   - 11 条硅基世界线执行态：保留判例与指针，去掉交付清单与过程数字
   - 19,966 → 8,325 字节，单条均在 904B 内
3. **口径修正（patch4）**
   - 改正「memory.md 超 L1 预算 6 倍」的误用；记入 `move=0` 与「压摘要只省 17KB」判据

## 十一、归档（删除必先归档，全程 18 条全文）

- `topics/memory-slim-archive-20261209.md` — patch5 删的 7 条 + patch6 摘要前的 11 条原文（带锚点与字节数注释）
- `topics/memory-md-governance-20261209.md` — 新立的 memory.md 治理口径 v1
- `topics/silicon-earth-exec-archive-20261209.md` — patch6 指针指向（硅基世界线执行态）

## 十二、闸恢复

1. 任务 `HQ-MemoryBudgetGate` 已注册（`Tools/task-register.ps1`，every:240m），点火成功 `fire result=0 (deployed)`
2. 闸实跑结论：`GATE-OK within budget`——全局 CODELY.md 9.1KB/31 条、L1 仓根 32.8KB/44 条，**两者都已在预算内**
3. **降级告警**：`S4U denied (unelevated UAC) → registered InteractiveToken`。隐藏链保证登录时零闪窗，但**注销即死**，违反 S4U 铁律
4. 脚本已自动 QUEUED 到 `Tools/task-s4u-backlog.md`，**需在管理员会话重注册才能拿到 S4U**

## 十三、已知例外与未尽项

1. **L9（PV 接管导航指针，1691B）与 L85（引擎主责定位，1754B）刻意保留原长**——两者是导航条目，压缩会降低可用性；各超阈值 191/254 字节
2. 距 200KB 软上限还差 38KB——剩余 282 条多为 30 天内新增的现行状态记录，不属「同题多版」也不属「执行态」，按口径不砍
3. 闸只治 CODELY.md，**不治 memory.md**——memory.md 的治理靠会话接令手动跑，已写进口径文件第四节
4. `ptr_missing=133` 含相对路径、python 模块名、运行时产物等已知噪声，本轮未逐条定性
