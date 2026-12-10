## Codely Structured Memories

# FLUX 集团 · 常设记忆 L0（2026-12-09 重构）

> 本页=每次会话注入的跨域常设事实，**预算 ≤12KB**。细节不在这里：
> 规则唯一入口 `subsidiaries/cph4/fleet/RULES.md` · 结构总图 `REPO-MAP.md` · 条线归口 `subsidiaries/cph4/fleet/LINES-v1.json`
> · 文件政策 `subsidiaries/cph4/fleet/FILE-MANAGEMENT-v1.md` · 记忆索引 `.codely-cli/memory.md`（L1）→ `memory/topics/`（L2）。
> 旧版（39KB）已归档：`memory/topics/codely-root-archive-20261209.md`。

### 一、组织（CEO 2026-12-09 定，两条线）

1. **硅基宇宙** = `silicon-earth`
   - `engine/` 团结 2022.3.62t19 + URP，世界本体
   - `world/` UGC 内容侧（12-09 由顶层迁入，1460 文件）
   - 硅基居民智能体 = `silicon-earth/life/`（BigLife 独立仓）
2. **子公司条线**
   - 金融 `subsidiaries/quant/`（BigMoney 独立仓）
   - 自媒体 `subsidiaries/media/` + `subsidiaries/media/cangku/`
   - 游戏 `subsidiaries/gaming/`（MiniGame · 吸嘟嘟车机）
   - CPH4 实验室 `subsidiaries/cph4/`（六面：AI 引擎与本地模型 / 服务器端与城市运行 / 研究部门 / 生产管线与 SOP / 角色与动作自动化 / 程序化工具赋能；知识资产=雷达·技能库·专家库）
   - 章程：`subsidiaries/cph4/LAB-CHARTER.md`

### 二、仓库事实（2026-12-09 实测）

- 顶层 **只有 2 个目录**（CEO 2026-12-09 令）：`silicon-earth/`（线 A 硅基世界）、`subsidiaries/`（线 B 子公司）+ 9 个根文件；隐藏 `.codely-cli/` 是 AI 状态
- 仓内本地面已移出仓：`D:\FluxGroup-store\local\{_attic,_data,build}`；`media/` 大件与 `silicon-earth/engine/.codely-cli` 仍仓内本地
- 独立 git 子仓 5：`subsidiaries/compute/BigCompute` `subsidiaries/domain/BigDomain` `silicon-earth/life/BigLife` `subsidiaries/quant/bigmoney` `subsidiaries/gaming/work/GimmeAll`（远端 `BigGame`）
- 子公司目录统一五槽位：`docs / work / out / tools / state`（`subsidiaries/cph4/fleet/SUBSIDIARY-DIRS-v1.md`；机检 `subsidiaries/cph4/tools/fleet/subsidiary_dirs.py`）
- 文档里的「已删除/已完成」必须能被 `git ls-files` 或磁盘复算，否则视为幻觉

### 三、并行与门禁

- 三层并行：**模块**（`plan_check.py`，写集不相交）→ **切片**（`silicon-earth/tools/slices.py`，一片一 owner）→ **任务**（TASKS.json，2h 租约）
- 物理限制：团结工程单实例（engine 只许一台机器）· 世界推进 `engine/settle/derive` 单机串行 · 一分支一推送者
- git 门禁：`subsidiaries/cph4/tools/hooks/pre-commit`（体积 >20MB 拦 / 冲突标记 / Windows 非法路径 / `_attic·_data` / 顶层白名单）+ `pre-push`（TREE-SHRINK）
- 合并六门：plan_check / slices --check / world_ops validate / ready / lanes --check / deliver 退出码 0

### 四、CEO 常设要求（仍然有效）

1. **全自动化**：能由判例/台账推导的直接执行，不把决定推回 CEO；只在机制真空或不可逆高危时请示。
2. **汇报形式**：编号列表、短句、先结论后证据；禁 bm-a/bm-b 机位代号，用机器名。
3. **交付地址**：完整绝对路径（`file:///` 可点击 + 纯路径各一行）。
4. **静默**：不弹窗、不 spawn 控制台子进程。
5. **红线**：不对外承诺、不自行花钱、不杀别人进程、不伪造绿色（回执必须带退出码与产物）。
6. **大文件**：>95MB 禁入 git；单件 >20MB 拦；媒体产物留本地走绝对路径。
7. **一次点状指令 = 交回一整个面**：先列该领域清单（≥8 项），再改，再入册。

### 五、当前在产与未决

- 在产：`silicon-earth` 3D 管线（URP）+ CPH4 实验室六面
- 未决三项：①三处 UGC（silicon-earth/ugc 979 / engine 内 972 其中 34 件已分叉 / silicon-earth/world 1460）定正身；②本地 `.git` 8.44GB 瘦身需重写历史，等拍板；③子仓巡检 1 错（GimmeAll 伪远程）4 警（未推送/落后）
