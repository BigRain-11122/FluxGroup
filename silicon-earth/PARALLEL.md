# 并行开发协议（多机 · 多 AI）v1.0

> 依据：`CHARTER.md` §五、`PLAN.json`、`DECISIONS.md` D3/D7/D8。
> 机检：`python tools/plan_check.py`（分区与写集自洽）、`python tools/world_ops.py validate`。

---

## 一、一条规则

> **并行单位是分区（parcel），不是模块。同一分区同一时刻只有一个 owner；不同分区可以同时开工。**

分区怎么切出来的：把**写集不相交**的模块归到一起。写集来自每个模块的 `module.json: writes`，不是人拍脑袋。

---

## 二、三种并行，三种许可

| 并行类型 | 例子 | 现在允许吗 | 依据 |
|---|---|---|---|
| **代码层并行** | 传家宝做 tile，小钢炮做计费，MacBook 做质量闸 | **允许** | 写集不相交 + 契约冻结 |
| **数据层并行** | 两台机器同时推进world（engine.py） | **禁止** | D3/D7 单写者 |
| **发布层并行** | 两个分支同时合进 main | **禁止** | 只由总控 `--no-ff` 串行合 |

**代码层能并行，是因为它不写世界状态。** 一旦你手上的活会改 `events.jsonl` / `state.json` / `memory.json` / `people.json`，就自动落回串行。

---

## 三、开工四步（每个 owner 都一样）

```bash
cd D:\FluxGroup\silicon-earth
python tools/ready.py                                  # 1 环境与契约就绪
python tools/plan_check.py                             # 2 我的分区没跟别人撞
python tools/world_ops.py claim <Txx> agent-<你的名字>   # 3 领活（2 小时租约）
python tools/agent_ops.py status agent-<你的名字>        # 4 我该读什么、只许写哪里
```

**不领活不开工。** 领了不提交，会挡住下一个领活的人。

---

## 四、分区与岗位（`PLAN.json` 是正身）

| 分区 | 机器 | 负责人 | 可并行于 |
|---|---|---|---|
| P0 契约 | MacBook | 总控（全局串行） | 无——改契约时所有人停手等广播 |
| P1 世界 | 公司生产力机 DASHENG | 世界席 | P3/P4/P5/P6 |
| P2 人 | 公司生产力机 DASHENG | 人席 | P3/P4/P5/P6 |
| P3 平台 | MacBook + 算力大脑 | 平台席 | P1/P2/P4/P5/P6 |
| P4 表现 | 传家宝 FLUXGROUP | 表现席 | 除 P0 外全部 |
| P5 生意 | 小钢炮 BIGMONEY | 生意席 | 除 P0 外全部 |
| P6 长线 | 算力大脑 | 长线席 | 除 P0 外全部 |

P1 与 P2 同在 DASHENG，因为二者共写同一事件流——**必须同机同人，不许拆开派给两台机器。**

---

## 五、契约冻结窗口

`CONTRACTS/` 一改，所有分区的假设都可能失效。所以：

1. 只有总控能改，改则 `version` +1。
2. 改完立即广播：在 `REPORTS/` 留一条 `CONTRACT-CHANGE-<日期>.md`，写明「改了什么、谁受影响、要重跑什么」。
3. 接收方**重跑 `ready.py` + `validate`** 才能继续。
4. 契约变更期间，其他分区**暂停提新代码**，正在跑的不打断。

---

## 六、冲突处理矩阵

| 情况 | 处置 |
|---|---|
| 两人改同一文件 | `guard` 应拦；没拦到则后合并者 `git revert` 自己的那次，重新领 |
| 契约不够用 | 提给总控，**不许自己扩字段** |
| 依赖的模块没就绪 | 用假数据在**自己目录**里跑通，接口按契约写死；不许去改上游 |
| verify 与验收标准打架 | 停手找总控，**不许为变绿改标准** |
| 分支分叉 | 不 rebase 别人已推的历史；由总控 `--no-ff` 合并 |
| 长时间任务 | 在**副本**里跑，产物再搬回自己 `writes` 内 |

---

## 七、交班与交付

```bash
python tools/deliver.py <Txx> agent-<名字>        # 三道门：越界 / 派生一致 / verify
python tools/agent_ops.py handoff <Txx> agent-<名字> "做到哪、卡在哪、下一步"
```

- **贴输出不算交付，退出码 0 才算。**
- 交付后必须提交，否则下一个人领不到。
- 提交首行：`<Txx>: 一句意图`，≤50 字。

---

## 八、解禁数据层并行的三件套（D8）

想两台机器同时推进世界，必须先把这三件做完，缺一不可：

1. **远端租约**：`claim` 推 `refs/leases/<task>`，`--force-with-lease` 抢，远端为准。
2. **fencing**：事件带 `(owner, lease_epoch)`，pre-push 校验旧 epoch 直接拒。
3. **状态出仓**：`events/time/state/memory` 移出 git；事件 ID 带节点维度。

做完之前，任何"多机推进世界"的方案都是假的，一律不批。

---

## 九、反模式（出现即停）

开两个会话写世界 · 不领活就开工 · 用 release 冒充交付 · 手写派生数据 · 贴输出代替退出码 ·
为变绿改验收 · 交付后不提交 · 自己扩契约 · 跨分区改别人的 `writes`。

---

## 十、机检清单（每次合并前跑）

```bash
python tools/plan_check.py            # 分区/写集/owner 自洽
python tools/world_ops.py validate    # 契约/外键/事件流
python tools/ready.py                 # 9 项环境
```

三条全绿才允许合并进 main；合并后在 main 上再跑一遍。
