# 正典更新单 · 硅基未来世界（交生产力电脑执行）

> 令：CEO 2026-11-27「以后不是硅基城市，是硅基未来世界，城市只是一部分；老套正典都更新好」。
> 执行机：生产力电脑（有全量仓的那台）。
> 策略：**只改定位与命名，不改历史记录**；历史文件保留原文，加一行注记。
> 分支：`canon/silicon-future-world-20261127`；**禁直推 main**；过发布门后由 CEO 批。

---

## 一、先建总纲（唯一新增文件）

在 `FluxGroup/subsidiaries/cph4/docs/WORLD-BLUEPRINT-v1.md` 落一版世界总纲，内容取本机
`E:\Flux\world\WORLD-MODEL-v1.md`，并在开头加：

```
> 本件为世界总纲，统摄原「硅基城市」系列正典。
> 城市=世界首域（Domain-01），不是全部。
> 冲突时：定位以本件为准；工程细节仍以各仓正典为准。
```

## 二、命名替换规则（只作用于定位/标题，不作用于历史引文）

| 原 | 新 | 适用范围 |
|---|---|---|
| 硅基城市（作为总称） | 硅基未来世界 | 标题、定位句、Roadmap 首段 |
| 硅基城 | 硅基未来世界 / 城市域 | 同上 |
| 城市=唯一战略主线 | 世界=唯一战略主线；城市=首域 | 战略类文档 |
| 元宇宙/元宙（主称谓） | 硅基未来世界 | 对外文案 |
| 硅基域 BigDomain（作为整体） | 硅基未来世界 · 商业域 | BigDomain 标题与定位段 |

**不替换**：带日期的历史记录、判例、commit 说明、引文原话。历史文件统一加注：
`> 历史称谓：文中「硅基城市」指当时的世界整体，现为世界首域。`

## 三、逐仓改动清单

### FluxGroup
1. `subsidiaries/cph4/docs/master-plan.md`：标题与 §〇 总纲改为世界口径；新增「城市=首域」一句。
2. `subsidiaries/cph4/fleet/CITY-TOP-DESIGN-v1.md`：标题改「世界首域（城市）顶层设计」；§二 三层结构保留，加「域」概念一行。
3. `subsidiaries/cph4/city-lab.md`：定位句改为「世界生命体实验室（首域：城市）」。
4. `subsidiaries/cph4/fleet/server-governance.md`：不动（基础设施律与世界无关）。

### FluxVerse
1. `README.md` / `BLUEPRINT`（如非归档）：标题与首段改世界口径；城市=Domain-01。
2. `subsidiaries/cph4/docs/lowpoly3d-*.md`：全部加头注「本文件描述世界首域（城市）的实现」；不改内容。
3. `schema/` 与 `docs` 中的事件 schema：增加 `domain` 字段（示例 `city-01`），`space` 保留为域内坐标。
4. `CityWeb/subsidiaries/cph4/docs/fullcity-roadmap-card.md`：标题改「首域城市扩容路线卡」。

### BigDomain
1. `BLUEPRINT.md`：标题改「硅基未来世界 · 商业域蓝图」；§一 定位句改世界口径；新增一句「商业是交换层，域无关」。
2. `subsidiaries/cph4/docs/spec/city-commerce-plan-v0.md`：标题与 §二 改「首域商业方案」，内容保留。
3. 其余 spec 不动。

### BigLife
1. `BLUEPRINT.md` / `subsidiaries/cph4/docs/SILICON-LIFE.md`：定位句加「世界生命层」；居民跨域可出行一句。
2. CODEX 人设不动。

## 四、验收（执行机跑，结果贴回执）

```bash
# 1) 总纲存在且被引用
test -f subsidiaries/cph4/docs/WORLD-BLUEPRINT-v1.md
grep -l "WORLD-BLUEPRINT-v1" subsidiaries/cph4/docs/master-plan.md

# 2) 新文档中「硅基城市」作为总称出现=0（历史文件除外）
rg -n "硅基城市" --glob '!subsidiaries/cph4/docs/_archive/**' --glob '!**/orders.md' --glob '!**/logs/**'

# 3) 城市域表述存在
rg -n "Domain-01|首域" subsidiaries/cph4/docs/WORLD-BLUEPRINT-v1.md subsidiaries/cph4/docs/master-plan.md

# 4) 事件 schema 含 domain；资产含 scope
rg -n '"domain"|domain:' schema/ subsidiaries/cph4/docs/
rg -n 'scope.*domain|scope.*world' subsidiaries/cph4/docs/ schema/
```

判据：
- 第 1 项必须过；
- 第 2 项输出仅允许历史文件与注记行；
- 第 3、4 项至少各 1 处。

## 五、提交与回执

1. 分支 `canon/silicon-future-world-20261127`，一次提交，消息：
   `canon: rename to Silicon Future World; city as Domain-01 (CEO 2026-11-27)`
2. 回执写 `subsidiaries/cph4/docs/WORLD-RENAME-RECEIPT.md`：改了哪些文件、验收命令输出、未改项与原因。
3. 过集团发布门（闸 0–3）后呈 CEO；未批不合 main。

## 六、边界

- 不改代码逻辑（仓库名、包名、API 路径保持 FluxVerse/BigDomain，避免断引用）。
- 不改历史判例与日期记录。
- 不新造第二套台账；世界总纲是唯一新增顶层件。
