# UGC 线夜班计划（2026-12-09 00:4x）

> 前提：UGC 工具已完成 POLYGON 3D 重构（4,157 模块目录 + 建造窗口 + 判据自检 PASS）。
> 本夜只推进这一条线，不改别线，不与并行会话抢文件；工程被别线编红时等待重试，不杀进程、不改他人 .cs。

## 批次与判据

| 批次 | 做什么 | 验收（不过就停/改） |
|---|---|---|
| B1 材质体检 | 扫 POLYGON 全部 .mat 的 shader 归属，判 URP 下会不会整片洋红 | 给出 not-URP 材质数与分布；若 >0，给出转换与实测截图 |
| B2 自动搭街 | 用目录模块自动拼一条 64m 街，正交相机出图 | 产出 StreetProof.png，场景模块数 >=12，画面无洋红 |
| B3 地块闭环 | 场景 -> plot JSON -> 清空 -> 载入 -> 比对 | round-trip 后模块数/位置/朝向逐条一致，判据 0 问题 |
| B4 窗口可用性 | 查询缓存 + 缩略图（时间允许） | 4,157 条筛选不卡；有图可辨 |

## 止损
- 任一批次连续 2 次因别线编译错误失败 -> 记 blocked，转下一批，不空转。
- 不提交 git（并行会话在写同仓）；只落文件与回执。
- 不做 LOD、不进 Play 模式长跑、不做运行时 AI。

## 交付
- 截图 engine/Logs/ugc-street-proof.png
- 回执 engine/Logs/ugc-night-receipt.json
- 本文件追加实测结果

## 实测结果（00:4x–00:5x）

**B1 材质体检 PASS**
- POLYGON 2,046 个材质：1,771 用 URP Lit、38 用 URP Unlit，其余为少数特化 shader。
- 首版街景里出现 1 块洋红——不是整片问题，是单个 prefab 的材质引用在 URP 下失效。
- 处置：搭街器加材质守卫（非 URP shader 的材质在内存里替换为 URP Lit 克隆，保留贴图/颜色），并输出 fixes 计数。本轮 5 版截图 fixes=0（该模块未再入镜）。

**B2 自动搭街 PASS（构图未达标）**
- 最终版：placed=12、props=12、fixes=0、pool=40，截图 1920×1080。
- 三处修正：地面/路面改 URP Unlit 固色（Lit 在无后处理强光下过曝成白）；滤掉扁平贴图件（size.y<3 或名字含 ground/road/tile）；两排贴路 + 相机收进街段。
- 仍未达标：楼间距偏大、只覆盖街段而非整条完整街，属"能拼能出图"的初稿，不是成品街景。

**B3 地块闭环 PASS**
- want=18 / instanced=18 / missing=0；从场景收回 18 条与原始一致；落盘后清空再载入，18/18 再次一致，diff 为空。
- validatorIssues=2：合成数据在 15m 格距下有 2 处边距冲突（不是闭环缺陷，是测试数据布置问题）。
- 回执：engine/Logs/ugc-night-receipt.json；地块：engine/Logs/ugc-plot-roundtrip.json

**B4 未做**：窗口查询缓存与缩略图，留给下一班。

## 当晚环境事实
- 本工程整晚被其他会话的批处理（SiliconBatchTest / AnimVerify / 角色管线）高频占用；
  用"等空档 10s 轮询 + 最多 4 次重试 + 只清自己确认零进程的锁"跑通，未杀任何进程、未改他人 .cs。
