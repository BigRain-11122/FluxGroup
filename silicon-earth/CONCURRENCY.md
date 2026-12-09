# 多机并行规划 v1（2026-12-09）

> 目标：机队不同机器**同时**干活而互不踩脚。
> 机器判据：`tools/plan_check.py`（模块级）、`tools/slices.py --check`（切片级）、`tools/lanes.py --check`（分支级）。

---

## 一、先认三条物理限制（不认就会白撞）

1. **团结工程是单实例**：`engine/` 同一时刻只能有一台机器打开（batchmode 撞锁直接死，实锚 2026-12-09 外部工程锁）。
   → 所以"多机同时改 engine"做不到，也不该做。engine 的并行只能靠**切片产出**（资产/场景/脚本），不能靠多开编辑器。
2. **世界推进必须单机串行**：`engine.py` / `settle.py` / `derive` 会写同一天、同一事件号。
   → 同一时刻只许一个推进者；其他机器只读产物。
3. **一个 git 分支只有一个推送者**。别人已推的历史不 rebase。

---

## 二、三层并行单位

| 层 | 单位 | 边界由谁定义 | 机检 |
|---|---|---|---|
| 模块 | 一个 `modules/<id>/` | `module.json` → `writes` | `plan_check.py`（写集相交=红） |
| 切片 | 模块内一片 `slices[].paths` | `module.json` → `slices` | `slices.py --check`（片间重叠/越界/漏覆盖=红） |
| 任务 | 一张卡 + 2h 租约 | `TASKS.json` → `claimed_by/lease_until/slice` | `world_ops.py claim`（同片抢占=红） |

**并行度公式**：可同时开工的机器数 = Σ 各在飞模块的切片数；上限 = 在飞模块 ≤4、每模块切片 ≤4。
没有切片的模块 = 整模块独占，一台机器。

---

## 三、机器分工（按能力，不按资历）

| 机器 | 适合干什么 | 硬边界 |
|---|---|---|
| 传家宝（16G 显卡） | engine 渲染 / 烘焙 / 截图；m-a2 / m-a3 / m-a4 | **engine 锁唯一持有者**，别机不得开第二实例 |
| 公司生产力机 | 模块代码 + 测试（m-p1 / m-w2 / m-w3 切片） | 不长时间占 engine |
| 小钢炮（8G） | 数据 / 结算 / 回测类切片 | 不做大烘焙 |
| MacBook | 契约 / 平台 / 验收（m-f1 / m-f2 / m-f4 / m-f5）+ 合并 | 不开 engine |
| 算力大脑 | 批量文本（居民台词、翻译词表） | 不直接写 git 业务路径，产物交 owner |

---

## 四、开工五步（照抄，不要自创顺序）

```bash
cd D:\FluxGroup\silicon-earth
python tools/ready.py                     # 1 环境/契约/数据就绪
python tools/slices.py --check            # 2 切片边界自洽（新加切片必跑）
python tools/plan_check.py                # 3 模块写集不相交、在飞不超
python tools/world_ops.py claim <Txx> agent-<名字>   # 4 领活；任务里写 "slice": "<片名>"
python tools/agent_ops.py status agent-<名字>        # 5 我该读什么、只许写哪里
```

**任务里没有 `slice` 字段 = 申请整模块独占**，同模块别的机器会被挡；
**两个任务切片不同 = 放行**，这是 2026-12-09 新增的唯一并行口子（`world_ops._same_module_conflict`）。

---

## 五、分支

- 命名：`feat/<车道>-<模块>-<切片>-<主题>`，例：`feat/a-w2-clock-data-八拍一日`。
- 一台机器一条在飞分支；切完片就提，不攒。
- 合并只由总控 `--no-ff`，合并后 main 上再跑一遍六闸。

---

## 六、合并门（六条全绿才许合）

```bash
python tools/plan_check.py
python tools/slices.py --check
python tools/world_ops.py validate
python tools/ready.py
python tools/lanes.py --check
python tools/deliver.py <Txx> agent-<名字>      # 退出码 0
```

贴输出不算；退出码才算。

---

## 七、冲突处置

| 情况 | 处置 |
|---|---|
| 两个切片路径重叠 | 拆片（改 module.json），不要"这次先这样" |
| 同一切片两人要写 | 后到者换片或等租约过期，不许 `takeover` 抢 |
| 切片边界不够用 | 提总控改 module.json，不在代码里绕 |
| 契约不够用 | 提总控，**不许自己扩字段**（CONTRACTS 冻结窗口） |
| 分支分叉 | 不 rebase 别人已推历史，找总控合 |
| engine 被占 | 让路；改做自己模块的 data/docs 切片，别杀进程 |

---

## 八、反模式

多机同时开 engine 实例 · 同切片两人写 · 切片重叠还硬上 · 不写 slice 就开工 ·
在飞超 4 个模块 · 自己扩契约 · 为变绿改验收标准 · 贴输出当交付。

---

## 九、现状与下一步

已定义切片的模块（2026-12-09）：

| 模块 | 切片 | 可并行机器数 |
|---|---|---|
| `m-p1-resident` | data / code / docs | 3 |
| `m-w2-clock` | engine / data / tests / docs | 4 |

其余模块暂按整模块独占。建议下一批补切片：`m-a4-engine`（按 Assets/Scenes/Editor 分）、
`m-w3-settle`（代码/数据/测试）、`m-f2-service`（API/导出/测试）。

**引擎单实例**另见 `tools/engine_guard.py`；本文件只负责"谁可以同时写哪些路径"。
