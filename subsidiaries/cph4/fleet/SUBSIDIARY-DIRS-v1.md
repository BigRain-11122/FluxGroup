# 子公司目录规整 v1（2026-12-09）

> 一件事：四个子公司用**同一套槽位语言**，新东西一眼知道放哪；存量工程不搬家，只标注角色。
> 机器正身：`subsidiaries/cph4/fleet/SUBSIDIARY-DIRS-v1.json`；检查器：`python subsidiaries/cph4/tools/fleet/subsidiary_dirs.py --check`。

---

## 一、五个槽位

| 槽位 | 放什么 | 进 git？ |
|---|---|---|
| `docs` | 章程、计划、合同、复盘、报表 | 进（小件） |
| `work` | 在产工程 / 源码 | 进（大工程走独立 git） |
| `out` | 交付物、成片、构建产物 | **不进**（本地绝对路径交接） |
| `tools` | 该子公司专用脚本 | 进（必须能自检） |
| `state` | 运行时状态（锁/游标/日志） | **不进** |

判定一句话：**别人 clone 要不要**——要，放 subsidiaries/cph4/docs/work/tools；只是本机用，放 out/state。

---

## 二、四个子公司的现状映射（存量不搬）

| 子公司 | 根 | docs | work | tools | out |
|---|---|---|---|---|---|
| 金融 BigMoney | `subsidiaries/quant/` | README / CODELY / benchmark / round_reports | `bigmoney/`（独立仓） | `toolstack/`（vendor） | 仓外 `../data/BigMoney-data` |
| 自媒体 BigStream | `subsidiaries/media/` + `subsidiaries/media/cangku/` | subsidiaries/media/README、cangku 的 README/INDEX/RADAR | `subsidiaries/media/releases` + 各产线目录 | `cangku`（仓管与雷达） | `subsidiaries/media/` 本地（gitignored） |
| 游戏 BigGame | `subsidiaries/gaming/` | subsidiaries/gaming/README | `work/`（GimmeAll 独立仓）、`pixel-bastion-live/` | — | 本地 Build/ |
| CPH4 实验室 | `subsidiaries/cph4/` | README / LAB-CHARTER / canon / fleet | research / skills / agents / council / oss-harvest / registry | `subsidiaries/cph4/tools/` | subsidiaries/media/ |

---

## 三、新东西往哪放（按类型，不按习惯）

1. 新计划/合同/复盘 → 该子公司的 `docs`（cph4 用 `subsidiaries/cph4/fleet` 或 `subsidiaries/cph4/research`）。
2. 新代码工程 → `work`；超过 2GB 或需要独立发布 → 独立 git 仓，主仓只登记（`NESTED-REPOS-v1.md`）。
3. 新交付物 → `out`，一律本地，按 CEO 2026-10-08 裁决给绝对路径。
4. 新脚本 → `tools`（子公司专用）或 `subsidiaries/cph4/tools/`（全集团共享），必须带 `--selftest`。
5. **不许**在子公司根上新增散落 .md；根上只留 README 与既有已登记件。

---

## 四、检查与告警

```bash
python subsidiaries/cph4/tools/fleet/subsidiary_dirs.py            # 一屏：各子公司槽位映射
python subsidiaries/cph4/tools/fleet/subsidiary_dirs.py --check    # rc：0 通过 / 2 有错
python subsidiaries/cph4/tools/fleet/subsidiary_dirs.py --check --strict-paths  # 槽位路径不在盘上也判错（配齐了的机器/发布前用）
python subsidiaries/cph4/tools/fleet/subsidiary_dirs.py --selftest # 负控：缺 README 必红、补上转绿、路径缺默认记警 / --strict-paths 必红
> 默认记警的理由：金融/游戏的槽位落在独立子仓（`subsidiaries/quant/bigmoney`、`subsidiaries/gaming/work`…），
> 自媒体的 `subsidiaries/media/` 是本地不入库目录——别的机器 clone 后本就不在，强判等于让所有新机红。
```

判据：子公司根存在 + 有 README + 声明的槽位路径真实存在。
根上散落 .md > 6 个 → 只告警（存量不逼搬），新增大件由 pre-commit 与人工审查拦。

---

## 五、反例（一律不许）

子公司根上直接放构建产物 · 交付物进了 git · 每个子公司自己发明一套目录名 ·
大工程塞进主仓不登记 · 脚本没有自检 · 在 `subsidiaries/gaming/`、`subsidiaries/media/` 根上新建散文档。
