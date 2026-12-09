# m-b3-archive · 保管

- **域**：生意
- **状态**：usable
- **owner**：生意席
- **职责**：把一段真实的话/影像存进来，且能被找到
- **输入**：用户内容 / `events.jsonl` 的某一段
- **输出**：具名、带 sha256 的档案卷（`.jsonl` + `.manifest.json`）
- **独占写**：`modules/m-b3-archive/data/`
- **只读**：`modules/m-w2-clock/data/events.jsonl`

## 一卷是什么

```
data/archive/<name>.jsonl           条目，一行一个 JSON（行序 = 存入顺序）
data/archive/<name>.manifest.json   name / created_day / count / sha256 / source
```

- 名字：`^[a-z0-9][a-z0-9._-]{2,47}$`，小写、禁中文与空格；中文只做 `display_name` 放 manifest。
- 完整性：`sha256` 覆盖 `.jsonl` 原始字节；取回时先校验，不一致报 `CORRUPT` 且**不返回内容**。
- 同名再存：旧的 `.jsonl` / `.manifest.json` 先复制成 `.bak`，再覆盖。
- 只读世界、只写自己：不改写事件流，不造第二套事实。存的是「已发生的事」的副本，不是新状态。

## 怎么跑

```bash
python modules/m-b3-archive/archive.py save --name week-812-818 --from-events 812 818
python modules/m-b3-archive/archive.py list
python modules/m-b3-archive/archive.py find --name week            # 前缀唯一才取，多个给候选
python modules/m-b3-archive/archive.py find --name week-812-818
python modules/m-b3-archive/archive.py verify
```

可选：`--events PATH`（换事件流）、`--from-file PATH`（任意 JSONL）、`--display-name 中文名`、`--data-dir DIR`。

`find` 的状态：`OK` / `NOT_FOUND` / `AMBIGUOUS`（带 `candidates`）/ `CORRUPT`。CLI 退出码：0 正常、1 找不到或前缀有歧义、2 校验损坏。

## 怎么验

```bash
python modules/m-b3-archive/tests/test_archive.py
```

11 项：存-取回一致、sha256 对账、篡改报 CORRUPT、前缀唯一匹配、前缀多匹配给候选、非法名字拒绝、空集合拒绝、list 排序确定、同名覆盖留 `.bak`、verify 指出损坏卷、CLI 端到端（并核对事件流字节与 mtime 未变）。

## 不许做

- 不改其他模块目录（只写 `modules/m-b3-archive/data/`）
- 不私改 `CONTRACTS/`
- 不改写 `events.jsonl`；保管是只读派生，不是第二个事实源

## 交接

改了哪些文件 / 一条命令怎么跑 / 一条命令怎么验（贴退出码）——见上。
