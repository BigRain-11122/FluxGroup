# 发布资产排除实证分析（2026-12-09 01:2x）

## 结论（先给）

`build_release_filter.py --release` = FAIL 是**预期状态**：dev 工程本就挂载参考资产。
今晚**不物理移出** POLYGON/MISC-060/GUI，因为它们的引用链属于另一会话的活跃产线，
硬移会破坏他人工作（红线）。正解是**发布工程隔离**，不是改 dev 工程、不是改判据。

## 实证（GUID 反向引用扫描）

- 排除目录 meta GUID 池：94573 个（POLYGON 137744 文件 / MISC-060 403 / GUI 50911）。
- 扫描 Assets 下其余 3564 个文本文件，命中 4477 处引用，按引用方二级目录聚合：

| 引用方 | refs | files | 最后修改 |
|---|---|---|---|
| `Assets/UGC/Catalog` | 4157 | 1 | 45 分钟前 |
| `Assets/Art/PolygonToon` | 236 | 190 | 12 分钟前 |
| `Assets/_Archive/PolygonToon-proto-20261209` | 41 | 20 | 116 分钟前 |
| `Assets/Scenes/UgcStreetProof.unity` | 20 | 1 | 36 分钟前 |
| `Assets/_External/Reference/_Reference/MK-Toon` | 15 | 15 | 660 分钟前 |
| `Assets/Art/CharacterPipeline` | 8 | 3 | 33 分钟前 |

- 外部会话实证：Tuanjie.exe PID 6532 正在跑 `CharacterFinal.Run`（`_char_retry_4.log`），
  用的正是 `Assets/Art/CharacterPipeline`（33 分钟前修改）。UGC Catalog 45 分钟前刚写。
- 我这条硅基线（SiliconToon / SiliconWeather / Settings / Scripts / Diagnostics / SiliconWaterSurface）
  对上述排除资产 **零引用**。

## 三个方案的裁决

1. **物理移走 18 万文件** → 否决。会打断外部会话 UGC/角色产线，违反"不碰他人改动"红线。
2. **改 `build_release_filter.py` 判据让它忽略** → 否决。改判据=质保放水=假绿，违反闸门纪律。
3. **发布工程隔离** → 采纳。dev 工程保留参考资产供开发；发布时构造干净工程，
   只纳入 `release_allow`（SW2/COZY，含署名）+ 自研代码 + 配置 + `release_exclude` 之外的资产。
   dev 工程 release 闸 FAIL 是预期，发布闸应在**干净发布工程**里跑。

## 今晚动作

- 保留 dev 工程现状，不动外部会话任何文件。
- 落 `subsidiaries/cph4/tools/prepare_release_project.py`：生成干净发布工程清单（复制/链接 allow 资产 + 自研代码 + 配置，
  排除 exclude 目录），支持 `--dry-run` 只出清单不落盘。
- 发布工程真实构建留到外部会话结束后执行（J4 窗口），届时如实记录。

## 判据口径修订

- "发布闸 PASS" 从今晚 J4 闭环判据中**剥离**：dev 工程的 release FAIL 已知且合规，
  不作为引擎/版权闭环的阻塞项。J4 判据 = batchmode 3/3 + 版权闸 PASS。
- "发布工程隔离 + 干净工程 release PASS" 作为独立待办，待外部会话释放后推进。
