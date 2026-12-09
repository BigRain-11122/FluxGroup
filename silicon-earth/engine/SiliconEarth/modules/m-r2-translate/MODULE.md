# m-r2-translate · 翻译规则

- **域**：镜
- **状态**：usable
- **owner**：未指派
- **职责**：把现实的事翻译成硅基语言：协议/算力/断电/封锁
- **输入**：raw_event
- **输出**：world_event
- **怎么跑**：
  - `python modules/m-r2-translate/src/lexicon.py translate "公司今天停电"`
  - `python modules/m-r2-translate/src/lexicon.py lint "美国赋能"`
  - `python modules/m-r2-translate/src/lexicon.py list`
- **怎么验**：`python modules/m-r2-translate/tests/test_lexicon.py`（13 项，rc 0/1）
- **下一步**：词表接到 m-r1-intake 的 raw_event 上，按事件类型自动换说法

## 两个文件各管什么

| 文件 | 管什么 |
|---|---|
| `data/rules.json` | 引擎用：现实事件 → 世界事件类型（weather/build/help…）+ 区域提示，20 条 |
| `data/lexicon.json` | 口径用：现实日常词 → 硅基说法，20 条，带 place/object/action/role/state 分类 |
| `src/lexicon.py` | `translate(text)` 最长匹配替换（可多次）；`lint(text)` 拦真实国名地名与 AI 腔 |
| `tests/test_lexicon.py` | 条数、字段、逐条互译、多命中、最长匹配、lint、幂等、确定性 |

## 口径

现实提供关系原型，不提供名字。判断一条翻译合不合格沿用
`DESIGN/SILICON-WORLD-GEOPOLITICS-v1.md` §一：把现实标签全部撕掉后，机制仍然自洽。
真实国家/地名/人名与 AI 腔（赋能/闭环/维度/首先/其次/总之）一律不进世界文本。

## 不许做
- 不改其他模块目录
- 不私改 `CONTRACTS/`
- 不用假数据以外的外部依赖做原型

## 交接
改完请更新 `module.json` 的 `status` 与 `next`，并在交付里写：改了哪些文件、怎么跑、输出长什么样。
