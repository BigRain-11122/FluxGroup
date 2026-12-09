# 交接一屏 · 硅基世界（2026-12-04 11:35）

> 换机器/换 AI：先读这页，再跑 `python tools/ready.py`。四段来自磁盘事实；判断见 DESIGN 与 DECISIONS。

## 〇 世界与架构（先懂这个，再看任务）

- 世界：第 818 天、9 区（6 住人 + 3 烂地）；区状态由 positivity 推导（growing/repairing/waiting/dispersing/stalled），不许手填。
- 居民 = 身份七面（族源/宿主/职能/体征/需求/记忆跨度/未了的事）+ 记忆（given/taken/kept/lost）+ 关系（bonds）+ 今天最该做的一件事；确定性规则推演，不按人上 LLM。
- 事件是唯一事实源：9 型（build/help/teach/repair/gather/weather/blackout/slip/breach）；actors 语义按类型固定；在场（witnesses）不写记忆。gather 只由节日正日产生（节日表在 m-p1-resident/spec/rituals.json，唯一真理）。
- 死亡 = 记忆断裂（lost + unrecognized），不是消失；这是世界第一条公理在数据里的落地方式。
- 分层：Python 世界权威（单写者）→ 只读快照 → 团结客户端呈现；客户端不写世界，也不发明世界状态。
- 客户端读协议正典＝`CONTRACTS/snapshot.schema.json`（版本协商 / 游标 / sha256 / rules_hash）。**缺口：生产端 `src/snapshot.py` 未落地**，现由 m-f2-service 的 region_view 简化导出顶着。

## 一 现在是什么状态

- 分支/提交：`silicon-earth` @ `e25e8e515`，**有 3 个未提交改动**
- 世界：第 818 天 · 序列 824 · 9 块区域
- 模块：19 个；在飞 1 / 排队 16 / 阻塞 2
- 任务：可领 4 · 在做 0 · 卡住 0

## 二 三分钟上手

```bash
cd D:\FluxGroup\silicon-earth
python tools/ready.py                      # 全过才开工
python tools/world_ops.py claim <Txx> agent-<你>
python tools/agent_ops.py status agent-<你> # 该读什么、只许写哪里
python tools/deliver.py <Txx> agent-<你>    # 三道门，rc=0 才算交付
```

## 三 在产

- 模块 `m-a4-engine`（引擎席（本机主责·D16），公司生产力机）：首街团结项目接入 m-f2-service 区域视图 v1

## 四 现在就能领

- `T01` 坏数据负控 5 例全部拦住（m-f4-qa）
- `T03` 断电→记忆→认不出（m-p1-resident）
- `T11` 并发领取恰好一人成功（m-f5-onboard）
- `T12` 世界在变且有因果（m-w3-settle）

## 五 阻塞

- 模块 `m-r1-intake`：算力大脑未入网
- 模块 `m-r2-translate`：算力大脑未入网
- 工作树有未提交改动：先提交或交班，别直接换机器

## 六 下一步

- ROADMAP `S120411091` 刷新人物页
- ROADMAP `S120411092` 仓库规范体检
- ROADMAP `S120411300` 编年史周卡（从事件流派生，可分享）

## 七 机器与正典

- 公司生产力机（bm-a）：在线
- 小钢炮（bm-b）：在线
- 传家宝（bm-c）：在线
- MacBook（bm-m-1）：在线
- 算力大脑（bm-d）：未上线

决策近三条：D19 单人可持续 × 多人可扩展（2026-12-03 CEO 令）；D20 玩法缝合纪律与包装（2026-12-04 CEO 令）；D21 集成席三判（2026-12-04，CEO 令「你自己也要做判断」）

---
生成：`python tools/handoff.py`；数据来源：PLAN.json / TASKS.json / ROADMAP.md / 世界状态 / git。
<!-- handoff:fp=306aa2bb200a -->
